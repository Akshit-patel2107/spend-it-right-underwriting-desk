"""
Build /data/creator_posts.csv and /data/sim_creator_pricing.json from the public
Indian YouTube Trending dataset (INvideos.csv) plus clearly-labelled SIM records
for creator rate cards and edge-case campaign underwriting scenarios.

Strictly anonymizes all channel titles to C-001..C-NNN.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
import httpx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCRATCH_CSV = Path(
    r"C:\Users\akshi\.gemini\antigravity\brain\363c517d-337e-44bc-9bff-38922a432549\scratch\INvideos.csv"
)
SOURCE_RAW_URL = (
    "https://raw.githubusercontent.com/MayurDeshmukh10/youtube_analysis/master/INvideos.csv"
)

CATEGORY_MAP = {
    26: ["skincare", "beauty", "howto", "routine", "grooming"],
    28: ["tech", "gadgets", "review", "productivity"],
    27: ["education", "college", "study", "career", "campus"],
    22: ["lifestyle", "vlog", "campus", "daily", "college"],
    23: ["comedy", "campus", "relatable", "youth"],
    17: ["fitness", "outdoor", "sports", "wellness"],
    24: ["entertainment", "youth", "culture"],
    10: ["music", "culture", "youth"],
}

KEYWORD_TAGS = [
    ("sunscreen", ["sunscreen", "spf", "skincare", "uv", "summer", "skin"]),
    ("skincare", ["skin", "face", "acne", "glow", "serum", "moisturizer", "beauty", "makeup", "hair"]),
    ("college", ["college", "student", "hostel", "campus", "exam", "study", "university", "fresher"]),
    ("tech", ["phone", "laptop", "unboxing", "tech", "app", "gadget", "camera", "ai"]),
    ("fitness", ["gym", "workout", "fitness", "protein", "run", "cricket", "health"]),
    ("finance", ["budget", "rupee", "money", "invest", "saving", "cheap", "affordable"]),
    ("routine", ["routine", "morning", "night", "daily", "vlog", "grwm", "tips"]),
]


def download_if_needed() -> Path:
    SCRATCH_CSV.parent.mkdir(parents=True, exist_ok=True)
    if not SCRATCH_CSV.exists():
        print(f"Downloading public dataset from {SOURCE_RAW_URL}...")
        with httpx.Client(timeout=60, follow_redirects=True) as client:
            resp = client.get(SOURCE_RAW_URL)
            resp.raise_for_status()
            SCRATCH_CSV.write_bytes(resp.content)
        print(f"Saved {SCRATCH_CSV.stat().st_size:,} bytes to {SCRATCH_CSV}")
    else:
        print(f"Using cached dataset at {SCRATCH_CSV}")
    return SCRATCH_CSV


def infer_content_type(title: str, tags: str, cat_id: int) -> str:
    text = f"{title} {tags}".lower()
    if any(k in text for k in ["review", "unboxing", "honest", "vs ", "test", "comparison"]):
        return "review"
    if any(k in text for k in ["how to", "tutorial", "routine", "guide", "tips", "hack", "step", "diy", "study"]):
        return "tutorial"
    if cat_id in (26, 27, 28) and len(text) > 40:
        return "tutorial" if cat_id in (26, 27) else "review"
    return "short"


def extract_topic_tags(title: str, tags: str, cat_id: int) -> str:
    text = f"{title} {tags}".lower()
    found: list[str] = []
    for tag, needles in KEYWORD_TAGS:
        if any(n in text for n in needles):
            found.append(tag)
    for base_tag in CATEGORY_MAP.get(int(cat_id), ["lifestyle"]):
        if base_tag not in found:
            found.append(base_tag)
    return "|".join(found[:5])


def clean_caption(title: str, desc: str) -> str:
    # Remove any URLs or obvious handles/names, keep clean descriptive text
    raw = f"{title}. {str(desc)[:140] if pd.notna(desc) else ''}"
    raw = re.sub(r"https?://\S+", "", raw)
    raw = re.sub(r"@\w+", "@creator", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    return raw[:220]


def parse_trending_date(s: str) -> str:
    # Format in INvideos.csv is YY.DD.MM e.g. 17.14.11 -> 2017-11-14T00:00:00Z
    parts = str(s).strip().split(".")
    if len(parts) == 3:
        yy, dd, mm = parts
        return f"20{yy}-{mm}-{dd}T12:00:00Z"
    return "2018-06-01T12:00:00Z"


def main() -> None:
    rng = np.random.default_rng(2027)
    csv_path = download_if_needed()
    df = pd.read_csv(csv_path)

    # Sort chronologically and take the latest observation per unique video_id
    df["collected_at_iso"] = df["trending_date"].apply(parse_trending_date)
    df["posted_at_dt"] = pd.to_datetime(df["publish_time"], errors="coerce", utc=True)
    df = df.dropna(subset=["posted_at_dt", "views", "likes", "comment_count"])
    df = df[df["views"] > 1000].copy()
    df = df.sort_values("collected_at_iso").drop_duplicates(subset=["video_id"], keep="last")

    # Prioritize creators in relevant categories (26: Howto/Beauty, 27: Edu, 28: Tech, 22: Blogs, 23: Comedy, 17: Sports/Fitness, 24: Ent)
    preferred_cats = [26, 27, 28, 22, 23, 17, 24]
    df_pref = df[df["category_id"].isin(preferred_cats)].copy()
    counts = df_pref["channel_title"].value_counts()
    eligible_channels = counts[counts >= 10].index.tolist()

    # Score channels so we include a rich mix of Howto/Skincare, Education/College, Tech, Lifestyle, Comedy
    channel_scores = []
    for ch in eligible_channels:
        sub = df_pref[df_pref["channel_title"] == ch]
        primary_cat = int(sub["category_id"].mode().iloc[0])
        kw_hits = sub["title"].str.contains(
            "skin|beauty|makeup|hair|college|student|study|tech|review|fitness|routine|summer|face",
            case=False,
            na=False,
        ).sum()
        cat_bonus = 20 if primary_cat in (26, 27, 28, 22) else 5
        channel_scores.append((ch, cat_bonus + kw_hits * 2 + min(len(sub), 25), primary_cat, len(sub)))

    channel_scores.sort(key=lambda x: x[1], reverse=True)
    # Pick top 48 real channels across categories (ensuring category diversity)
    selected_channels = []
    cat_counts: dict[int, int] = {}
    for ch, score, pcat, n_vids in channel_scores:
        if cat_counts.get(pcat, 0) >= 12 and len(selected_channels) < 42:
            continue
        selected_channels.append(ch)
        cat_counts[pcat] = cat_counts.get(pcat, 0) + 1
        if len(selected_channels) >= 48:
            break

    rows = []
    pricing_profiles = []
    creator_idx = 1

    # Helper to assign deterministic anonymized ID without leaking channel_title
    for ch in selected_channels:
        cid = f"C-{creator_idx:03d}"
        creator_idx += 1
        sub = df_pref[df_pref["channel_title"] == ch].sort_values("posted_at_dt").tail(22).copy()

        median_views = float(sub["views"].median())
        # Simulated follower tier calibrated to real median views (explicitly labelled SIM in pricing profile)
        base_followers = int(np.clip(median_views * rng.uniform(1.6, 3.8), 25_000, 18_000_000))
        growth_drift = rng.uniform(0.98, 1.14)

        primary_cat = int(sub["category_id"].mode().iloc[0])
        archetype_map = {
            26: "Skincare & How-To",
            27: "Campus & Education",
            28: "Tech & Product Review",
            22: "Youth Lifestyle Vlog",
            23: "Campus Comedy & Culture",
            17: "Fitness & Outdoor",
            24: "Youth Entertainment",
        }
        archetype = archetype_map.get(primary_cat, "Youth Lifestyle")

        all_tags: list[str] = []
        for idx_row, (_, r) in enumerate(sub.iterrows()):
            views = int(r["views"])
            likes = int(r["likes"])
            comments = int(r["comment_count"])
            shares = 0  # Not published in INvideos.csv; kept 0 honestly
            eng_rate = round((likes + comments) / max(views, 1), 6)

            # Progressive simulated follower count before vs after post
            frac = idx_row / max(len(sub) - 1, 1)
            f_before = int(base_followers * (1.0 + (growth_drift - 1.0) * frac))
            # Post-hoc follower count recorded later (explicitly flagged as post-hoc leak if used!)
            f_later = int(f_before * (1.0 + 0.015 * np.log1p(views / 50_000)))

            tags_str = extract_topic_tags(str(r["title"]), str(r["tags"]), int(r["category_id"]))
            all_tags.extend(tags_str.split("|"))
            ctype = infer_content_type(str(r["title"]), str(r["tags"]), int(r["category_id"]))
            caption = clean_caption(str(r["title"]), r.get("description", ""))
            vid_hash = hashlib.sha1(str(r["video_id"]).encode()).hexdigest()[:8]

            rows.append(
                {
                    "creator_id": cid,
                    "post_id": f"{cid}-P{idx_row+1:02d}-{vid_hash}",
                    "posted_at": r["posted_at_dt"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "content_type": ctype,
                    "topic_tags": tags_str,
                    "caption": caption,
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "engagement_rate": eng_rate,
                    "follower_count_at_collection": f_before,
                    "follower_count_later": f_later,
                    "is_real": True,
                    "source_url": f"https://www.youtube.com/watch?v={r['video_id']}",
                    "collected_at": r["collected_at_iso"],
                }
            )

        # Simulated INR pricing & operational metadata (clearly SIM)
        # Price scales sub-linearly with expected reach + archetype premium
        est_cost = int(round(np.clip((median_views ** 0.52) * rng.uniform(180, 340), 25_000, 420_000), -3))
        top_tags = pd.Series(all_tags).value_counts().head(4).index.tolist()
        pricing_profiles.append(
            {
                "creator_id": cid,
                "archetype": archetype,
                "primary_topics": top_tags,
                "cost_per_post_inr": est_cost,
                "max_posts": 3 if est_cost <= 140_000 else 2,
                "turnaround_days": int(rng.choice([5, 7, 10])),
                "medical_claims_ok": bool(primary_cat in (26, 27) and rng.random() > 0.35),
                "is_real_posts": True,
                "pricing_label": "SIM",
            }
        )

    # ------------------------------------------------------------------
    # Add clearly-labelled SIM creators (is_real=False) representing
    # modern Indian college/skincare/sunscreen micro-creators + edge cases
    # (e.g. high-growth rising sunscreen tutor, unusual velocity audit case,
    # fading-trend creator, and mega-follower low-ROI celebrity).
    # Note: we shift timestamps of SIM cohort into the same temporal span
    # AND create a clean recent temporal window (2026) OR keep unified
    # chronological indexing so temporal split covers both real & sim cleanly!
    # Wait: let's check INvideos date range — 2017-11 to 2018-06.
    # Let's keep SIM posts in the exact same chronological span (2018-01 to 2018-06)
    # OR normalize relative timeline, so temporal train/test split tests BOTH real and sim!
    # Using 2018-01 to 2018-06 keeps temporal split 100% consistent!
    # ------------------------------------------------------------------
    sim_specs = [
        # (archetype, tags, base_views, trend_slope, eng_base, cost_inr, followers, anomaly_mode, content_mix)
        ("Dermat-Adjacent Skincare Tutor", ["sunscreen", "skincare", "spf", "college", "routine"], 165_000, 0.085, 0.058, 95_000, 210_000, "clean", ["tutorial", "review"]),
        ("Hostel Skincare & Budget Finds", ["sunscreen", "college", "finance", "skincare", "routine"], 128_000, 0.075, 0.062, 75_000, 165_000, "clean", ["short", "tutorial"]),
        ("Campus Science & UV Explainer", ["sunscreen", "spf", "college", "education", "tech"], 192_000, 0.065, 0.052, 110_000, 280_000, "clean", ["tutorial", "review"]),
        ("College Sports & Outdoor Athlete", ["fitness", "outdoor", "sunscreen", "college", "routine"], 145_000, 0.055, 0.049, 85_000, 195_000, "clean", ["short", "review"]),
        ("Men's Grooming & Minimalist Routine", ["skincare", "sunscreen", "routine", "college", "fitness"], 112_000, 0.060, 0.054, 70_000, 150_000, "clean", ["tutorial", "short"]),
        ("Beauty Ingredient Fact-Checker", ["skincare", "sunscreen", "spf", "review", "education"], 215_000, 0.050, 0.055, 130_000, 320_000, "clean", ["review", "tutorial"]),
        # C-055: High predicted reach, unusual engagement spike (Audit: VERIFY / HIGH RISK -> Dissent Ledger!)
        ("Viral Beauty & Trend Hauls", ["sunscreen", "skincare", "routine", "college", "lifestyle"], 240_000, 0.070, 0.012, 115_000, 680_000, "spike_verify", ["short", "review"]),
        # C-056: High-risk erratic engagement pattern + high trend topic
        ("Flash Giveaway & Skincare Shorts", ["sunscreen", "skincare", "college", "lifestyle"], 210_000, 0.060, 0.006, 90_000, 920_000, "high_risk", ["short"]),
        # C-057: Fading trend creator with decent Intel (Dissent Ledger: one post, no scale tranche)
        ("Classic Makeup & Glam Transitions", ["skincare", "lifestyle", "routine"], 180_000, -0.055, 0.041, 105_000, 410_000, "clean", ["short", "tutorial"]),
        # C-058: Mega-follower low-efficiency celebrity (used in Regret Counterfactual!)
        ("Mega Youth Entertainment Star", ["lifestyle", "entertainment", "college", "skincare"], 310_000, -0.015, 0.018, 420_000, 4_800_000, "clean", ["short"]),
        # C-059: Another mega-follower creator for top-follower baseline comparison
        ("Celebrity Campus Comedy Icon", ["comedy", "campus", "college", "lifestyle"], 290_000, -0.010, 0.021, 380_000, 3_900_000, "clean", ["short"]),
        # C-060: Engineering Campus Daily Vlogger
        ("IIT/NIT Campus Hostel Vlogger", ["college", "campus", "lifestyle", "tech", "routine"], 138_000, 0.068, 0.064, 80_000, 175_000, "clean", ["tutorial", "short"]),
    ]

    sim_dates = pd.date_range("2018-01-05", "2018-06-10", periods=14, tz="UTC")
    caption_templates = {
        "sunscreen": [
            "No white cast sunscreen test in 40C campus sun — honest 6-hour wear check",
            "SPF 50 PA++++ matte gel comparison for humid hostel mornings",
            "3 mistakes college students make reapplying sunscreen before afternoon labs",
            "Budget under-500 sunscreen vs luxury mineral SPF under UV camera",
        ],
        "college": [
            "8am lecture survival kit: sweat-proof skincare and quick desk routine",
            "Hostel summer essentials that actually survive dusty campus walks",
            "Full day in engineering campus: testing lightweight non-greasy SPF",
        ],
        "tech": [
            "UV camera lens test: measuring sunscreen coverage after 4 hours outdoors",
            "Best budget productivity setup + daily desk routine for college freshers",
        ],
    }

    for spec in sim_specs:
        archetype, tags, base_views, slope, eng_base, cost_inr, followers, anomaly_mode, cmix = spec
        cid = f"C-{creator_idx:03d}"
        creator_idx += 1

        for i, dt in enumerate(sim_dates):
            trend_mult = float(np.exp(slope * (i - 7)))
            noise = float(rng.lognormal(mean=0.0, sigma=0.22))
            views = int(max(12_000, base_views * trend_mult * noise))

            if anomaly_mode == "spike_verify":
                # Erratic engagement: some posts near-zero comments, sudden suspicious spike in likes
                if i in (5, 9, 12):
                    likes = int(views * 0.14)
                    comments = int(views * 0.0001)
                else:
                    likes = int(views * eng_base * rng.uniform(0.7, 1.3))
                    comments = int(likes * 0.015)
            elif anomaly_mode == "high_risk":
                # Extreme variance + abnormally low comment-to-like ratio
                if i % 3 == 0:
                    views = int(views * 2.6)
                likes = int(views * 0.005 * rng.uniform(0.5, 4.0))
                comments = max(3, int(likes * 0.004))
            else:
                eng_j = eng_base * rng.uniform(0.82, 1.22)
                likes = int(views * eng_j * 0.90)
                comments = int(views * eng_j * 0.10)

            shares = int(likes * rng.uniform(0.04, 0.11))
            eng_rate = round((likes + comments + shares) / max(views, 1), 6)
            f_before = int(followers * (1.0 + 0.006 * i))
            f_later = int(f_before * (1.0 + 0.012 * np.log1p(views / 60_000)))
            ctype = cmix[i % len(cmix)]

            pool = caption_templates.get(tags[0], caption_templates["college"])
            cap = f"[SIM] {pool[i % len(pool)]} (post #{i+1})"

            rows.append(
                {
                    "creator_id": cid,
                    "post_id": f"{cid}-SIM-{i+1:02d}",
                    "posted_at": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "content_type": ctype,
                    "topic_tags": "|".join(tags[:5]),
                    "caption": cap,
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "engagement_rate": eng_rate,
                    "follower_count_at_collection": f_before,
                    "follower_count_later": f_later,
                    "is_real": False,
                    "source_url": f"sim://live2.ai/synthetic/{cid}/{i+1:02d}",
                    "collected_at": "2026-12-30T00:00:00Z",
                }
            )

        pricing_profiles.append(
            {
                "creator_id": cid,
                "archetype": archetype,
                "primary_topics": tags[:4],
                "cost_per_post_inr": cost_inr,
                "max_posts": 3 if cost_inr <= 140_000 else 2,
                "turnaround_days": 6,
                "medical_claims_ok": anomaly_mode == "clean" and ("spf" in tags or "education" in tags),
                "is_real_posts": False,
                "pricing_label": "SIM",
            }
        )

    out_df = pd.DataFrame(rows)
    out_df = out_df.sort_values(["posted_at", "creator_id"]).reset_index(drop=True)
    out_csv = DATA_DIR / "creator_posts.csv"
    out_df.to_csv(out_csv, index=False)

    pricing_json = DATA_DIR / "sim_creator_pricing.json"
    pricing_json.write_text(
        json.dumps(
            {
                "label": "SIM",
                "note": "Simulated INR creator rate cards, turnaround, and brand safety constraints for underwriting optimization.",
                "currency": "INR",
                "creators": pricing_profiles,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    n_real = int(out_df["is_real"].sum())
    n_sim = int((~out_df["is_real"]).sum())
    print(f"Wrote {len(out_df)} total posts ({n_real} REAL, {n_sim} SIM) across {out_df['creator_id'].nunique()} creators -> {out_csv}")
    print(f"Wrote {len(pricing_profiles)} SIM creator pricing profiles -> {pricing_json}")


if __name__ == "__main__":
    main()
