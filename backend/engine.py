"""
Core Underwriting Engine:
- Loads trained ML models (/models) & dataset (/data)
- Runs Trend Scout, Influencer Intel (quantile P10/P50/P90), and Campaign Auditor
- Resolves conflicts via the Dissent Ledger
- Runs constrained Budget Optimizer across Pilot (40%) / Scale (45%) / Reserve (15%)
- Registers EVERY number in NumberGateway with provenance receipts
- Supports Challenge ("Why not C-007?"), Budget Cut ("Cut to ₹6,00,000"), and Approval
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.features import CONTENT_TYPE_MAP, FEATURE_COLUMNS
from backend.number_gateway import NumberGateway
from backend.llm_layer import generate_guarded_explanation, parse_indian_budget


def format_inr(amount: int | float) -> str:
    """Format integer INR in Indian numbering system (e.g. ₹10,00,000)."""
    n = int(round(amount))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        return f"{sign}₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return f"{sign}₹" + ",".join(reversed(groups)) + "," + last3


def format_compact(n: int | float) -> str:
    v = float(n)
    if abs(v) >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"{v / 1_000:.1f}K"
    return str(int(round(v)))


class UnderwritingEngine:
    def __init__(self) -> None:
        models_dir = ROOT / "models"
        data_dir = ROOT / "data"

        self.q10 = joblib.load(models_dir / "intel_q10.pkl")
        self.q50 = joblib.load(models_dir / "intel_q50.pkl")
        self.q90 = joblib.load(models_dir / "intel_q90.pkl")
        self.embedder = joblib.load(models_dir / "caption_embedder.pkl")
        self.trend_scout = joblib.load(models_dir / "trend_scout.pkl")
        self.auditor = joblib.load(models_dir / "campaign_auditor.pkl")
        self.metadata = json.loads((models_dir / "model_metadata.json").read_text(encoding="utf-8"))
        self.cqr_margin = float(self.metadata.get("cqr_margin_log", 0.25))

        self.posts_df = pd.read_csv(data_dir / "creator_posts.csv")
        self.posts_df["posted_dt"] = pd.to_datetime(self.posts_df["posted_at"], utc=True)

        pricing_raw = json.loads((data_dir / "sim_creator_pricing.json").read_text(encoding="utf-8"))
        self.pricing_map: dict[str, dict] = {c["creator_id"]: c for c in pricing_raw["creators"]}

    def _score_creator(
        self,
        cid: str,
        target_topics: list[str],
        goal_text: str,
        shuffled_intel_seed: int | None = None,
    ) -> dict[str, Any]:
        sub = self.posts_df[self.posts_df["creator_id"] == cid].sort_values("posted_dt")
        profile = self.pricing_map[cid]
        is_real = bool(sub["is_real"].iloc[0])

        # Strictly pre-post summary for next post prediction
        recent = np.log1p(sub["views"].astype(float).values[-5:])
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

        med_eng = float(np.median(sub["engagement_rate"].astype(float).values[-5:]))
        dts = sub["posted_dt"].tail(6).tolist()
        if len(dts) >= 2:
            gaps = np.diff([t.timestamp() / 86400.0 for t in dts])
            cadence = float(np.clip(np.median(gaps), 0.5, 60.0))
        else:
            cadence = 7.0

        # Predominant content type
        dom_ctype = str(sub["content_type"].mode().iloc[0]).lower()
        followers_now = int(sub["follower_count_at_collection"].iloc[-1])

        # Agent 1: Trend Scout
        creator_tags = list(dict.fromkeys(
            t.strip().lower() for s in sub["topic_tags"].astype(str) for t in s.split("|") if t.strip()
        ))
        trend_info = self.trend_scout.score_topics(creator_tags)
        topic_overlap = len(set(creator_tags).intersection({t.lower() for t in target_topics}))
        topic_match = topic_overlap / max(len(target_topics), 1)

        # Build feature vector for Agent 2 (Influencer Intel)
        synth_caption = f"{goal_text} {' '.join(target_topics)} {dom_ctype}"
        emb = self.embedder.transform(pd.Series([synth_caption]))[0]
        feat_row = [
            med_lv,
            iqr_lv,
            last_lv,
            t_slope,
            med_eng,
            float(len(sub)),
            cadence,
            float(CONTENT_TYPE_MAP.get(dom_ctype, 0)),
            float(np.log1p(followers_now)),
            float(trend_info["momentum_score"]),
            float(len(synth_caption)),
            float(dom_ctype == "tutorial"),
            float(dom_ctype == "review"),
            float(emb[0]),
            float(emb[1]),
            float(emb[2]),
            float(emb[3]),
            float(emb[4]),
            float(emb[5]),
        ]
        X_in = np.array([feat_row], dtype=float)

        p10_lv = float(self.q10.predict(X_in)[0])
        p50_lv = float(self.q50.predict(X_in)[0])
        p90_lv = float(self.q90.predict(X_in)[0])
        p10_lv = min(p50_lv - 0.05, p10_lv - max(0.0, self.cqr_margin))
        p90_lv = max(p50_lv + 0.05, p90_lv + max(0.0, self.cqr_margin))

        p10_views = int(max(5_000, round(np.expm1(p10_lv), -2)))
        p50_views = int(max(p10_views + 2_000, round(np.expm1(p50_lv), -2)))
        p90_views = int(max(p50_views + 5_000, round(np.expm1(p90_lv), -2)))

        if shuffled_intel_seed is not None:
            rng = np.random.default_rng(shuffled_intel_seed + hash(cid) % 10_000)
            factor = float(rng.uniform(0.35, 2.2))
            p10_views = int(max(4_000, p10_views * factor))
            p50_views = int(max(p10_views + 2_000, p50_views * factor))
            p90_views = int(max(p50_views + 5_000, p90_views * factor))

        # Agent 3: Campaign Auditor
        audit = self.auditor.audit_creator(sub, target_topics)

        # Risk-adjusted expected utility per post
        trend_mult = 1.0 + 0.35 * trend_info["momentum_score"]
        fit_mult = 0.60 + 0.65 * topic_match + (0.20 if audit["brand_fit_class"] == "HIGH_FIT" else 0.0)
        audit_mult = 1.0 - audit["audit_penalty"]
        uncertainty_penalty = 0.12 * (p90_views - p10_views)
        risk_adj_views = max(1_000.0, (p50_views * audit_mult * trend_mult * fit_mult) - uncertainty_penalty)

        cost = int(profile["cost_per_post_inr"])
        roi_per_1k_inr = risk_adj_views / max(cost / 1_000.0, 1.0)

        return {
            "creator_id": cid,
            "archetype": profile["archetype"],
            "content_type": dom_ctype,
            "topic_tags": creator_tags[:4],
            "topic_match": round(topic_match, 3),
            "is_real": is_real,
            "followers": followers_now,
            "cost_per_post_inr": cost,
            "max_posts": int(profile["max_posts"]),
            "medical_claims_ok": bool(profile["medical_claims_ok"]),
            "p10_views": p10_views,
            "p50_views": p50_views,
            "p90_views": p90_views,
            "median_eng_rate": round(med_eng, 4),
            "p50_engagements": int(round(p50_views * med_eng)),
            "trend": trend_info,
            "audit": audit,
            "risk_adj_views": round(risk_adj_views, 1),
            "roi_per_1k_inr": round(roi_per_1k_inr, 1),
            "source_url_sample": str(sub["source_url"].iloc[-1]),
        }

    def score_all_creators(
        self,
        target_topics: list[str],
        goal_text: str,
        shuffled_intel_seed: int | None = None,
    ) -> list[dict[str, Any]]:
        cids = sorted(self.pricing_map.keys())
        return [
            self._score_creator(cid, target_topics, goal_text, shuffled_intel_seed=shuffled_intel_seed)
            for cid in cids
        ]

    def _resolve_dissent(self, c: dict[str, Any], selected: bool) -> dict[str, Any] | None:
        tailwind = c["trend"]["tailwind"]
        grade = c["audit"]["audit_grade"]
        intel_high = c["p50_views"] >= 140_000

        if tailwind == "growing" and grade == "HIGH RISK":
            return {
                "creator_id": c["creator_id"],
                "conflict": f"Trend Scout: GROWING ({c['trend']['momentum_score']:+.2f}) vs Auditor: HIGH RISK",
                "trend_signal": tailwind.upper(),
                "intel_signal": f"P50 {format_compact(c['p50_views'])}",
                "auditor_signal": grade,
                "resolution_rule": "PILOT ONLY · RESERVE HELD",
                "explanation": "High topic tailwind offset by engagement dispersion; capped at 1 verification pilot post or excluded when safer capacity exists.",
                "selected": selected,
            }
        if intel_high and tailwind == "fading":
            return {
                "creator_id": c["creator_id"],
                "conflict": f"Influencer Intel: {format_compact(c['p50_views'])} vs Trend Scout: FADING ({c['trend']['momentum_score']:+.2f})",
                "trend_signal": "FADING",
                "intel_signal": f"P50 {format_compact(c['p50_views'])}",
                "auditor_signal": grade,
                "resolution_rule": "ONE POST · NO SCALE TRANCHE",
                "explanation": "Strong creator baseline views but fading topic momentum; capped at single pilot post with zero scale tranche.",
                "selected": selected,
            }
        if grade == "VERIFY" and tailwind == "growing":
            return {
                "creator_id": c["creator_id"],
                "conflict": f"Trend Scout: GROWING vs Auditor: VERIFY",
                "trend_signal": "GROWING",
                "intel_signal": f"P50 {format_compact(c['p50_views'])}",
                "auditor_signal": "VERIFY",
                "resolution_rule": "PILOT GATE · VERIFY BEFORE SCALE",
                "explanation": "Unusual engagement velocity flagged for verification; pilot post funded only, scale tranche locked behind 72h comment-depth check.",
                "selected": selected,
            }
        if grade == "TRUSTED" and not intel_high and not selected and c["topic_match"] >= 0.4:
            return {
                "creator_id": c["creator_id"],
                "conflict": "Auditor: TRUSTED vs Influencer Intel: LOW MARGINAL REACH",
                "trend_signal": tailwind.upper(),
                "intel_signal": f"P50 {format_compact(c['p50_views'])}",
                "auditor_signal": "TRUSTED",
                "resolution_rule": "NOT SELECTED · BENCHED IN REGRET",
                "explanation": "Clean audit record, but lower risk-adjusted views per ₹1,000 than selected peers.",
                "selected": False,
            }
        return None

    def underwrite(
        self,
        goal_text: str,
        topics: list[str],
        budget_inr: int,
        allow_medical_claims: bool = False,
        avoid_list: list[str] | None = None,
        exclude_verify: bool = False,
        pinned_creator_id: str | None = None,
        shuffled_intel_seed: int | None = None,
        version: str = "v1.0",
    ) -> dict[str, Any]:
        avoid_list = avoid_list or []
        gw = NumberGateway(model_version=self.metadata["model_version"])

        pilot_budget = int(round(budget_inr * 0.40))
        scale_budget = int(round(budget_inr * 0.45))
        reserve_budget = budget_inr - pilot_budget - scale_budget
        deployable_cap = pilot_budget + scale_budget

        scored = self.score_all_creators(topics, goal_text, shuffled_intel_seed=shuffled_intel_seed)

        # Filter eligible pool
        eligible: list[dict[str, Any]] = []
        for c in scored:
            if not allow_medical_claims and "clinical" in " ".join(avoid_list).lower() and not c["medical_claims_ok"]:
                continue
            if exclude_verify and c["audit"]["audit_grade"] in ("VERIFY", "HIGH RISK"):
                continue
            # Require at least some topic relevance or strong baseline unless pinned
            if c["topic_match"] == 0 and c["creator_id"] != pinned_creator_id:
                continue
            eligible.append(c)

        if len(eligible) < 5:
            eligible = scored

        # Sort by risk-adjusted views per INR
        ranked = sorted(eligible, key=lambda x: x["roi_per_1k_inr"], reverse=True)

        # Constrained tranche-aware optimizer:
        # Step 1: Allocate Pilot posts (1 post per creator, up to pilot_budget)
        # Enforce diversity & audit rules:
        # - HIGH RISK cannot enter scale; max 1 pilot post only if needed or if pinned
        # - Fading trend => max 1 post, no scale tranche
        alloc_map: dict[str, dict[str, int]] = {}  # cid -> {"pilot": int, "scale": int}
        pilot_used = 0
        scale_used = 0

        # Prioritize TRUSTED creators first, allow at most 1 VERIFY creator in pilot if high ROI
        # Cap any single creator's pilot slot at 45% of pilot_budget so Pilot diversifies across 3-5 bets
        max_single_pilot = max(int(pilot_budget * 0.45), 100_000)
        verify_used = 0
        if pinned_creator_id:
            for c in scored:
                if c["creator_id"] == pinned_creator_id and c["cost_per_post_inr"] <= deployable_cap:
                    alloc_map[c["creator_id"]] = {"pilot": 1, "scale": 0}
                    pilot_used += c["cost_per_post_inr"]

        for c in ranked:
            cid = c["creator_id"]
            cost = c["cost_per_post_inr"]
            grade = c["audit"]["audit_grade"]
            if cid in alloc_map:
                continue
            if grade == "HIGH RISK":
                continue
            if grade == "VERIFY" and (verify_used >= 1 or exclude_verify):
                continue
            if cost > max_single_pilot and len(alloc_map) >= 1:
                continue
            if cost > pilot_budget and len(alloc_map) == 0:
                continue
            if pilot_used + cost <= pilot_budget + int(budget_inr * 0.03):
                alloc_map[cid] = {"pilot": 1, "scale": 0}
                pilot_used += cost
                if grade == "VERIFY":
                    verify_used += 1
            if len(alloc_map) >= 6:
                break

        # Step 2: Allocate Scale tranche posts to TRUSTED & non-fading creators in alloc_map (and add 1-2 more if scale room remains)
        # Max spend per creator <= 38% of total budget
        max_creator_spend = int(budget_inr * 0.38)

        # First pass: scale up TRUSTED + growing/stable creators already piloted
        selected_ranked = [c for c in ranked if c["creator_id"] in alloc_map]
        for c in selected_ranked:
            cid = c["creator_id"]
            cost = c["cost_per_post_inr"]
            grade = c["audit"]["audit_grade"]
            tailwind = c["trend"]["tailwind"]
            if grade != "TRUSTED" or tailwind == "fading":
                continue
            cur_posts = alloc_map[cid]["pilot"] + alloc_map[cid]["scale"]
            while (
                cur_posts < c["max_posts"]
                and (cur_posts + 1) * cost <= max_creator_spend
                and scale_used + cost <= scale_budget
                and (pilot_used + scale_used + cost) <= deployable_cap
            ):
                alloc_map[cid]["scale"] += 1
                scale_used += cost
                cur_posts += 1

        # Second pass: if scale budget still has slack, onboard additional TRUSTED creators (pilot+scale or scale-eligible)
        for c in ranked:
            cid = c["creator_id"]
            cost = c["cost_per_post_inr"]
            if cid in alloc_map or c["audit"]["audit_grade"] != "TRUSTED":
                continue
            if scale_used + cost <= scale_budget and (pilot_used + scale_used + cost) <= deployable_cap:
                alloc_map[cid] = {"pilot": 0, "scale": 1}
                scale_used += cost
                if c["trend"]["tailwind"] != "fading" and c["max_posts"] >= 2 and scale_used + cost <= scale_budget:
                    alloc_map[cid]["scale"] += 1
                    scale_used += cost

        # Compute Top-Follower Regret Counterfactual baseline under same deployable_cap
        follower_ranked = sorted(scored, key=lambda x: x["followers"], reverse=True)
        top_follower_picks = []
        tf_spend = 0
        tf_p50_views = 0
        for c in follower_ranked:
            cost = c["cost_per_post_inr"]
            if tf_spend + cost <= deployable_cap:
                posts = min(c["max_posts"], max(1, (deployable_cap - tf_spend) // cost))
                tf_spend += posts * cost
                tf_p50_views += posts * c["p50_views"]
                top_follower_picks.append({"creator_id": c["creator_id"], "posts": posts, "cost": posts * cost, "p50_views": posts * c["p50_views"], "followers": c["followers"]})
            if tf_spend >= deployable_cap * 0.85:
                break

        top_follower_ref = follower_ranked[0]

        # Build allocation cards with NumberGateway receipts
        allocations = []
        total_p10 = 0
        total_p50 = 0
        total_p90 = 0
        total_eng_p50 = 0
        total_allocated = pilot_used + scale_used

        for c in ranked:
            cid = c["creator_id"]
            if cid not in alloc_map:
                continue
            p_posts = alloc_map[cid]["pilot"]
            s_posts = alloc_map[cid]["scale"]
            n_posts = p_posts + s_posts
            pilot_amt = p_posts * c["cost_per_post_inr"]
            scale_amt = s_posts * c["cost_per_post_inr"]
            total_amt = pilot_amt + scale_amt

            a_p10 = n_posts * c["p10_views"]
            a_p50 = n_posts * c["p50_views"]
            a_p90 = n_posts * c["p90_views"]
            a_eng = n_posts * c["p50_engagements"]

            total_p10 += a_p10
            total_p50 += a_p50
            total_p90 += a_p90
            total_eng_p50 += a_eng

            data_label = "REAL" if c["is_real"] else "SIM"
            r_p50 = gw.register(
                f"{cid}_p50", a_p50, format_compact(a_p50), "views", "model", data_label,
                model_version=self.metadata["model_version"],
                confidence_interval=[a_p10, a_p90],
                note=f"Quantile GBDT P10={format_compact(a_p10)}, P90={format_compact(a_p90)} across {n_posts} post(s)",
            )
            r_p10 = gw.register(
                f"{cid}_p10", a_p10, format_compact(a_p10), "views", "model", data_label,
                model_version=self.metadata["model_version"],
                confidence_interval=[a_p10, a_p90],
                note="10th percentile downside view forecast",
            )
            r_p90 = gw.register(
                f"{cid}_p90", a_p90, format_compact(a_p90), "views", "model", data_label,
                model_version=self.metadata["model_version"],
                confidence_interval=[a_p10, a_p90],
                note="90th percentile upside view forecast",
            )
            r_cost = gw.register(
                f"{cid}_spend", total_amt, format_inr(total_amt), "INR", "sim", "SIM",
                model_version="sim-ratecard-v1",
                note=f"{n_posts} post(s) × {format_inr(c['cost_per_post_inr'])} simulated rate",
            )
            r_pilot = gw.register(
                f"{cid}_pilot", pilot_amt, format_inr(pilot_amt), "INR", "optimizer", "SIM",
                model_version="tranche-optimizer-v1",
                note="Immediate pilot release",
            )
            r_scale = gw.register(
                f"{cid}_scale", scale_amt, format_inr(scale_amt), "INR", "optimizer", "SIM",
                model_version="tranche-optimizer-v1",
                note="Conditional scale release post-checkpoint",
            )
            r_trend = gw.register(
                f"{cid}_trend", c["trend"]["momentum_score"], f"{c['trend']['momentum_score']:+.2f}", "score",
                "model", data_label, model_version=self.metadata["trend_model_version"],
                confidence_interval=c["trend"]["growth_interval_pct"],
                note=f"3-4w growth interval {c['trend']['growth_interval_pct'][0]:+.1f}% to {c['trend']['growth_interval_pct'][2]:+.1f}%",
            )

            # Regret counterfactual vs top-followed creator
            # Cost-equivalent reach of backing top_follower_ref with total_amt
            tf_equiv_views = int(round((total_amt / max(top_follower_ref["cost_per_post_inr"], 1)) * top_follower_ref["p50_views"]))
            r_regret = gw.register(
                f"{cid}_regret", tf_equiv_views, format_compact(tf_equiv_views), "views",
                "optimizer", "SIM", note=f"Expected views if {format_inr(total_amt)} went to {top_follower_ref['creator_id']} ({format_compact(top_follower_ref['followers'])} followers)",
            )

            falsifier_views = int(round(c["p10_views"] * 0.95, -2))
            falsifier_eng_pct = round(max(1.2, c["median_eng_rate"] * 70.0), 1)
            r_fal_v = gw.register(f"{cid}_fal_v", falsifier_views, format_compact(falsifier_views), "views", "optimizer", data_label, note="Falsifier view threshold")
            r_fal_e = gw.register(f"{cid}_fal_e", falsifier_eng_pct, f"{falsifier_eng_pct:.1f}%", "eng_rate", "optimizer", data_label, note="Falsifier engagement threshold")

            if s_posts > 0 and p_posts > 0:
                tranche_rule = f"{format_inr(pilot_amt)} pilot now ({p_posts} post) · {format_inr(scale_amt)} scale after checkpoint ({s_posts} post)"
            elif p_posts > 0:
                tranche_rule = f"{format_inr(pilot_amt)} pilot only ({p_posts} post) · Scale locked pending verification"
            else:
                tranche_rule = f"{format_inr(scale_amt)} conditional scale ({s_posts} post) · Released after Phase 1 gate"

            allocations.append(
                {
                    "creator_id": cid,
                    "archetype": c["archetype"],
                    "content_type": c["content_type"],
                    "topic_tags": c["topic_tags"],
                    "is_real": c["is_real"],
                    "data_label": data_label,
                    "pilot_posts": p_posts,
                    "scale_posts": s_posts,
                    "total_posts": n_posts,
                    "cost_per_post_inr": c["cost_per_post_inr"],
                    "pilot_amount_inr": pilot_amt,
                    "scale_amount_inr": scale_amt,
                    "total_amount_inr": total_amt,
                    "p10_views": a_p10,
                    "p50_views": a_p50,
                    "p90_views": a_p90,
                    "p50_engagements": a_eng,
                    "median_eng_rate": c["median_eng_rate"],
                    "audit_grade": c["audit"]["audit_grade"],
                    "audit_flags": c["audit"]["anomaly_flags"],
                    "brand_fit_class": c["audit"]["brand_fit_class"],
                    "trend": c["trend"],
                    "tranche_rule": tranche_rule,
                    "regret_counterfactual": {
                        "baseline_creator_id": top_follower_ref["creator_id"],
                        "baseline_followers": top_follower_ref["followers"],
                        "baseline_equiv_p50_views": tf_equiv_views,
                        "net_advantage_views": a_p50 - tf_equiv_views,
                        "summary": f"Choosing {top_follower_ref['creator_id']} ({format_compact(top_follower_ref['followers'])} followers) with {format_inr(total_amt)} yields ~{format_compact(tf_equiv_views)} P50 views vs {format_compact(a_p50)} here.",
                    },
                    "falsifier": {
                        "views_threshold": falsifier_views,
                        "eng_pct_threshold": falsifier_eng_pct,
                        "rule": f"If Post 1 < {format_compact(falsifier_views)} views or < {falsifier_eng_pct:.1f}% engagement at 72h → freeze scale tranche & reallocate.",
                    },
                    "evidence_receipt": {
                        "source": c["source_url_sample"],
                        "model_version": self.metadata["model_version"],
                        "timestamp": gw.timestamp,
                        "label": data_label,
                    },
                    "receipts": {
                        "p10": r_p10.model_dump(),
                        "p50": r_p50.model_dump(),
                        "p90": r_p90.model_dump(),
                        "spend": r_cost.model_dump(),
                        "pilot": r_pilot.model_dump(),
                        "scale": r_scale.model_dump(),
                        "trend": r_trend.model_dump(),
                        "regret": r_regret.model_dump(),
                        "falsifier_views": r_fal_v.model_dump(),
                        "falsifier_eng": r_fal_e.model_dump(),
                    },
                }
            )

        # Register memo-level numbers in NumberGateway
        r_total_budget = gw.register("total_budget", budget_inr, format_inr(budget_inr), "INR", "manager", "SIM", note="Campaign budget")
        r_pilot_tranche = gw.register("pilot_tranche", pilot_used, format_inr(pilot_used), "INR", "optimizer", "SIM", note="40% Pilot tranche committed now")
        r_scale_tranche = gw.register("scale_tranche", scale_used, format_inr(scale_used), "INR", "optimizer", "SIM", note="45% Scale tranche gated by checkpoints")
        unallocated_reserve = budget_inr - total_allocated
        r_reserve_tranche = gw.register("reserve_tranche", unallocated_reserve, format_inr(unallocated_reserve), "INR", "optimizer", "SIM", note="Reserve held for opportunities & falsifier cover")
        r_tot_p50 = gw.register("total_p50", total_p50, format_compact(total_p50), "views", "model", "REAL", confidence_interval=[total_p10, total_p90], note="Portfolio P50 expected views with 80% interval")
        r_tot_p10 = gw.register("total_p10", total_p10, format_compact(total_p10), "views", "model", "REAL", note="Portfolio P10 downside views")
        r_tot_p90 = gw.register("total_p90", total_p90, format_compact(total_p90), "views", "model", "REAL", note="Portfolio P90 upside views")
        r_tf_p50 = gw.register("tf_baseline_p50", tf_p50_views, format_compact(tf_p50_views), "views", "optimizer", "SIM", note="Top-Follower Baseline expected views under same budget")
        delta_vs_tf = total_p50 - tf_p50_views
        r_tf_delta = gw.register("tf_delta", delta_vs_tf, f"{'+' if delta_vs_tf >= 0 else ''}{format_compact(delta_vs_tf)}", "views", "optimizer", "SIM", note="Net P50 view gain over Top-Follower Baseline")

        # Dissent Ledger
        dissent_entries = []
        selected_ids = {a["creator_id"] for a in allocations}
        for c in ranked:
            entry = self._resolve_dissent(c, selected=(c["creator_id"] in selected_ids))
            if entry:
                dissent_entries.append(entry)
        # Ensure at least one of each key disagreement archetype appears when present in pool
        dissent_entries = dissent_entries[:5]

        # Overall confidence
        trusted_share = sum(a["total_amount_inr"] for a in allocations if a["audit_grade"] == "TRUSTED") / max(total_allocated, 1)
        overall_conf = "HIGH" if trusted_share >= 0.80 else ("MODERATE" if trusted_share >= 0.55 else "CAUTIOUS")

        # Deterministic File No & hash
        memo_hash = hashlib.sha256(f"{goal_text}|{budget_inr}|{version}|{','.join(sorted(selected_ids))}".encode()).hexdigest()[:8].upper()
        file_no = f"47-{memo_hash[:3]}"

        # Guarded LLM / Template summary
        gw.register("creator_count", len(allocations), str(len(allocations)), "creators", "optimizer", "SIM", note="Number of underwritten creators")
        delta_phrase = (
            f"outperforming the Top-Follower Baseline ({format_compact(tf_p50_views)}) by {format_compact(delta_vs_tf)} views"
            if delta_vs_tf >= 0
            else f"trading {format_compact(abs(delta_vs_tf))} raw baseline views ({format_compact(tf_p50_views)}) for niche topic fit, creator diversification, and staged downside protection"
        )
        ctx = (
            f"Budget: {format_inr(budget_inr)}. Creators: {len(allocations)}. Pilot: {format_inr(pilot_used)}. Scale: {format_inr(scale_used)}. "
            f"Reserve: {format_inr(unallocated_reserve)}. Portfolio P50: {format_compact(total_p50)} views "
            f"(80% interval {format_compact(total_p10)} to {format_compact(total_p90)}). "
            f"Top-follower baseline: {format_compact(tf_p50_views)} views (delta {format_compact(abs(delta_vs_tf))})."
        )
        fb_summary = (
            f"Underwritten {format_inr(budget_inr)} across {len(allocations)} creators with {format_inr(pilot_used)} Pilot "
            f"and {format_inr(scale_used)} Scale gated on 72h checkpoints, holding {format_inr(unallocated_reserve)} in Reserve. "
            f"Expected reach is {format_compact(total_p50)} views [{format_compact(total_p10)}–{format_compact(total_p90)}], "
            f"{delta_phrase}."
        )
        narrative = generate_guarded_explanation(ctx, fb_summary, gw)

        return {
            "memo_id": f"MEMO-{memo_hash}",
            "file_no": file_no,
            "version": version,
            "status": "DRAFT_UNDERWRITTEN",
            "created_at": gw.timestamp,
            "charter": {
                "goal_text": goal_text,
                "topics": topics,
                "budget_inr": budget_inr,
                "allow_medical_claims": allow_medical_claims,
                "avoid_list": avoid_list,
                "exclude_verify": exclude_verify,
            },
            "summary": {
                "total_budget_inr": budget_inr,
                "pilot_inr": pilot_used,
                "scale_inr": scale_used,
                "reserve_inr": unallocated_reserve,
                "pilot_pct": round(pilot_used / max(budget_inr, 1) * 100, 1),
                "scale_pct": round(scale_used / max(budget_inr, 1) * 100, 1),
                "reserve_pct": round(unallocated_reserve / max(budget_inr, 1) * 100, 1),
                "expected_p10_views": total_p10,
                "expected_p50_views": total_p50,
                "expected_p90_views": total_p90,
                "expected_p50_engagements": total_eng_p50,
                "overall_confidence": overall_conf,
                "narrative": narrative["text"],
                "llm_guard_status": narrative["guard_status"],
            },
            "regret_summary": {
                "baseline_label": "Most-Followed Creators (SIM rate cards)",
                "baseline_picks": top_follower_picks,
                "baseline_total_spend_inr": tf_spend,
                "baseline_p50_views": tf_p50_views,
                "underwritten_p50_views": total_p50,
                "net_view_delta": delta_vs_tf,
            },
            "allocations": allocations,
            "dissent_ledger": dissent_entries,
            "checkpoints": [
                {
                    "phase": "T+0h · Pilot Lock",
                    "rule": f"Release {format_inr(pilot_used)} Pilot tranche across {sum(1 for a in allocations if a['pilot_posts'] > 0)} pilot creators.",
                    "threshold": "Deliverable brief & non-clinical/compliant script sign-off",
                },
                {
                    "phase": "T+72h · Falsifier Gate",
                    "rule": f"Verify Post 1 views >= P10 threshold and comment-to-like stability before unlocking {format_inr(scale_used)} Scale tranche.",
                    "threshold": "Hold & reallocate Reserve if >=2 falsifiers trip",
                },
                {
                    "phase": "T+14d · Scale & Reserve Settlement",
                    "rule": f"Deploy {format_inr(unallocated_reserve)} Reserve into top-performing creators or hedge fading topics.",
                    "threshold": f"Target portfolio P50 {format_compact(total_p50)} views",
                },
            ],
            "receipts": {
                "total_budget": r_total_budget.model_dump(),
                "pilot_tranche": r_pilot_tranche.model_dump(),
                "scale_tranche": r_scale_tranche.model_dump(),
                "reserve_tranche": r_reserve_tranche.model_dump(),
                "total_p50": r_tot_p50.model_dump(),
                "total_p10": r_tot_p10.model_dump(),
                "total_p90": r_tot_p90.model_dump(),
                "tf_baseline_p50": r_tf_p50.model_dump(),
                "tf_delta": r_tf_delta.model_dump(),
            },
            "all_receipts": [r.model_dump() for r in gw.receipts.values()],
        }

    def challenge(
        self,
        current_memo: dict[str, Any],
        query: str,
    ) -> dict[str, Any]:
        """
        Handles Screen 4 challenges:
        - Creator query: "Why not C-007?"
        - Budget cut: "Cut the budget to ₹6,00,000"
        - Policy toggle: "Avoid VERIFY creators" / "Pin C-055"
        """
        import re

        charter = current_memo["charter"]
        low = query.lower()

        # 1. Budget cut / change detected
        if any(k in low for k in ["cut", "budget", "reduce", "increase", "₹", "lakh", "lac", "600", "6,00", "5,00", "8,00"]):
            new_budget = parse_indian_budget(query)
            if new_budget != charter["budget_inr"]:
                revised = self.underwrite(
                    goal_text=charter["goal_text"],
                    topics=charter["topics"],
                    budget_inr=new_budget,
                    allow_medical_claims=charter["allow_medical_claims"],
                    avoid_list=charter["avoid_list"],
                    exclude_verify=charter["exclude_verify"],
                    version="v1.1",
                )
                old_ids = {a["creator_id"]: a for a in current_memo["allocations"]}
                new_ids = {a["creator_id"]: a for a in revised["allocations"]}
                dropped = [old_ids[cid] for cid in old_ids if cid not in new_ids]
                shrunk = [
                    {
                        "creator_id": cid,
                        "old_amount_inr": old_ids[cid]["total_amount_inr"],
                        "new_amount_inr": new_ids[cid]["total_amount_inr"],
                        "delta_inr": new_ids[cid]["total_amount_inr"] - old_ids[cid]["total_amount_inr"],
                    }
                    for cid in old_ids
                    if cid in new_ids and old_ids[cid]["total_amount_inr"] != new_ids[cid]["total_amount_inr"]
                ]
                return {
                    "challenge_type": "budget_reunderwrite",
                    "query": query,
                    "diff": {
                        "old_budget_inr": charter["budget_inr"],
                        "new_budget_inr": new_budget,
                        "pilot_delta_inr": revised["summary"]["pilot_inr"] - current_memo["summary"]["pilot_inr"],
                        "scale_delta_inr": revised["summary"]["scale_inr"] - current_memo["summary"]["scale_inr"],
                        "reserve_delta_inr": revised["summary"]["reserve_inr"] - current_memo["summary"]["reserve_inr"],
                        "expected_p50_delta": revised["summary"]["expected_p50_views"] - current_memo["summary"]["expected_p50_views"],
                        "dropped_creators": dropped,
                        "shrunk_creators": shrunk,
                    },
                    "revised_memo": revised,
                }

        # 2. Avoid VERIFY creators
        if "verify" in low and any(k in low for k in ["avoid", "remove", "drop", "exclude", "no"]):
            revised = self.underwrite(
                goal_text=charter["goal_text"],
                topics=charter["topics"],
                budget_inr=charter["budget_inr"],
                allow_medical_claims=charter["allow_medical_claims"],
                avoid_list=charter["avoid_list"],
                exclude_verify=True,
                version="v1.1",
            )
            old_ids = {a["creator_id"]: a for a in current_memo["allocations"]}
            new_ids = {a["creator_id"]: a for a in revised["allocations"]}
            return {
                "challenge_type": "policy_reunderwrite",
                "query": query,
                "diff": {
                    "old_budget_inr": charter["budget_inr"],
                    "new_budget_inr": charter["budget_inr"],
                    "pilot_delta_inr": revised["summary"]["pilot_inr"] - current_memo["summary"]["pilot_inr"],
                    "scale_delta_inr": revised["summary"]["scale_inr"] - current_memo["summary"]["scale_inr"],
                    "reserve_delta_inr": revised["summary"]["reserve_inr"] - current_memo["summary"]["reserve_inr"],
                    "expected_p50_delta": revised["summary"]["expected_p50_views"] - current_memo["summary"]["expected_p50_views"],
                    "dropped_creators": [old_ids[c] for c in old_ids if c not in new_ids],
                    "shrunk_creators": [],
                },
                "revised_memo": revised,
            }

        # 3. Creator challenge ("Why not C-007?")
        m_cid = re.search(r"c-\d{3}", low)
        target_cid = m_cid.group(0).upper() if m_cid else "C-007"
        if target_cid not in self.pricing_map:
            target_cid = "C-007"

        target_score = self._score_creator(target_cid, charter["topics"], charter["goal_text"])
        allocs = current_memo["allocations"]
        benchmark = allocs[-1] if allocs else None
        bench_score = self._score_creator(benchmark["creator_id"], charter["topics"], charter["goal_text"]) if benchmark else target_score

        gw = NumberGateway(model_version=self.metadata["model_version"])
        t_lbl = "REAL" if target_score["is_real"] else "SIM"
        gw.register("chal_p50", target_score["p50_views"], format_compact(target_score["p50_views"]), "views", "model", t_lbl)
        gw.register("chal_cost", target_score["cost_per_post_inr"], format_inr(target_score["cost_per_post_inr"]), "INR", "sim", "SIM")
        gw.register("chal_roi", target_score["roi_per_1k_inr"], f"{target_score['roi_per_1k_inr']:.1f}", "views/1k_INR", "optimizer", t_lbl)
        gw.register("bench_p50", bench_score["p50_views"], format_compact(bench_score["p50_views"]), "views", "model", "REAL" if bench_score["is_real"] else "SIM")
        gw.register("bench_roi", bench_score["roi_per_1k_inr"], f"{bench_score['roi_per_1k_inr']:.1f}", "views/1k_INR", "optimizer", "SIM")

        # Also run what-if memo forcing target_cid in
        what_if_memo = self.underwrite(
            goal_text=charter["goal_text"],
            topics=charter["topics"],
            budget_inr=charter["budget_inr"],
            allow_medical_claims=charter["allow_medical_claims"],
            avoid_list=charter["avoid_list"],
            exclude_verify=charter["exclude_verify"],
            pinned_creator_id=target_cid,
            version="v1.1",
        )
        net_plan_delta = what_if_memo["summary"]["expected_p50_views"] - current_memo["summary"]["expected_p50_views"]
        gw.register("net_delta", net_plan_delta, format_compact(net_plan_delta), "views", "optimizer", "SIM")

        fb = (
            f"{target_cid} ({target_score['archetype']}) carries audit grade {target_score['audit']['audit_grade']} "
            f"and {target_score['trend']['tailwind']} trend, delivering {format_compact(target_score['p50_views'])} P50 views "
            f"at {format_inr(target_score['cost_per_post_inr'])} ({target_score['roi_per_1k_inr']:.1f} risk-adj views per ₹1K) "
            f"vs selected {bench_score['creator_id']} at {bench_score['roi_per_1k_inr']:.1f}. "
            f"Forcing {target_cid} into the pilot shifts portfolio P50 by {format_compact(net_plan_delta)} views."
        )
        narr = generate_guarded_explanation(fb, fb, gw)

        return {
            "challenge_type": "creator_compare",
            "query": query,
            "target_creator": target_score,
            "benchmark_creator": bench_score,
            "net_plan_p50_delta": net_plan_delta,
            "explanation": narr["text"],
            "llm_guard_status": narr["guard_status"],
            "what_if_memo": what_if_memo,
            "receipts": [r.model_dump() for r in gw.receipts.values()],
        }
