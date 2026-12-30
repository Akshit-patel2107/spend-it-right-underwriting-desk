# FastAPI Specification (`/backend/main.py`)

- `GET /api/health` → Returns active `model_version`, `creators_loaded`, `posts_loaded`.
- `POST /api/parse-goal` `{goal_text}` → Parses natural-language campaign goal into Charter fields + One-Question Rule gate.
- `POST /api/underwrite` `{goal_text, topics, budget_inr, allow_medical_claims, avoid_list, exclude_verify}` → Executes 3 ML agents, Dissent Ledger, Tranche Optimizer, and `NumberGateway`, returning the complete `UnderwritingMemo`.
- `POST /api/challenge` `{memo, query}` → Handles `"Why not C-007?"`, `"Cut the budget to ₹6,00,000"`, and `"Avoid VERIFY creators"`, returning structured diff cards.
- `POST /api/approve` `{memo}` → Locks Pilot tranche, bumps version (`v1.0 → v1.1`), persists to SQLite.
- `GET /api/memo/{memo_id}/pdf` → Streams printable A4 Dossier PDF via ReportLab.
- `GET /api/creators?topics=...` → Returns anonymized candidate pool scores (`C-001`..`C-060`) for orbital visualization.
- `GET /api/eval` → Serves `eval_results.json`, `model_metadata.json`, and data card summary for Judge Mode & `/eval`.
