# Ethics, Privacy & Anti-Accusation Note

1. **Public Data & Zero Outreach**: Only public historical post metrics (`INvideos.csv`) and clearly-labelled synthetic (`SIM`) fixtures are used. No creators are contacted, scraped privately, or profiled with PII.
2. **Strict Anonymization**: All UI screens, API responses, CSV files, PDFs, and submission reports display anonymized IDs (`C-001`..`C-060`) only.
3. **Non-Accusatory Audit Language**: Campaign Auditor outputs are framed exclusively as risk-management verification steps (`"Unusual engagement velocity — verify organic distribution before scaling"`, `"Low comment-to-like ratio — confirm genuine audience conversation"`). The system explicitly asserts against accusatory terms such as *"fake"* or *"fraud"* in code.
4. **Numeric Honesty (NumberGateway)**: LLMs are strictly sandboxed to intent parsing and prose synthesis over pre-computed receipts. Any LLM response containing an unverified number is rejected by `LLMNumericGuard`.
5. **Dual-Sided Counterfactual Transparency**: Both wins and losses against the Most-Followed Creator Baseline and out-of-interval forecast misses are displayed openly to prevent false certainty.
