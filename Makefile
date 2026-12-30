.PHONY: train eval test guard dev-backend dev-frontend build

train:
	python ml/train.py

eval:
	python eval/run_eval.py

guard:
	python scripts/check_no_creator_names.py

test:
	python -m unittest discover -s backend/tests -v

dev-backend:
	uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

dev-frontend:
	cd frontend && npm run dev

build:
	cd frontend && npm run build
