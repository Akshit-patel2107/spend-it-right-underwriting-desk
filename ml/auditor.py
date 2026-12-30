"""
Agent 3: Campaign Auditor
Isolation Forest + robust z-score engagement diagnostics + caption brand-fit classifier.
Enforces strict non-accusatory verification language (NEVER "fake" or "fraud").
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import RobustScaler

BANNED_ACCUSATORY_TERMS = {"fake", "fraud", "fraudulent", "scam", "bot farm", "cheating"}


class CampaignAuditorModel:
    MODEL_VERSION = "auditor-iforest-v1.0.0"

    def __init__(self) -> None:
        self.scaler = RobustScaler()
        self.iforest = IsolationForest(
            n_estimators=150, contamination=0.10, random_state=2027
        )
        self.fit_vectorizer = TfidfVectorizer(max_features=250, stop_words="english")
        self.fit_clf = LogisticRegression(max_iter=500, random_state=2027)
        self.is_fitted = False

    @staticmethod
    def _creator_stats(df: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for cid, grp in df.groupby("creator_id"):
            views = grp["views"].astype(float).values
            likes = grp["likes"].astype(float).values
            comments = grp["comments"].astype(float).values
            eng = grp["engagement_rate"].astype(float).values

            med_eng = float(np.median(eng))
            iqr_eng = float(np.percentile(eng, 75) - np.percentile(eng, 25))
            views_cv = float(np.std(views) / max(np.mean(views), 1.0))
            c_to_l = float(np.median(comments) / max(np.median(likes), 1.0))
            # Spike ratio: max engagement vs median engagement
            spike_ratio = float(np.max(eng) / max(med_eng, 1e-4))
            # Low comment-to-like anomaly indicator
            low_comment_flag = float(c_to_l < 0.012)

            rows.append(
                {
                    "creator_id": cid,
                    "med_eng": med_eng,
                    "iqr_eng": iqr_eng,
                    "views_cv": views_cv,
                    "comment_to_like": c_to_l,
                    "spike_ratio": spike_ratio,
                    "low_comment_flag": low_comment_flag,
                    "corpus": " ".join(grp["caption"].astype(str).tolist()) + " " + " ".join(grp["topic_tags"].astype(str).tolist()),
                    "has_skincare_edu": int(
                        grp["topic_tags"].str.contains("sunscreen|skincare|education|college|tech|fitness", case=False).any()
                    ),
                }
            )
        return pd.DataFrame(rows)

    def fit(self, df: pd.DataFrame) -> "CampaignAuditorModel":
        stats = self._creator_stats(df)
        feat_cols = ["med_eng", "iqr_eng", "views_cv", "comment_to_like", "spike_ratio"]
        X = self.scaler.fit_transform(stats[feat_cols].values)
        self.iforest.fit(X)

        # Post-level content/brand-fit classifier (educational/tutorial/skincare/review vs pure entertainment)
        post_text = (df["caption"].astype(str) + " " + df["topic_tags"].astype(str).str.replace("|", " "))
        y_fit = df["topic_tags"].astype(str).str.contains(
            "sunscreen|skincare|spf|howto|education|tech|fitness", case=False, na=False
        ).astype(int).values
        # Fallback guard if dataset ever contains a single class
        if len(np.unique(y_fit)) < 2:
            y_fit = (df["content_type"].astype(str) != "short").astype(int).values
        X_txt = self.fit_vectorizer.fit_transform(post_text)
        self.fit_clf.fit(X_txt, y_fit)
        self.is_fitted = True
        return self

    def audit_creator(self, creator_df: pd.DataFrame, target_topics: list[str]) -> dict[str, Any]:
        stats = self._creator_stats(creator_df).iloc[0]
        feat_cols = ["med_eng", "iqr_eng", "views_cv", "comment_to_like", "spike_ratio"]
        X = self.scaler.transform([[stats[c] for c in feat_cols]])
        raw_score = float(self.iforest.decision_function(X)[0])  # negative => more anomalous

        flags: list[str] = []
        if stats["spike_ratio"] > 2.4:
            flags.append("Unusual engagement spike across recent posts — verify organic distribution before scaling")
        if stats["comment_to_like"] < 0.012:
            flags.append("Low comment-to-like ratio — confirm genuine audience conversation in pilot")
        if stats["views_cv"] > 0.85:
            flags.append("High view dispersion across uploads — hold scale tranche until baseline stabilizes")
        if stats["med_eng"] < 0.010:
            flags.append("Below-median interaction density — needs verification on niche reach")

        if raw_score < -0.06 or len(flags) >= 2:
            grade = "HIGH RISK"
            penalty = 0.42
        elif raw_score < 0.03 or len(flags) == 1:
            grade = "VERIFY"
            penalty = 0.18
        else:
            grade = "TRUSTED"
            penalty = 0.0
            flags = ["Consistent engagement velocity and comment depth across recent uploads"]

        # Content / brand-fit classifier
        X_txt = self.fit_vectorizer.transform([stats["corpus"]])
        fit_prob = float(self.fit_clf.predict_proba(X_txt)[0][1])
        creator_tags = set(
            t.strip().lower()
            for s in creator_df["topic_tags"].astype(str)
            for t in s.split("|")
            if t.strip()
        )
        overlap = len(creator_tags.intersection({t.lower() for t in target_topics}))
        combined_fit = 0.55 * fit_prob + 0.45 * min(1.0, overlap / max(len(target_topics), 1))
        if combined_fit >= 0.55:
            brand_fit_class = "HIGH_FIT"
        elif combined_fit >= 0.30:
            brand_fit_class = "MODERATE_FIT"
        else:
            brand_fit_class = "ADJACENT_FIT"

        # Guard against any accusatory language
        safe_flags = []
        for f in flags:
            low = f.lower()
            assert not any(b in low for b in BANNED_ACCUSATORY_TERMS), f"Accusatory language detected: {f}"
            safe_flags.append(f)

        return {
            "audit_grade": grade,
            "anomaly_score": round(raw_score, 4),
            "audit_penalty": penalty,
            "anomaly_flags": safe_flags,
            "brand_fit_class": brand_fit_class,
            "brand_fit_score": round(combined_fit, 3),
            "comment_to_like_ratio": round(float(stats["comment_to_like"]), 4),
            "views_cv": round(float(stats["views_cv"]), 3),
        }
