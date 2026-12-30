"""
Train all three Spend It Right models on /data/creator_posts.csv using a strict
TEMPORAL train/test split and save artifacts into /models.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.auditor import CampaignAuditorModel
from ml.features import (
    FEATURE_COLUMNS,
    POST_HOC_FLAGGED_FIELDS,
    CaptionEmbedder,
    build_temporal_feature_frame,
    compute_topic_momentum_lookup,
)
from ml.trend_scout import TrendScoutModel

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False


MODEL_VERSION = "intel-quantile-v1.0.0"


def make_quantile_regressor(alpha: float):
    if HAS_LIGHTGBM:
        return lgb.LGBMRegressor(
            objective="quantile",
            alpha=alpha,
            n_estimators=160,
            learning_rate=0.05,
            num_leaves=23,
            min_child_samples=15,
            subsample=0.85,
            random_state=2027,
            verbose=-1,
        )
    return HistGradientBoostingRegressor(
        loss="quantile",
        quantile=alpha,
        max_iter=180,
        learning_rate=0.05,
        max_leaf_nodes=23,
        min_samples_leaf=15,
        l2_regularization=0.5,
        random_state=2027,
    )


def train_all() -> dict:
    data_path = ROOT / "data" / "creator_posts.csv"
    models_dir = ROOT / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path)
    df["posted_dt"] = pd.to_datetime(df["posted_at"], utc=True)
    df = df.sort_values("posted_dt").reset_index(drop=True)

    # Strict temporal split at 75th percentile timestamp
    split_ts = df["posted_dt"].quantile(0.75)
    df_train_raw = df[df["posted_dt"] <= split_ts].copy()

    # Fit Trend Scout on training period ONLY for causal feature generation,
    # then fit final deployed Trend Scout on full history
    trend_train = TrendScoutModel().fit(df_train_raw)
    embedder = CaptionEmbedder(n_components=6)
    embedder.fit(df_train_raw["caption"].astype(str) + " " + df_train_raw["topic_tags"].astype(str).str.replace("|", " "))

    feat_all = build_temporal_feature_frame(
        df, topic_lookup=trend_train.topic_table, embedder=embedder, min_prior_posts=2
    )
    train_mask = feat_all["posted_dt"] <= split_ts
    train_df = feat_all[train_mask].copy()
    test_df = feat_all[~train_mask].copy()

    # Reserve last 15% of train_df as conformal calibration split for honest 80% coverage
    cal_cut = int(len(train_df) * 0.85)
    fit_df = train_df.iloc[:cal_cut]
    cal_df = train_df.iloc[cal_cut:]

    X_fit = fit_df[FEATURE_COLUMNS].values
    y_fit = fit_df["target_log_views"].values
    X_cal = cal_df[FEATURE_COLUMNS].values
    y_cal = cal_df["target_log_views"].values

    X_train_full = train_df[FEATURE_COLUMNS].values
    y_train_full = train_df["target_log_views"].values
    X_test = test_df[FEATURE_COLUMNS].values
    y_test = test_df["target_log_views"].values

    # Fit on fit_df to compute conformalized quantile offset (CQR) on cal_df
    q10_cal_m = make_quantile_regressor(0.10).fit(X_fit, y_fit)
    q90_cal_m = make_quantile_regressor(0.90).fit(X_fit, y_fit)
    cal_scores = np.maximum(q10_cal_m.predict(X_cal) - y_cal, y_cal - q90_cal_m.predict(X_cal))
    # Finite-sample 80% conformal adjustment
    cqr_margin = float(np.quantile(cal_scores, 0.82)) if len(cal_scores) > 10 else 0.0

    # Retrain on full temporal train split
    q10_model = make_quantile_regressor(0.10).fit(X_train_full, y_train_full)
    q50_model = make_quantile_regressor(0.50).fit(X_train_full, y_train_full)
    q90_model = make_quantile_regressor(0.90).fit(X_train_full, y_train_full)

    # Evaluate on temporal test split
    p10_raw = q10_model.predict(X_test)
    p50_pred = q50_model.predict(X_test)
    p90_raw = q90_model.predict(X_test)
    p10_pred = np.minimum(p50_pred - 0.05, p10_raw - max(0.0, cqr_margin))
    p90_pred = np.maximum(p50_pred + 0.05, p90_raw + max(0.0, cqr_margin))

    mae_log = float(np.mean(np.abs(y_test - p50_pred)))
    rmse_log = float(np.sqrt(np.mean((y_test - p50_pred) ** 2)))
    coverage_80 = float(np.mean((y_test >= p10_pred) & (y_test <= p90_pred)))

    # Fit deployed Trend Scout & Campaign Auditor on all available historical posts
    trend_full = TrendScoutModel().fit(df)
    auditor = CampaignAuditorModel().fit(df)

    # Save .pkl artefacts
    joblib.dump(q10_model, models_dir / "intel_q10.pkl")
    joblib.dump(q50_model, models_dir / "intel_q50.pkl")
    joblib.dump(q90_model, models_dir / "intel_q90.pkl")
    joblib.dump(embedder, models_dir / "caption_embedder.pkl")
    joblib.dump(trend_full, models_dir / "trend_scout.pkl")
    joblib.dump(auditor, models_dir / "campaign_auditor.pkl")

    backend_name = "lightgbm.LGBMRegressor" if HAS_LIGHTGBM else "sklearn.HistGradientBoostingRegressor (LightGBM-algorithm quantile GBDT)"
    trained_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    metadata = {
        "model_version": MODEL_VERSION,
        "trend_model_version": trend_full.MODEL_VERSION,
        "auditor_model_version": auditor.MODEL_VERSION,
        "estimator_backend": backend_name,
        "trained_at": trained_at,
        "temporal_split_timestamp": split_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "cqr_margin_log": round(cqr_margin, 4),
        "temporal_test_metrics": {
            "mae_log_views": round(mae_log, 4),
            "rmse_log_views": round(rmse_log, 4),
            "interval_80_coverage": round(coverage_80, 4),
        },
        "pre_post_features": FEATURE_COLUMNS,
        "flagged_post_hoc_excluded_fields": POST_HOC_FLAGGED_FIELDS,
    }

    (models_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Save human-readable .txt artefact in /models
    txt_lines = [
        f"Spend It Right — Influencer Intel Quantile Model Artefact",
        f"Model Version: {MODEL_VERSION}",
        f"Estimator: {backend_name}",
        f"Trained At: {trained_at}",
        f"Temporal Split Cutoff: {metadata['temporal_split_timestamp']}",
        f"Train Rows: {len(train_df)} | Test Rows: {len(test_df)}",
        f"CQR 80% Interval Margin (log views): {cqr_margin:.4f}",
        f"Temporal Test MAE (log views): {mae_log:.4f}",
        f"Temporal Test RMSE (log views): {rmse_log:.4f}",
        f"Temporal Test 80% Coverage: {coverage_80:.2%}",
        "",
        "Pre-Post Features Used (strictly causal):",
        *[f"  - {f}" for f in FEATURE_COLUMNS],
        "",
        "Explicitly Flagged & Excluded Post-Hoc Fields (preventing data leakage):",
        *[f"  - {f}" for f in POST_HOC_FLAGGED_FIELDS],
    ]
    (models_dir / "intel_model_summary.txt").write_text("\n".join(txt_lines), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    return metadata


if __name__ == "__main__":
    train_all()
