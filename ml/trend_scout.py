"""
Agent 1: Trend Scout
Analyzes topic time series from creator_posts.csv and fits a gradient-boosted
next-window momentum regressor to output topic momentum scores + 3-4 week growth intervals.
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor

from ml.features import compute_topic_momentum_lookup


class TrendScoutModel:
    """Real time-series momentum model across topic tags."""

    MODEL_VERSION = "trend-scout-gbr-v1.0.0"

    def __init__(self) -> None:
        self.reg = GradientBoostingRegressor(
            n_estimators=80, max_depth=3, learning_rate=0.06, random_state=2027
        )
        self.topic_table: dict[str, dict[str, Any]] = {}
        self.is_fitted = False

    def fit(self, df: pd.DataFrame) -> "TrendScoutModel":
        work = df.copy()
        work["posted_dt"] = pd.to_datetime(work["posted_at"], utc=True)
        work["week"] = work["posted_dt"].dt.tz_localize(None).dt.to_period("W").apply(lambda p: p.start_time)

        # Build supervised weekly lagged samples across topics
        exploded = []
        for _, r in work.iterrows():
            for tag in str(r["topic_tags"]).split("|"):
                t = tag.strip().lower()
                if t:
                    exploded.append({"week": r["week"], "tag": t, "views": float(r["views"])})
        exp = pd.DataFrame(exploded)

        X_rows, y_rows = [], []
        for tag, grp in exp.groupby("tag"):
            wk = grp.groupby("week").agg(mean_v=("views", "mean"), n=("views", "count")).sort_index()
            if len(wk) < 5:
                continue
            lv = np.log1p(wk["mean_v"].values)
            cnt = wk["n"].values
            for i in range(3, len(lv) - 1):
                lag1 = lv[i] - lv[i - 1]
                lag2 = lv[i] - lv[i - 2]
                vol_r = (cnt[i] - np.mean(cnt[max(0, i - 3) : i])) / max(np.mean(cnt[max(0, i - 3) : i]), 1.0)
                X_rows.append([lv[i], lag1, lag2, float(vol_r)])
                y_rows.append(float(lv[i + 1] - lv[i]))

        if len(X_rows) >= 12:
            self.reg.fit(np.array(X_rows), np.array(y_rows))
            self.is_fitted = True

        self.topic_table = compute_topic_momentum_lookup(df)
        # Calibrate 3-4 week forecast interval using GBR delta when fitted
        if self.is_fitted:
            for tag, grp in exp.groupby("tag"):
                wk = grp.groupby("week").agg(mean_v=("views", "mean"), n=("views", "count")).sort_index()
                if len(wk) >= 4 and tag in self.topic_table:
                    lv = np.log1p(wk["mean_v"].values)
                    cnt = wk["n"].values
                    lag1 = lv[-1] - lv[-2]
                    lag2 = lv[-1] - lv[-3]
                    vol_r = (cnt[-1] - np.mean(cnt[-4:-1])) / max(np.mean(cnt[-4:-1]), 1.0)
                    pred_delta = float(self.reg.predict([[lv[-1], lag1, lag2, float(vol_r)]])[0])
                    blended = 0.65 * self.topic_table[tag]["momentum_score"] + 0.35 * float(np.tanh(pred_delta * 3.0))
                    mid_pct = round(float(np.clip(blended * 32.0, -24.0, 42.0)), 1)
                    half_w = round(float(max(8.0, (self.topic_table[tag]["growth_interval_pct"][2] - self.topic_table[tag]["growth_interval_pct"][0]) / 2.0)), 1)
                    self.topic_table[tag]["momentum_score"] = round(blended, 3)
                    self.topic_table[tag]["growth_interval_pct"] = [
                        round(mid_pct - half_w, 1),
                        mid_pct,
                        round(mid_pct + half_w, 1),
                    ]
                    if blended >= 0.14:
                        self.topic_table[tag]["tailwind"] = "growing"
                    elif blended <= -0.12:
                        self.topic_table[tag]["tailwind"] = "fading"
                    else:
                        self.topic_table[tag]["tailwind"] = "stable"
        return self

    def score_topics(self, topics: list[str]) -> dict[str, Any]:
        matched = [self.topic_table[t.lower()] for t in topics if t.lower() in self.topic_table]
        if not matched:
            return {
                "momentum_score": 0.05,
                "growth_interval_pct": [-6.0, 4.0, 14.0],
                "tailwind": "stable",
                "series": [85000, 88000, 91000, 90000, 93000, 95000],
            }
        avg_m = float(np.mean([m["momentum_score"] for m in matched]))
        low = round(float(np.mean([m["growth_interval_pct"][0] for m in matched])), 1)
        mid = round(float(np.mean([m["growth_interval_pct"][1] for m in matched])), 1)
        high = round(float(np.mean([m["growth_interval_pct"][2] for m in matched])), 1)
        tailwind = "growing" if avg_m >= 0.14 else ("fading" if avg_m <= -0.12 else "stable")
        return {
            "momentum_score": round(avg_m, 3),
            "growth_interval_pct": [low, mid, high],
            "tailwind": tailwind,
            "series": matched[0]["series"],
        }
