# Changelog

## 0.5.0 — Sprint 5

### Added

- Itinerary days, ordered activities and ERD v5, including safe trip date changes.
- Owner-scoped activity CRUD, transactional ordering and moves, and an aggregate itinerary endpoint.
- Local demo seed and a read-only itinerary view with day tabs and activity cards.

### Known limitations

- Activity editing and reordering are API-only; PostgreSQL concurrency and direct GNU Make execution remain unverified.
- Sprint 7 planning is a draft pending review.

## 0.4.0 — Sprint 4

### Added

- Owner-linked trips schema and ERD v4, with owner and date indexes.
- Authenticated owner-scoped trip CRUD, filtering, sorting, pagination and date validation.
- Trip dashboard with category tabs, countdowns and loading, empty and retry states.
- Create/edit trip form with validation and optimistic updates with rollback.

### Known limitations

- Deletion is available through the API, but the dashboard has no delete control.
- A lost create response can lead to a duplicate on retry; dashboard pagination is not a snapshot.
- The plan's ERD v3 for trips conflicts with the delivered v4 and its proposed Sprint 5 v4; resolve the next version before the next migration.

## 0.3.0 — Sprint 3

### Added

- Argon2 registration, short-lived bearer tokens and rotating refresh-cookie sessions.
- Current-user and role dependencies, auth rate limits and security headers.
- Integration readiness registry and public feature discovery without secret values.
- Registration and sign-in forms, protected account page, session restore and logout.

### Known limitations

- Refresh rotation is coordinated per tab, not between tabs; concurrent tabs can revoke a token family.
- Authentication rate limiting is per process; multi-worker deployments need shared edge limits.
- Legacy users without password credentials need a recovery path. Hosted ERD guard verification and branch protection remain outstanding.

## 0.2.0 — Sprint 2

### Added

- FastAPI configuration, versioned routes, structured error responses, JSON application logging, and configurable CORS.
- SQLAlchemy and Alembic with a reversible SQLite users migration and [ERD v1](docs/architecture/erd.md).
- An ERD-change guard in the pull-request backend workflow.
- Isolated in-memory test fixtures and a user factory.
- Responsive frontend shell, reusable UI components, and a configurable frontend API base URL.

### Known limitations

- Hosted fail-then-pass verification of the ERD guard and required-check branch protection remain outstanding.
- Authentication, trip planning, and PostgreSQL are not included.

## 0.1.0 — Sprint 1 (2025-12-03)

### Added

- Baseline repository audit, Python 3.12 pin, editor configuration, and Python ignore rules.
- FastAPI application and public `/api/v1/health` endpoint alongside the preserved Django source.
- Backend Ruff, strict mypy, pytest, coverage reporting, and pre-commit tooling.
- React/TypeScript starter pages, Tailwind, API health states, 404 handling, and Vitest tests.
- GitHub Actions backend and frontend jobs and a README CI badge.
- Make targets, contributor guidance, pull request checklist, and setup documentation.
- Sprint 1 demo screenshot, delivery report, and revised Sprint 3 planning.

### Known limitations

- TIP-105 required-check branch protection remains unverified; a workflow alone cannot enforce it.
- GNU Make targets have not been executed locally because Make is unavailable.
- npm tooling is still at the repository root, not a standalone frontend package.
- Sprint 2's database, migrations, users model, and first ERD are prerequisites for Sprint 3 authentication and are not implemented yet.