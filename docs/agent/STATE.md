# Agent state

Current sprint: 2
Current ticket: TIP-113
Last commit date used: 2025-12-14 09:36:50 -0500
Next free slot: 2025-12-14 11:58:23 -0500 (local schedule)

## Done
- TIP-101 — Audit the existing repository (completed 2025-11-22)
- TIP-102 — Restructure into backend and frontend folders (completed 2025-11-23)
- TIP-103 — Test and lint tooling (completed 2025-11-23)
- TIP-104 — React frontend scaffold (completed 2025-11-27)
- TIP-105 — CI pipeline workflow delivered (merged 2025-11-30)
- TIP-106 — Makefile, contributing guide, and README v0 (completed 2025-11-30)
- TIP-107 — Sprint 1 close and refine Sprint 3 (delivered on feature branch; scheduled 2025-12-03, verified 2026-12-26)
- TIP-108 — Application architecture (merged in PR 19)
- TIP-109 — SQLAlchemy, Alembic, and User table with ERD v1 (merged in PR 22)
- TIP-111 — Test foundation (merged in PR 24)
- TIP-112 — Frontend shell and UI kit (feature branch ready for review)

## Parking lot
- Require the `Backend checks` and `Frontend checks` statuses in GitHub branch protection for `main`; repository settings cannot be configured from this local workflow.
- TIP-110: guard and local Git-history tests are implemented; verify a hosted PR with a model-only change fails, then passes after the ERD changes. Keep TIP-110 open until verified.
- Existing Django-generated files remain for a later scoped cleanup ticket.
- Sprint 3 authentication depends on the TIP-109 users model, migrations, and ERD; authentication fields and endpoints remain future work.
- Sprint 3 refinement previously proposed 27h versus 20h; its document was subsequently removed, and capacity approval or splitting remains unresolved.
- Sprint 1 heading budgets 30h but seven 5h tickets sum to 35h. Actual hours for TIP-107 were not independently tracked.
- GNU Make targets remain unverified directly; root npm tooling does not satisfy a standalone frontend-package setup.
