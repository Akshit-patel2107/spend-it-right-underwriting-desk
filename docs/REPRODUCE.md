# Reproduction Guide (<= 5 Commands)

```bash
# 1. Create virtual environment & install Python dependencies
python -m venv .venv && .\.venv\Scripts\activate && pip install -r backend/requirements.txt

# 2. Train ML models & run all 4 evaluation checks + ablation
python ml/train.py && python eval/run_eval.py

# 3. Run privacy/audit guard & backend unit tests
python scripts/check_no_creator_names.py && python -m unittest discover -s backend/tests -v

# 4. Launch FastAPI backend (Terminal 1)
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 5. Launch Next.js frontend (Terminal 2)
cd frontend && npm install && npm run dev
```
