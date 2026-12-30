# Spend It Right — The Campaign Underwriting Desk

> **"Don't buy creators. Underwrite a campaign with staged money and falsifiable claims."**
> Live2.ai · EnCode 2027 · UDGAM · E-Cell IIT Guwahati

Spend It Right converts a plain-language campaign goal + budget (e.g. `₹10,00,000` sunscreen launch for college students) into an auditable **Underwriting Memo** powered by three ML agents (**Trend Scout**, **Influencer Intel**, **Campaign Auditor**), a **Dissent Ledger**, a constrained **Pilot/Scale/Reserve Optimizer**, and a strict **NumberGateway** that prevents LLM-invented numbers.

---

## Quick Reproduce (<= 5 Commands)

```bash
# 1. Install Python dependencies & train ML models + run eval
python -m venv .venv && .\.venv\Scripts\activate
pip install -r backend/requirements.txt

# 2. Train Trend Scout, Influencer Intel (Quantile GBDT + CQR), and Campaign Auditor
python ml/train.py && python eval/run_eval.py

# 3. Start FastAPI backend (port 8000)
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 4. In a second terminal, install & launch Next.js 14 frontend (port 3000)
cd frontend && npm install && npm run dev
```

Open `http://localhost:3000` (Desk) and `http://localhost:3000/eval` (Evaluation & Calibration).

---

## Repository Structure

```text
spend-it-right/
├── frontend/          # Next.js 14 (App Router) + Tailwind + Framer Motion + Recharts
├── backend/           # FastAPI + NumberGateway + LLMNumericGuard + Optimizer + PDF export
├── ml/                # Feature pipeline, Trend Scout, Influencer Intel, Campaign Auditor, MODEL_CARD.md
├── models/            # Saved .pkl + .txt model artifacts & model_metadata.json
├── data/              # creator_posts.csv (1,023 REAL + 168 SIM, anonymized C-001..C-060) + sim_creator_pricing.json + sources.md
├── eval/              # run_eval.py + outputs/eval_results.json + 4 PDF-ready charts
├── docs/              # SYSTEM_DESIGN.md, DATA_CARD.md, ETHICS_NOTE.md, generate_report.py
├── render.yaml        # One-click Render deployment for FastAPI backend
└── REPORT.pdf         # <=5 page technical & evaluation report
```

---

## Public Deployment Instructions (Vercel + Render)

### 1. Deploy Backend to Render
1. Push `/spend-it-right` to a GitHub repository.
2. In Render, click **New → Blueprint** and select the repo (`render.yaml` is pre-configured).
3. Optional: set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in Render Environment Variables (if unset, deterministic `NumberGateway`-verified prose synthesis runs automatically).
4. Note your public backend URL, e.g. `https://spend-it-right-api.onrender.com`.

### 2. Deploy Frontend to Vercel
1. Import the repo in Vercel and set **Root Directory** to `frontend`.
2. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL` = `https://spend-it-right-api.onrender.com`
3. Deploy — the live public desk and `/eval` page are immediately reachable on desktop and mobile.
