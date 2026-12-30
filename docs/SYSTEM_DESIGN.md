# System Design — Spend It Right

```
+-----------------------------------------------------------------------------+
|  NEXT.JS 14 UNDERWRITING DESK (/frontend)                                   |
|  Briefing Desk -> Campaign Charter -> Underwriting Memo -> Challenge -> Lock|
|  - NumberWithReceipt (every metric carries provenance + REAL/SIM badge)     |
|  - Judge Mode Drawer & /eval (calibration, baselines, ablation, receipts)   |
+--------------------------------------+--------------------------------------+
                                       | HTTPS JSON (NEXT_PUBLIC_API_URL)
                                       v
+-----------------------------------------------------------------------------+
|  FASTAPI UNDERWRITING API (/backend)                                        |
|  - /api/parse-goal  -> LLM Intent Parser + One-Question Rule                |
|  - /api/underwrite  -> 3 ML Agents + Dissent Ledger + Tranche Optimizer     |
|  - /api/challenge   -> Creator Compare ("Why not C-007?") & Budget Cut Diff |
|  - /api/approve     -> Pilot Lock + ReportLab Dossier PDF (/pdf)            |
|  - NumberGateway & LLMNumericGuard (rejects any LLM-invented numeric token) |
+-------------------+---------------------------+-----------------------------+
                    |                           |
                    v                           v
+----------------------------------+  +---------------------------------------+
|  ML MODELS (/models & /ml)       |  |  DATA & EVAL (/data & /eval)          |
|  1. Trend Scout (GBR)            |  |  - creator_posts.csv (1023 REAL,      |
|  2. Influencer Intel (Quantile   |  |    168 SIM, anonymized C-001..C-060)   |
|     GBDT P10/P50/P90 + CQR)      |  |  - sim_creator_pricing.json (SIM)     |
|  3. Campaign Auditor (Isolation  |  |  - run_eval.py -> JSON + 4 PDF charts |
|     Forest + Content Fit Clf)    |  +---------------------------------------+
+----------------------------------+
```
