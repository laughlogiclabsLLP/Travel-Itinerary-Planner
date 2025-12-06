# Changelog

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