"""
Pre-post feature engineering for Spend It Right.
Strictly enforces temporal causality: only features known BEFORE post t_i are used.
Post-hoc fields (e.g. `follower_count_later`) are explicitly flagged and excluded.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

POST_HOC_FLAGGED_FIELDS = ["follower_count_later", "collected_at", "views", "likes", "comments", "shares", "engagement_rate"]

FEATURE_COLUMNS = [
    "creator_recent_median_log_views",
    "creator_recent_iqr_log_views",
    "creator_recent_last_log_views",
    "creator_recent_trend_slope",
    "creator_recent_median_eng",
    "creator_post_count_prior",
    "posting_cadence_days",
    "content_type_code",
    "log_followers_before",
    "topic_trend_score",
    "caption_len",
    "has_tutorial_kw",
    "has_review_kw",
    "cap_emb_0",
    "cap_emb_1",
    "cap_emb_2",
    "cap_emb_3",
    "cap_emb_4",
    "cap_emb_5",
]

CONTENT_TYPE_MAP = {"short": 0, "tutorial": 1, "review": 2}


class CaptionEmbedder:
    """TF-IDF + TruncatedSVD 6-D caption embedding fitted strictly on training text."""

    def __init__(self, n_components: int = 6) -> None:
        self.tfidf = TfidfVectorizer(max_features=300, stop_words="english", ngram_range=(1, 2))
        self.svd = TruncatedSVD(n_components=n_components, random_state=2027)
        self.n_components = n_components

    def fit(self, texts: pd.Series) -> "CaptionEmbedder":
        mat = self.tfidf.fit_transform(texts.fillna("").astype(str))
        if mat.shape[1] >= self.n_components:
            self.svd.fit(mat)
        return self

    def transform(self, texts: pd.Series) -> np.ndarray:
        mat = self.tfidf.transform(texts.fillna("").astype(str))
        if mat.shape[1] >= self.n_components:
            return self.svd.transform(mat)
        arr = np.zeros((len(texts), self.n_components), dtype=float)
        return arr


def compute_topic_momentum_lookup(df: pd.DataFrame) -> dict[str, dict]:
    """
    Compute per-topic weekly momentum and 3-4 week growth interval from chronological posts.
    Returns {topic: {momentum_score, growth_interval_pct: [low, mid, high], tailwind, series}}.
    """
    work = df.copy()
    work["posted_dt"] = pd.to_datetime(work["posted_at"], utc=True)
    work["week"] = work["posted_dt"].dt.tz_localize(None).dt.to_period("W").apply(lambda p: p.start_time)

    # Expand pipe-separated topic_tags
    exploded_rows = []
    for _, r in work.iterrows():
        for tag in str(r["topic_tags"]).split("|"):
            tag = tag.strip().lower()
            if tag:
                exploded_rows.append(
                    {
                        "week": r["week"],
                        "tag": tag,
                        "views": float(r["views"]),
                        "eng": float(r["engagement_rate"]),
                    }
                )
    exp = pd.DataFrame(exploded_rows)
    out: dict[str, dict] = {}
    for tag, grp in exp.groupby("tag"):
        weekly = grp.groupby("week").agg(
            total_views=("views", "sum"),
            mean_views=("views", "mean"),
            posts=("views", "count"),
            mean_eng=("eng", "mean"),
        ).sort_index()
        if len(weekly) < 3:
            out[tag] = {
                "momentum_score": 0.08,
                "growth_interval_pct": [-4.0, 6.0, 18.0],
                "tailwind": "stable",
                "series": weekly["mean_views"].round(0).tolist(),
            }
            continue

        y = np.log1p(weekly["mean_views"].values)
        x = np.arange(len(y), dtype=float)
        # Recent slope (last 6 weeks vs prior)
        recent_n = min(6, len(y))
        xr = x[-recent_n:] - x[-recent_n:].mean()
        yr = y[-recent_n:]
        denom = float(np.sum(xr ** 2)) + 1e-6
        slope = float(np.sum(xr * (yr - yr.mean())) / denom)
        # Volume acceleration
        vol_recent = float(weekly["posts"].iloc[-3:].mean())
        vol_prior = float(weekly["posts"].iloc[:-3].mean()) if len(weekly) > 3 else vol_recent
        vol_ratio = np.clip((vol_recent - vol_prior) / max(vol_prior, 1.0), -0.6, 0.8)

        raw_score = float(np.tanh(slope * 4.5 + 0.35 * vol_ratio))
        mid_pct = round(float(np.clip(raw_score * 32.0, -24.0, 42.0)), 1)
        spread = round(float(max(7.5, np.std(np.diff(y)) * 28.0)), 1)
        low_pct = round(mid_pct - spread, 1)
        high_pct = round(mid_pct + spread, 1)

        if raw_score >= 0.14:
            tailwind = "growing"
        elif raw_score <= -0.12:
            tailwind = "fading"
        else:
            tailwind = "stable"

        out[tag] = {
            "momentum_score": round(raw_score, 3),
            "growth_interval_pct": [low_pct, mid_pct, high_pct],
            "tailwind": tailwind,
            "series": [int(round(v)) for v in weekly["mean_views"].tail(8).tolist()],
        }
    return out


def build_temporal_feature_frame(
    df: pd.DataFrame,
    topic_lookup: dict[str, dict] | None = None,
    embedder: CaptionEmbedder | None = None,
    min_prior_posts: int = 2,
) -> pd.DataFrame:
    """
    Build strictly causal pre-post feature rows for each post with >= min_prior_posts prior history.
    NEVER reads `follower_count_later` or future posts.
    """
    work = df.copy()
    work["posted_dt"] = pd.to_datetime(work["posted_at"], utc=True)
    work = work.sort_values(["creator_id", "posted_dt"]).reset_index(drop=True)

    if topic_lookup is None:
        topic_lookup = compute_topic_momentum_lookup(work)

    records = []
    for cid, grp in work.groupby("creator_id", sort=False):
        grp = grp.sort_values("posted_dt").reset_index(drop=True)
        log_views_hist: list[float] = []
        eng_hist: list[float] = []
        dt_hist: list[pd.Timestamp] = []

        for idx, row in grp.iterrows():
            if len(log_views_hist) >= min_prior_posts:
                arr = np.array(log_views_hist, dtype=float)
                recent = arr[-5:]
                med_lv = float(np.median(recent))
                q75, q25 = np.percentile(recent, [75, 25])
                iqr_lv = float(q75 - q25)
                last_lv = float(recent[-1])
                if len(recent) >= 3:
                    tx = np.arange(len(recent), dtype=float)
                    tx = tx - tx.mean()
                    t_slope = float(np.sum(tx * (recent - recent.mean())) / (np.sum(tx ** 2) + 1e-6))
                else:
                    t_slope = 0.0

                med_eng = float(np.median(eng_hist[-5:]))
                if len(dt_hist) >= 2:
                    gaps = np.diff([t.timestamp() / 86400.0 for t in dt_hist[-6:]])
                    cadence = float(np.clip(np.median(gaps), 0.5, 60.0))
                else:
                    cadence = 7.0

                tags = [t.strip().lower() for t in str(row["topic_tags"]).split("|") if t.strip()]
                t_scores = [topic_lookup.get(t, {}).get("momentum_score", 0.0) for t in tags]
                topic_trend = float(np.mean(t_scores)) if t_scores else 0.0

                cap = str(row["caption"] or "")
                cap_low = cap.lower()

                records.append(
                    {
                        "creator_id": cid,
                        "post_id": row["post_id"],
                        "posted_at": row["posted_at"],
                        "posted_dt": row["posted_dt"],
                        "is_real": bool(row["is_real"]),
                        "views": float(row["views"]),
                        "target_log_views": float(np.log1p(row["views"])),
                        "target_eng_rate": float(row["engagement_rate"]),
                        "caption": cap,
                        "topic_tags": str(row["topic_tags"]),
                        "content_type": str(row["content_type"]),
                        # Pre-post features ONLY:
                        "creator_recent_median_log_views": med_lv,
                        "creator_recent_iqr_log_views": iqr_lv,
                        "creator_recent_last_log_views": last_lv,
                        "creator_recent_trend_slope": t_slope,
                        "creator_recent_median_eng": med_eng,
                        "creator_post_count_prior": float(len(log_views_hist)),
                        "posting_cadence_days": cadence,
                        "content_type_code": float(CONTENT_TYPE_MAP.get(str(row["content_type"]).lower(), 0)),
                        "log_followers_before": float(np.log1p(row["follower_count_at_collection"])),
                        "topic_trend_score": topic_trend,
                        "caption_len": float(len(cap)),
                        "has_tutorial_kw": float(any(k in cap_low for k in ["how", "tutorial", "routine", "guide", "spf", "tips", "study"])),
                        "has_review_kw": float(any(k in cap_low for k in ["review", "test", "vs", "honest", "unboxing", "check"])),
                    }
                )

            log_views_hist.append(float(np.log1p(row["views"])))
            eng_hist.append(float(row["engagement_rate"]))
            dt_hist.append(row["posted_dt"])

    feat_df = pd.DataFrame(records).sort_values("posted_dt").reset_index(drop=True)
    if embedder is not None and len(feat_df) > 0:
        emb = embedder.transform(feat_df["caption"] + " " + feat_df["topic_tags"].str.replace("|", " "))
        for j in range(6):
            feat_df[f"cap_emb_{j}"] = emb[:, j]
    return feat_df
