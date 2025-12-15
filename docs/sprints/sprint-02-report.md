# Sprint 2 report

## Demo evidence

Captured from the running local application on 2026-12-27. The frontend used Vite's `/api` proxy to reach FastAPI; the desktop and mobile Home pages displayed `API: ok`.

![Desktop Home with healthy API](assets/sprint-02-desktop.png)

![Mobile Home with healthy API](assets/sprint-02-mobile.png)

Swagger UI executed the health request and displayed a real HTTP 200 response:

![API documentation showing a successful health request](assets/sprint-02-api.png)

These screenshots demonstrate the application and health endpoint, not an end-to-end user-registration or trip-planning flow.

## Ticket delivery and estimates

| Ticket | Estimate | Delivery status |
| --- | ---: | --- |
| TIP-108 | 4h | Configuration, API architecture, error handling, logging, and CORS merged in PR 19. |
| TIP-109 | 5h | SQLite users model, reversible migrations, ADR, and ERD v1 merged in PR 22. |
| TIP-110 | 2h | ERD guard merged in PR 23; hosted fail-then-pass verification remains open. |
| TIP-111 | 3h | Isolated test fixtures and repository tests merged in PR 24. |
| TIP-112 | 4h | Frontend shell, UI components, and configured API client merged in PR 25. |
| TIP-113 | 2h | This close-out report, screenshots, and changelog are on the feature branch pending review. |

The estimates total 20 hours, matching the Sprint 2 plan. Actual hours were not independently tracked, so no actual total is claimed.

## Decisions and documentation

- SQLite was selected for local development first; PostgreSQL remains planned for a later sprint. See [ADR 0002](../adr/0002-sqlite-first.md).
- The first `users` table and migration were committed together with [ERD v1](../architecture/erd.md); no schema change occurs in TIP-113.
- README Configuration documents backend and frontend variable names; Database and migrations documents Alembic commands; Testing documents in-memory fixtures; project status records the delivered tickets.
- [CHANGELOG 0.2.0](../../CHANGELOG.md) summarizes Sprint 2 capabilities and limitations.

## Verification

On 2026-12-27, local Ruff and mypy checks passed, pytest reported **26 passed, 0 failed** with **98.13%** application coverage, frontend ESLint passed, and Vitest reported **12 passed, 0 failed**. Browser verification confirmed the healthy API on both desktop and a 390px mobile viewport with no horizontal overflow; Swagger UI returned HTTP 200 with `status: ok`.

TIP-111 previously recorded a 3.22s full backend run; during this close-out, observed runs varied from 3.90s to 6.80s despite all tests passing. The strict under-five-second timing is therefore not consistently demonstrated on this machine and needs further investigation; tests have not been disabled to meet it.

## Sprint blockers and carry-over

- **TIP-110:** local Git-history checks exercised model-only rejection and ERD-update success, but a hosted test PR showing both states has not been verified. GitHub required-check branch protection is also unverified, so merge blocking is not confirmed.
- **Test runtime:** the full backend suite can exceed TIP-111's five-second target as noted above; retain this as a performance follow-up.
- **Authentication and trips:** current users are schema-only and the journeys panel is a placeholder. No login, trip CRUD, or external provider is claimed as delivered.
- **Tooling:** frontend ESLint currently targets JS/JSX; TypeScript is checked by the production build. Direct GNU Make execution remains unverified on this machine.
- **Planning:** the prior Sprint 3 refinement document was removed; review Sprint 3 scope and estimates before implementation rather than assuming it is ready.