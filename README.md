[![CI](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml/badge.svg)](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml)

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
npm run test
npm run build
npm run lint
```

Vite forwards `/api` requests to `http://localhost:8000`. Start the backend first, then open the frontend dev server. The Home page shows `API: ok` when the health endpoint is reachable and `API: unavailable` when it is not. Unknown routes render a 404 page.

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

## CI and merge protection

GitHub Actions runs separate `Backend checks` and `Frontend checks` jobs for pull requests targeting `main`. In repository settings, protect `main` and require both checks to pass before merging; this repository setting cannot be configured from the workflow file alone.
