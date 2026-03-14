[![CI](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml/badge.svg)](https://github.com/laughlogiclabsLLP/Travel-Itinerary-Planner/actions/workflows/ci.yml)

# Travel Itinerary Planner

A travel-planning application with a FastAPI backend and a React frontend. Signed-in users can create, view and edit trips on a dashboard; trip deletion is currently API-only.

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

The frontend uses a shared header, responsive content container, and footer across routes. Sign in to view the journeys dashboard on Home.

## Configuration

The API reads the optional repository-root `.env` file and `TIP_`-prefixed environment variables; environment variables take precedence. Copy [.env.example](.env.example) to `.env` to override defaults. Restart the API after changing settings. Never commit secrets.

| Variable | Default | Description |
| --- | --- | --- |
| `TIP_APP_NAME` | `Travel Itinerary Planner` | API title |
| `TIP_APP_VERSION` | `0.1.0` | API version |
| `TIP_ENV` | `development` | Set to `test` only on an isolated test server; the reset endpoint requires an in-memory SQLite database |
| `TIP_JWT_SECRET` | unset | Required signing secret of at least 32 characters; set privately before using login or refresh |
| `TIP_REFRESH_COOKIE_SECURE` | `true` | Require HTTPS for the refresh cookie; set `false` only for local HTTP development |
| `TIP_DATABASE_URL` | SQLite database at `backend/itinerary.sqlite3` | SQLAlchemy URL; relative SQLite paths are relative to the process working directory |
| `TIP_LOG_LEVEL` | `INFO` | Application log level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `TIP_CORS_ORIGINS` | `["http://localhost:5173","http://127.0.0.1:5173"]` | JSON array of allowed browser origins; specify production origins explicitly |
| `VITE_API_URL` | `/api` | Public frontend API base URL, including `/api`; configured in `frontend/.env` and embedded at build time |

Vite reads frontend environment files from `frontend/`: copy [frontend/.env.example](frontend/.env.example) to `frontend/.env` to override the proxy default, then restart Vite or rebuild. Values prefixed `VITE_` are public and must never contain secrets. For a cross-origin API, also configure the backend's `TIP_CORS_ORIGINS` to allow the frontend origin.

Optional integration variables (all unset by default) are `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `OPENTRIPMAP_API_KEY`, `RESEND_API_KEY`, `EMAIL_FROM`, `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, `LLM_API_KEY`, `LLM_MODEL`, and `SENTRY_DSN`. Supply values privately through the process environment or root `.env`; process variables take precedence, including blank values.

Google and GitHub OAuth are preparation only: sign-in routes, callbacks and buttons are not yet implemented. See the [Google](docs/integrations/google-login.md) and [GitHub](docs/integrations/github-login.md) setup guides. Registry readiness indicates presence, not credential validity or working sign-in.

API routes use the `/api/v1` prefix. Errors return `{"error":{"code":"...","message":"..."}}`; unexpected errors do not expose internal details. Application log records are emitted as JSON. See the [ERD](docs/architecture/erd.md) for the current schema.

Interactive API documentation is available at `http://localhost:8000/api/v1/docs`, with the OpenAPI specification at `/api/v1/openapi.json`.

## Feature flags

`GET /api/v1/config/features` publicly reports each integration's readiness and missing variable names, never their values. Readiness checks only whether configuration is present, not whether credentials are valid. Unconfigured provider calls return 503 with `FEATURE_NOT_CONFIGURED`; future UI controls should remain visible but disabled with a “Not configured yet” tooltip. See the [integration guide](docs/integrations/README.md).

## Authenticated account

`GET /api/v1/me` requires a bearer access token and returns public user fields. Missing or invalid tokens receive 401; role-protected endpoints return 403 when the user lacks the required role.

Registration accepts an email, display name and password at `POST /api/v1/auth/register`; passwords are stored as Argon2 hashes and duplicate registrations receive the same generic response. Set a private `TIP_JWT_SECRET` of at least 32 characters before using login and refresh. Login issues a 15-minute bearer token and an HttpOnly, SameSite=Strict refresh cookie; refresh rotates the cookie and reuse revokes its family. Logout revokes the family. Use HTTPS and secure cookies in production.

Authentication routes are limited to five requests per minute per client IP and route, including successful requests. The in-memory limit is per process; deployments with multiple workers need shared rate limiting at the edge. Responses include security headers, with HSTS on HTTPS responses.

The frontend provides registration, sign-in and a protected account page. Sign-in keeps the access token in memory and restores the session on reload using the HttpOnly refresh cookie; expired access tokens are refreshed automatically. Signing out revokes the refresh family. If server logout fails, retry the visible error action before closing the session. The refresh operation is coordinated within one tab, not between tabs. The app loads feature availability at startup.

## Authentication

1. Apply migrations and configure a private `TIP_JWT_SECRET` of at least 32 characters.
2. Register with email, display name and password; registration does not sign in automatically.
3. Sign in to receive a 15-minute bearer token and an HttpOnly refresh cookie.
4. Send the bearer token to `/api/v1/me`; the frontend keeps it in memory.
5. Refresh rotates the cookie; a reused refresh token revokes its family.
6. Logout revokes the family; use HTTPS and secure cookies in production.

For example, after signing in and setting `ACCESS_TOKEN` privately in your shell:

```sh
curl -H "Authorization: Bearer $ACCESS_TOKEN" http://localhost:8000/api/v1/me
```

## Database and migrations

From the `backend` directory, after installing the development requirements:

```sh
alembic upgrade head
alembic revision --autogenerate -m "describe change"
alembic downgrade base
```

The default SQLite file is `backend/itinerary.sqlite3`; `TIP_DATABASE_URL` selects another database for both the application and Alembic. Downgrading to base removes application tables and their data. Review generated migrations before applying them, and update the [ERD](docs/architecture/erd.md) with schema changes. Legacy user rows have no password credential until a future recovery flow is implemented. Refresh token rotation state is stored in the `refresh_tokens` table.

The `trips` table stores an owner reference, destination, travel dates, three-character currency code, status (default `draft`), optional cover URL, and creation/update timestamps. Owner and date columns are indexed. SQLAlchemy updates `updated_at` on its generated updates; direct SQL updates must set it explicitly. The application enables SQLite foreign-key enforcement on each engine connection. Downgrading the trips migration deletes trip data.

For local demonstrations only, apply the migrations above and run `make seed` from the repository root (or `python -m app.seed` from `backend`). Sign in with email `demo@example.com` and password `DemoTravel123!`, after configuring the local authentication settings described above. These are public demo credentials: never use this account on a shared or production system. The command only accepts the default local SQLite database (not a symlink), creates a five-day Kyoto trip with a sample activity each day, and does not overwrite existing data. Initial seeding requires a database with no existing users. Re-running an intact seed does nothing; an existing account with the same email but different credentials causes an error. Back up any existing local data before seeding.

The itinerary migration backfills one `itinerary_days` row per date, inclusive, for existing trips in bounded batches. It rejects legacy trips whose end date precedes their start date before creating tables; correct those records and retry the migration. New trips generate days automatically. Activities belong to a day and store a title, category (`sightseeing`, `food`, `transport`, `accommodation`, or `other`), optional times, notes and integer minor-unit cost in the trip currency, and a position. Downgrading the itinerary migration deletes all days and activities.

## Trip API

All trip endpoints require a bearer access token. `POST /api/v1/trips` creates a trip (201); `GET /api/v1/trips` lists the caller's trips; `GET`, `PATCH`, and `DELETE /api/v1/trips/{id}` read, partially update, and delete one (204 on deletion). Other users' trips are indistinguishable from missing trips (404), and ownership cannot be supplied or changed.

Create requires `title`, `destination`, `start_date`, `end_date` (ISO dates), and an uppercase three-letter `currency`. `status` defaults to `draft` and is a nonempty string of up to 32 characters; `cover_url` is optional and may be cleared with null. End dates must not precede start dates, including after a partial update. Invalid inputs return 422.

Changing trip dates adds new days and removes empty days outside the new range. If any excluded day contains activities, the entire update is rejected with 409; no dates or activities are changed. Deleting a trip explicitly deletes its itinerary days and activities as well.

The list accepts `limit` (1–100, default 20), `offset` (default 0), `sort` (`start_date`, `end_date`, `title`, or `created_at`; default `start_date`), `order` (`asc` or `desc`, default `asc`), and an exact `status` filter. Ties are ordered by ID ascending. The response has `items`, `total` (matching trips before pagination), `limit`, and `offset`.

## Activity API

All routes below are under `/api/v1/trips/{trip_id}`, require a bearer token, and return 404 for another user's or mismatched trip, day, or activity. `GET /days` lists day IDs and dates. `GET /days/{day_id}/activities` lists activities in position order; `POST` to the same path appends an activity (201). `GET`, `PATCH`, and `DELETE /activities/{activity_id}` read, update, and delete an activity (204 on deletion).

Creation requires `title` (1–255 characters) and `category`; optional `start_time`, `end_time`, `notes`, and nonnegative integer `cost_minor` can be null. Times are local, without timezone offsets, and end cannot precede start, including after partial updates. Unknown fields and invalid values return 422. PATCH may also specify a destination `day_id` within the same trip and a zero-based `position` between 0 and the destination's length after removal. Without a position, a move appends; without a move, the current position is retained. Deletion and moves compact positions in affected days.

`PUT /days/{day_id}/activities/order` accepts `{"activity_ids": [3, 1, 2]}`: the list must contain every activity in that day exactly once (or be empty for an empty day). Invalid lists return 422 without changes. Ordering and cross-day moves update all affected positions in a single transaction; writes to the same trip are serialized with a trip lock.

`GET /api/v1/trips/{trip_id}/itinerary` returns the trip fields with a `days` array ordered by date; each day includes an `activities` array ordered by position, including empty days. It requires a bearer token, returns 404 for missing or other users' trips, and returns 422 for a nonpositive or non-integer trip ID. Trip, days, and activities are fetched in one database query, in addition to authentication's user lookup.

### Delete a trip through the API

There is no delete button in the dashboard. **Deletion is irreversible:** verify the trip's ID and details before proceeding; there is no confirmation or undo in the API.

1. Apply migrations, configure `TIP_JWT_SECRET` privately, and register an account if needed, as described in [Authentication](#authentication). Open the API documentation at `http://localhost:8000/api/v1/docs` on a trusted device.
2. Expand `POST /api/v1/auth/login`, select **Try it out**, and submit your account email and password as JSON. Copy `access_token` from the response; it expires after 15 minutes. Keep passwords and tokens private, and do not share screenshots or logs containing them. Use HTTPS outside local development.
3. Select **Authorize** in the API documentation and enter the token for bearer authentication. Use `GET /api/v1/trips` to find the trip's `id` and verify its details. The list is paginated; adjust `offset` if necessary.
4. Expand `DELETE /api/v1/trips/{trip_id}`, select **Try it out**, enter the verified ID and execute. A `204` response means deletion succeeded and has no response body. A `401` means authentication is missing or invalid (including an expired token); sign in again. A `404` means the trip is missing or does not belong to your account. An invalid ID returns `422`.

## Using the app

Sign in to see your trips on Home. Select **Create trip** or **Edit trip** on a card, enter the title, destination, date range and currency, then save. New trips default to `draft`; change the status to move them into Upcoming or Past. The currency menu includes an Other option for any uppercase three-letter code. The optional cover URL can be cleared. The dashboard updates while saving and restores the previous card if the request fails; your form entries remain available to retry.

Select **View itinerary** on a trip card to see its days and activity cards. Day tabs support arrow keys, Home and End; cards show category, time, notes and cost when available. Choose **Add activity** on a day or **Edit activity** on a card to open the form. Costs are entered as nonnegative integer minor units of the trip currency. Save failures retain the form for retry; if a create response is lost, check the itinerary before retrying to avoid duplicates. Empty days and loading errors have dedicated states.

Drag a card onto another card to reorder it, or onto a day tab to append it to that day. Keyboard users can use the card's move up/down buttons and day selector. Changes appear immediately while saving; if saving fails, the previous display is restored. A lost response can still mean the server saved the change, so reload to check the latest itinerary before retrying.

![Create trip form filled with example Kyoto travel details](docs/sprints/assets/trip-form.png)

The dashboard loads pages of your authenticated trip list and groups `draft` trips under Draft regardless of dates. Other statuses appear under Past when their end date is before today, or Upcoming otherwise (including trips in progress). Dates and countdowns use your local calendar date and update at midnight or when you return to the page. Use the tabs, including arrow keys, Home and End, to explore each group; loading, empty and retry states indicate when trips are unavailable. Pagination is not a snapshot: trips added, removed, or reordered while pages load can be missed; repeated trips are shown once.

There is currently no delete control in the dashboard; deletion is available through the authenticated Trip API. A lost create response may leave a trip saved even when the UI rolls back, so retrying can create a duplicate.

From the repository root, run `python scripts/check_erd_updated.py` to check the branch against `origin/main`. The guard requires the ERD file to change when a model or migration changes; fetch the base branch first. This checks that the diagram was updated, not that it accurately describes the schema.

For pull requests targeting `main`, the backend CI job checks the pull-request head against the fetched `origin/main` merge base. A missing or deleted ERD fails the job when schema files change. Require the `Backend checks` status in GitHub branch protection to prevent merging a failing check.

## Make targets

The Makefile provides these shortcuts from the repository root:

| Target | Purpose |
| --- | --- |
| `make setup` | Install Python development and npm dependencies |
| `make dev-api` | Run the FastAPI development server |
| `make dev-web` | Run the Vite development server |
| `make seed` | Create the local demo account and five-day trip after migrations |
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

For browser tests, install the backend development dependencies and npm dependencies first, then run:

```sh
npx playwright install chromium
npm run test:e2e
```

Playwright starts its own loopback-only API and Vite servers on ports 8000 and 5173; stop other services using those ports first. It uses a fresh in-memory SQLite database and a public test-only signing key, never the development database. The test-only reset endpoint is absent outside `TIP_ENV=test` and refuses persistent or URI-configured databases. Do not expose a test-mode server to untrusted networks. Tests run serially because they reset the shared in-memory database. CI runs Chromium and uploads failure traces.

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
| TIP-116 — Current user and rate limiting | Implemented; feature review pending |
| TIP-118 — Authentication screens | Registration, login, session restore and protected account page implemented |
| TIP-120 — Trips schema | Trips migration and ERD v4 delivered; plan's v3 conflicts with existing refresh-token v3 |
| TIP-121 — Trip CRUD API | Owner-scoped CRUD and list filtering, sorting and pagination delivered |
| TIP-122 — Trip dashboard | Cards, category tabs, countdowns and loading/empty/error states delivered |
| TIP-123 — Create/edit trip | Form, validation and optimistic save with rollback delivered; delete UI absent |
| TIP-124 — Sprint 4 close | Documentation and local demo prepared on feature branch; review and commit pending |

## Sprint 1 delivery

Version 0.1.0 closes the starter-app sprint. See [CHANGELOG.md](CHANGELOG.md) for delivered features and known limitations. The live Home demo below shows the API responding through Vite's development proxy.

Read the [Sprint 1 report](docs/sprints/sprint-01-report.md) for verification and carry-over. The Sprint 2 users model and migrations are the foundation for future authentication work.

![Sprint 1 Home with API: ok](docs/sprints/assets/sprint-01-home.png)

## Sprint 2 delivery

The [Sprint 2 report](docs/sprints/sprint-02-report.md) includes screenshots of the responsive Home page and a successful API request, plus validation results and unresolved blockers. [CHANGELOG 0.2.0](CHANGELOG.md) summarizes that release; the schema has since advanced to ERD v4.

## Sprint 3 delivery

See the [Sprint 3 report](docs/sprints/sprint-03-report.md) for the sign-in screenshot, verification, limitations, and Sprint 5 planning review.

## Sprint 4 delivery

See the [Sprint 4 report](docs/sprints/sprint-04-report.md) for a local dashboard screenshot, verification, the missing delete UI, and planning/ERD conflicts.

## Sprint 5 delivery

The [Sprint 5 report](docs/sprints/sprint-05-report.md) records the itinerary demo, verification and remaining limitations. The [Sprint 7 refinement](docs/sprints/sprint-07.md) is a draft, not an approved backlog.

## Login and sessions

`GET /api/v1/me` requires a bearer access token and returns the current user's public fields. Missing or invalid tokens receive 401; role-protected endpoints return 403 for authenticated users without the required role.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, commit, testing, and pull request guidance.
