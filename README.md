[![CI](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml/badge.svg)](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml)

# Travel Itinerary Planner

A travel-planning application with a FastAPI backend and a React frontend. The frontend requests live API health information and provides routed starter pages for future itinerary features.

## Prerequisites

- Python 3.12
- Node.js 20 or newer and npm
- GNU Make (optional; the commands below can also be run directly)

## Quickstart

From the repository root, install backend and frontend dependencies:

```sh
python -m pip install -r backend/requirements-dev.txt
npm install
```

Start the backend in a terminal:

```sh
cd backend
python -m uvicorn app.main:app --reload
```

Start the frontend in a second terminal from the repository root:

```sh
npm run dev
```

Open the Vite URL shown in the terminal. The Home page reports `API: ok` when `http://localhost:8000/api/v1/health` is reachable and `API: unavailable` when the API is stopped. The Vite development server proxies `/api` requests to the backend. Unknown frontend routes show a 404 page.

The frontend uses a shared header, responsive content container, and footer across routes. The journeys panel is a placeholder until trip planning is implemented.

## Configuration

The API reads the optional repository-root `.env` file and `TIP_`-prefixed environment variables; environment variables take precedence. Copy [.env.example](.env.example) to `.env` to override defaults. Restart the API after changing settings. Never commit secrets.

| Variable | Default | Description |
| --- | --- | --- |
| `TIP_APP_NAME` | `Travel Itinerary Planner` | API title |
| `TIP_APP_VERSION` | `0.1.0` | API version |
| `TIP_JWT_SECRET` | unset | Required signing secret of at least 32 characters; set privately before using login or refresh |
| `TIP_REFRESH_COOKIE_SECURE` | `true` | Require HTTPS for the refresh cookie; set `false` only for local HTTP development |
| `TIP_DATABASE_URL` | SQLite database at `backend/itinerary.sqlite3` | SQLAlchemy URL; relative SQLite paths are relative to the process working directory |
| `TIP_LOG_LEVEL` | `INFO` | Application log level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `TIP_CORS_ORIGINS` | `["http://localhost:5173","http://127.0.0.1:5173"]` | JSON array of allowed browser origins; specify production origins explicitly |
| `VITE_API_URL` | `/api` | Public frontend API base URL, including `/api`; configured in `frontend/.env` and embedded at build time |

Vite reads frontend environment files from `frontend/`: copy [frontend/.env.example](frontend/.env.example) to `frontend/.env` to override the proxy default, then restart Vite or rebuild. Values prefixed `VITE_` are public and must never contain secrets. For a cross-origin API, also configure the backend's `TIP_CORS_ORIGINS` to allow the frontend origin.

API routes use the `/api/v1` prefix. Errors return `{"error":{"code":"...","message":"..."}}`; unexpected errors do not expose internal details. Application log records are emitted as JSON. See the [ERD](docs/architecture/erd.md) for the current schema.

Interactive API documentation is available at `http://localhost:8000/api/v1/docs`, with the OpenAPI specification at `/api/v1/openapi.json`.

## Registration

After applying migrations, `POST /api/v1/auth/register` accepts an `email`, `display_name`, and 12–128 character `password`. The password is stored as an Argon2 hash. New and duplicate submissions receive the same generic 201 message, without returning a hash or account details. Registration does not log the user in; account recovery is future work. Rate limiting is planned for TIP-116 before public production exposure.

## Login and sessions

Set `TIP_JWT_SECRET` privately to a high-entropy randomly generated secret and run `alembic upgrade head`. `POST /api/v1/auth/login` takes email and password and returns a 15-minute bearer access token; the refresh credential is an HttpOnly, SameSite=Strict cookie scoped to `/api/v1/auth` with a 30-day lifetime. `POST /api/v1/auth/refresh` rotates it; reuse of a retired token revokes that refresh family. `POST /api/v1/auth/logout` revokes the family and clears the cookie. Login and refresh return 503 when no sufficiently long signing secret is configured. Previously issued access tokens remain valid until expiry; protected-resource validation is planned in TIP-116. Use HTTPS and the default secure cookie setting in production; for local HTTP only, set `TIP_REFRESH_COOKIE_SECURE=false`. SameSite=Strict requires the frontend and API to be same-site; configure credentialed CORS origins explicitly when needed. Rate limiting is planned in TIP-116.

## Database and migrations

From the `backend` directory, after installing the development requirements:

```sh
alembic upgrade head
alembic revision --autogenerate -m "describe change"
alembic downgrade base
```

The default SQLite file is `backend/itinerary.sqlite3`; `TIP_DATABASE_URL` selects another database for both the application and Alembic. Downgrading to base removes application tables and their data. Review generated migrations before applying them, and update the [ERD](docs/architecture/erd.md) with schema changes. Legacy user rows are retained by the registration migration with a null password hash; they have no password credential until a future recovery flow is implemented. Refresh token rotation state is stored in the `refresh_tokens` table.

From the repository root, run `python scripts/check_erd_updated.py` to check the branch against `origin/main`. The guard requires the ERD file to change when a model or migration changes; fetch the base branch first. This checks that the diagram was updated, not that it accurately describes the schema.

For pull requests targeting `main`, the backend CI job checks the pull-request head against the fetched `origin/main` merge base. A missing or deleted ERD fails the job when schema files change. Require the `Backend checks` status in GitHub branch protection to prevent merging a failing check.

## Make targets

The Makefile provides these shortcuts from the repository root:

| Target | Purpose |
| --- | --- |
| `make setup` | Install Python development and npm dependencies |
| `make dev-api` | Run the FastAPI development server |
| `make dev-web` | Run the Vite development server |
| `make test` | Run backend pytest and frontend Vitest suites |
| `make lint` | Run backend Ruff and mypy plus frontend ESLint |

## Testing

Run all tests with `make test`, or run the suites separately:

```sh
cd backend
python -m pytest -q
```

```sh
npm test
```

Backend pytest writes an HTML coverage report to `backend/htmlcov/` and enforces a minimum of 80% coverage. Run lint and type checks with `make lint`; create a production frontend bundle with `npm run build`.

The frontend UI kit provides reusable Button, Input, Card, Toast, Spinner, and EmptyState components. Vitest includes render and keyboard-accessibility checks for these components.

Backend tests can use the `db_session`, `client`, and `make_user` fixtures. They use an in-memory SQLite database, override the API session dependency, and roll back each test, including session commits. Migration integration tests use separate temporary files rather than the development database.

## Project status

| Ticket | Status |
| --- | --- |
| TIP-101 — Repository audit | Complete |
| TIP-102 — Backend structure and health API | Complete |
| TIP-103 — Test and lint tooling | Complete |
| TIP-104 — React frontend scaffold | Complete |
| TIP-105 — CI pipeline | Workflow merged; requiring both checks in GitHub branch protection remains a repository-settings task |
| TIP-106 — Setup and contributing documentation | Complete |
| TIP-107 — Sprint 1 close-out | Merged; Sprint 3 refinement document subsequently removed |
| TIP-108 — Application architecture | Versioned API, settings, logging, errors, and CORS implemented |
| TIP-109 — Database and users | SQLite, Alembic, and users schema merged |
| TIP-110 — ERD guard | Implemented and locally tested; hosted pull-request verification pending |
| TIP-111 — Test foundation | In-memory database fixtures and repository tests merged |
| TIP-112 — Frontend shell and UI kit | Responsive shell, UI components, and configured API client merged in PR 25 |
| TIP-113 — Sprint 2 close | Report and changelog merged in PR 27 |
| TIP-114 — Registration | Argon2 registration API implemented; feature review pending |
| TIP-115 — Login and refresh rotation | Implemented; feature review pending |

## Sprint 1 delivery

Version 0.1.0 closes the starter-app sprint. See [CHANGELOG.md](CHANGELOG.md) for delivered features and known limitations. The live Home demo below shows the API responding through Vite's development proxy.

Read the [Sprint 1 report](docs/sprints/sprint-01-report.md) for verification and carry-over. The Sprint 2 users model and migrations are the foundation for future authentication work.

![Sprint 1 Home with API: ok](docs/sprints/assets/sprint-01-home.png)

## Sprint 2 delivery

The [Sprint 2 report](docs/sprints/sprint-02-report.md) includes screenshots of the responsive Home page and a successful API request, plus validation results and unresolved blockers. [CHANGELOG 0.2.0](CHANGELOG.md) summarizes the release; ERD v1 remains the current schema diagram.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, commit, testing, and pull request guidance.
