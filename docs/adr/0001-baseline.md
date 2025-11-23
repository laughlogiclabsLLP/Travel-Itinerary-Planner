# ADR 0001: Inherited repository baseline

- Status: Accepted
- Date: 2025-11-22
- Context: Sprint 1 begins from the repository state tagged `v0.0.0-baseline`.

## Inherited state

The repository currently contains a small Django 5.0 application and a Vite/React 18 frontend.

### Backend

- Entry point: `backend/manage.py` runs the Django project.
- Django project: `backend/travel_itenary_planner/` contains settings, URL configuration, ASGI, and WSGI modules.
- Application: `backend/TIP/` contains the generated Django app structure, including an empty `models.py`, `views.py`, and `tests.py`.
- Database: SQLite is configured for local development at `backend/db.sqlite3`.
- Migrations: the `TIP` app has an initial migrations package with no migration modules yet.
- Current route: Django serves the generated admin route at `/admin/` only.
- Dependency setup: Django is not pinned in a requirements file in the inherited state.

### Frontend

- Entry point: `frontend/src/main.jsx` mounts `App.jsx`.
- Framework: React 18 with React Router 6 and Vite 5.
- Routes: Home, About, Contact, Login, and Register components exist under `frontend/src/routes/`.
- Styling: CSS files are present; no Tailwind dependency or configuration is present.
- Scripts: `dev`, `build`, `lint`, and `preview` are available.
- Testing: no Vitest or Testing Library dependency or test script is present.
- API integration: no frontend API client or backend health-status integration is present yet.

### Tooling and repository

- There is no Python requirements file or `pyproject.toml`.
- No Ruff, mypy, pytest, pre-commit, or coverage configuration is present.
- No GitHub Actions workflow is present in the inherited state.
- The root package uses npm and includes ESLint configuration.
- The README has only brief backend and frontend run notes.
- Planning documents are under `docs/` and ticket state is tracked under `docs/agent/`.

## Decision

Keep the existing Django and React application boundaries during the baseline audit.
Do not delete or rewrite inherited code yet.

Sprint 1 will incrementally add the structure and tooling required by the plan:

1. Normalize Python and editor configuration.
2. Restructure and migrate the backend to the planned FastAPI application shape in TIP-102.
3. Add Python testing, linting, and type-checking tools in TIP-103.
4. Upgrade the frontend scaffold and add routing and test tooling in TIP-104.
5. Add CI, setup documentation, and sprint close-out work in later tickets.

## Consequences

- The inherited Django code is preserved until its planned restructuring ticket.
- SQLite and Django are temporary baseline details, not final architecture commitments.
- The planned FastAPI, SQLAlchemy, Alembic, and PostgreSQL stack is not yet implemented.
- Future tickets must verify that the migration from this baseline does not lose existing source or route behavior.
- Existing root files and the `frontend/` directory remain in place until explicitly moved or replaced by a scoped ticket.
