# Running Backend

The Python backend requires Python 3.12.

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

The FastAPI health endpoint is available at `http://localhost:8000/api/v1/health`.

The inherited Django application remains available for compatibility checks:

```powershell
cd backend
python manage.py check
python manage.py runserver
```

# Running React Project

```powershell
npm install
npm run dev
```

# Testing

From the `backend/` directory, run:

```powershell
python -m ruff check .
python -m mypy app
python -m pytest -q
```

Pytest generates an HTML coverage report in `backend/htmlcov/` and requires at least 80% coverage.

At repository root, install and run the pre-commit hooks:

```powershell
python -m pre_commit install
python -m pre_commit run --all-files
```
