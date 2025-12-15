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