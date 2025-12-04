# Sprint 3: Authentication and the feature-flag registry

Status: refined planning, not implementation. Source: the Sprint 3 section of `docs/planning/PLAN.md`, reviewed during TIP-107.

## Current reality and entry conditions

- FastAPI currently exposes only the public `/api/v1/health` endpoint. The React frontend has a shared health client and placeholder Login/Register pages, not authentication.
- The inherited Django project is preserved; its built-in auth is not the proposed FastAPI authentication implementation.
- SQLAlchemy, Alembic, a FastAPI users model, and the first ERD are absent. Complete and verify Sprint 2's persistence work before registration or token migrations.
- npm commands and the lockfile live at the repository root. Frontend validation must run there unless a later ticket deliberately relocates tooling.
- Backend and frontend each currently have three tests. Extend these suites instead of treating auth as already tested.
- GitHub required-check enforcement and direct GNU Make execution remain unverified carry-over items.

## Estimate review

The baseline allocates 20 hours. Authentication error cases, token reuse handling, frontend refresh behavior, and documentation warrant a revised estimate of 27 hours. This is a proposed capacity change, not authorization to exceed the agreed budget: approve the change or split/defer work before Sprint 3 starts. Do not silently drop acceptance criteria.

The source does not assign Sprint 3 ticket IDs. Titles below are planning work items; assign IDs during sprint approval rather than inventing them here.

| Work item | Baseline hours | Revised hours | Reason |
| --- | ---: | ---: | --- |
| Registration with password hashing | 3 | 4 | Validation, non-enumerating duplicate handling, hashing tests, and schema docs |
| JWT login and rotating refresh tokens | 5 | 7 | Cookie security, rotation, chain reuse detection, and expiry/logout tests |
| Current-user dependency and rate limiting | 3 | 4 | Role/401/403 tests, reliable limit tests, and security headers |
| Feature registry and discovery endpoint | 3 | 3 | Small standalone service with explicit enabled/disabled tests |
| Auth screens, state, and protected routes | 5 | 7 | New forms and session state plus silent refresh, reload, and error-state tests |
| Sprint 3 close and refine Sprint 5 | 1 | 2 | Delivery evidence, authentication docs, report, and follow-up refinement |
| **Total** | **20** | **27** | **Requires capacity approval or a split** |

## Work items and acceptance criteria

### Registration with password hashing — 4h (`backend`, `security`)

- Add `password_hash` and `role` (`user` by default; `admin` supported) to the Sprint 2 users model via migration.
- Implement `POST /api/v1/auth/register` using Pydantic and argon2-cffi. Keep hashing and registration logic in services.
- Return 201 for valid registration without returning the hash; use a non-enumerating duplicate-email policy.
- Test valid, duplicate, and weak-password cases. Update the ERD/version table and README authentication section with the schema/API work.

### JWT login and rotating refresh tokens — 7h (`backend`, `security`, `db`)

- Implement `/api/v1/auth/login`, `/api/v1/auth/refresh`, and `/api/v1/auth/logout` with 15-minute access tokens.
- Store hashed refresh tokens with expiry/revocation information and sufficient chain linkage to revoke a reused-token chain.
- Set refresh cookies httpOnly and SameSite; document secure production settings and development behavior.
- Verify rotation, expiry, logout, and replay: reusing an old refresh token revokes its entire chain.
- Update model, migration, ERD, and authentication documentation together.

### Current user, roles, and rate limiting — 4h (`backend`, `security`)

- Add `get_current_user`, `require_role`, and `GET /api/v1/me`, with security headers and slowapi limits on auth routes.
- Test 401 for a missing/invalid token and 403 for insufficient privileges.
- The sixth failed login within one minute returns 429; use isolated test state so limits do not make the suite flaky.

### Feature registry and discovery — 3h (`backend`, `docs`)

- Add `app/integrations/registry.py` with provider names, required environment-variable names, enabled state, and a safe missing-configuration reason.
- Add `GET /api/v1/config/features` and a shared 503 `FEATURE_NOT_CONFIGURED` response.
- Test both enabled and disabled states using mocked providers and controlled environment values. Never return secrets.
- Document the registration template in `docs/integrations/README.md`, variable names in `.env.example`, and disabled behavior in the README.

### Auth screens and protected routes — 7h (`frontend`)

- Replace placeholder Login/Register pages with React Hook Form and Zod forms, accessible inline errors, auth state, and return-URL protected routes.
- Extend the shared API client for credentials and silent refresh on 401; prevent infinite retry loops.
- Show user identity and Logout in the header, restore sessions on reload, and fetch feature discovery once at startup.
- Keep key-gated controls visible and disabled with the documented tooltip when unconfigured.
- Test validation, bad credentials, session restoration, protected routing, refresh failure, and enabled/disabled controls.

### Sprint close and Sprint 5 refinement — 2h (`docs`)

- Add CHANGELOG 0.3.0, a concise README authentication flow/example, delivery evidence, and a sprint report.
- Refine Sprint 5 only against its approved scope and record dependencies/carry-over honestly.

## Scope and sequencing

Finish persistence prerequisites first; registration precedes token handling and current-user support. Frontend auth depends on stable API contracts. Feature discovery can be implemented independently.

No external keys are needed for this sprint. Google/GitHub OAuth preparation remains later work, not part of Sprint 3. Stretch items (password meter, display-name settings, last-login field) are deferred until committed acceptance criteria pass.

Use the `/api/v1` prefix established by Sprint 1 consistently. Authentication and ERD versions above are future changes: this refinement does not create schema, endpoints, secrets, or implementation tickets.