# Model Card — Spend It Right (v1.0.0)

## 1. Model Suite Overview
Spend It Right executes three specialized ML models orchestrated by a constrained tranche optimizer:
1. **Influencer Intel (`intel-quantile-v1.0.0`)**: Three quantile gradient-boosted decision tree regressors ($\alpha = 0.10, 0.50, 0.90$) predicting `log1p(views)` of a creator's next post, wrapped with finite-sample Conformalized Quantile Regression (`cqr_margin_log = 0.2743`) to output calibrated `[P10, P50, P90]` forecast ranges.
   - *Estimator Backend*: `lightgbm.LGBMRegressor(objective="quantile")` (Linux/cloud) or `sklearn.ensemble.HistGradientBoostingRegressor(loss="quantile")` (LightGBM-equivalent histogram GBDT on Windows ARM64 Python 3.14).
2. **Trend Scout (`trend-scout-gbr-v1.0.0`)**: Gradient Boosting Regressor trained on lagged weekly topic view/volume time series to estimate topic momentum score (`[-1, +1]`) and 3–4 week growth interval.
3. **Campaign Auditor (`auditor-iforest-v1.0.0`)**: `IsolationForest` (`contamination=0.10`) with `RobustScaler` on creator engagement dispersion, spike ratio, and comment-to-like ratio, paired with a TF-IDF + `LogisticRegression` content/brand-fit classifier.

## 2. Temporal Causal Discipline (Zero Post-Hoc Leakage)
- **Train/Test Cutoff**: `2018-05-17T00:28:38Z` (773 older train posts, 298 newer holdout posts).
- **Pre-Post Features Used (19 total)**: `creator_recent_median_log_views`, `creator_recent_iqr_log_views`, `creator_recent_last_log_views`, `creator_recent_trend_slope`, `creator_recent_median_eng`, `creator_post_count_prior`, `posting_cadence_days`, `content_type_code`, `log_followers_before`, `topic_trend_score`, `caption_len`, `has_tutorial_kw`, `has_review_kw`, `cap_emb_0..5` (TF-IDF + TruncatedSVD fit strictly on train text).
- **Explicitly Flagged & Excluded Post-Hoc Fields**: `follower_count_later`, `collected_at`, post-publish `views`, `likes`, `comments`, `shares`, `engagement_rate`.

## 3. Temporal Holdout Performance
| Model | MAE (log views) | RMSE (log views) | 80% Interval Coverage |
|---|---:|---:|---:|
| **Influencer Intel (Quantile GBDT)** | **0.4467** | **0.6028** | **85.57%** |
| Creator Recent Average | 0.4491 | 0.6464 | 75.84% |
| LLM Zero-Shot Heuristic | 0.5907 | 0.7853 | 55.70% |

## 4. Limitations & Honest Failures
- Out of 298 future test posts, 30 viral spikes exceeded P90 and 13 underperformed P10.
- In raw unadjusted view count, a single generic 9.2M-follower channel priced at the simulated ₹4.2L cap can exceed the raw views of 5 niche creators; our underwriting desk surfaces this trade-off explicitly in the Regret Counterfactual rather than hiding it.
- Ablation check: shuffling Influencer Intel predictions changes creator Jaccard similarity to `0.222` and reallocates `47.4%` (`₹4,74,000`) of the budget, proving the trained model directly drives allocation decisions.
