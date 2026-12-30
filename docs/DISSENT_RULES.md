# Dissent Ledger Resolution Rules

When the three ML agents (**Trend Scout**, **Influencer Intel**, **Campaign Auditor**) disagree on a candidate creator, the underwriting engine settles the conflict deterministically and records the decision in the **Dissent Ledger**:

| Trend Scout | Influencer Intel | Campaign Auditor | Stamped Resolution Rule |
|---|---|---|---|
| `growing` | High / Moderate | `HIGH RISK` | **PILOT ONLY · RESERVE HELD** — Excluded from Scale tranche; reserve held. |
| `fading` | `P50 >= 140K` | `TRUSTED` / `VERIFY` | **ONE POST · NO SCALE TRANCHE** — Single pilot post max; zero scale release. |
| `growing` | High / Moderate | `VERIFY` | **PILOT GATE · VERIFY BEFORE SCALE** — Funded for 1 pilot post; Scale unlocked only after 72h comment-depth verification. |
| Any | Low Marginal ROI | `TRUSTED` | **NOT SELECTED · BENCHED IN REGRET** — Clean audit acknowledged, bypassed for higher risk-adjusted ROI peers. |
| `growing` / `stable` | High | `TRUSTED` | **SCALE TRANCHE ELIGIBLE** — Eligible for Pilot + conditional Scale post-checkpoint. |
