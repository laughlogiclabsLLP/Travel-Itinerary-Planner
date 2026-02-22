PYTHON ?= python

.PHONY: setup dev-api dev-web test backend-test frontend-test lint seed

setup:
	$(PYTHON) -m pip install -r backend/requirements-dev.txt
	npm install

dev-api:
	cd backend && $(PYTHON) -m uvicorn app.main:app --reload

dev-web:
	npm run dev

seed:
	cd backend && $(PYTHON) -m app.seed

test: backend-test frontend-test

backend-test:
	cd backend && $(PYTHON) -m pytest -q

frontend-test:
	npm test

lint:
	cd backend && $(PYTHON) -m ruff check .
	cd backend && $(PYTHON) -m mypy app
	npm run lint
