# Agent state

Current sprint: 6
Current ticket: TIP-133 (Playwright E2E; local merge pending)
Last commit date used: 2026-03-10 23:35:35 -0400 (verification state)
Next ticket: TIP-134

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
- TIP-112 — Frontend shell and UI kit (merged in PR 25)
- TIP-113 — Sprint 2 close (merged in PR 27)
- TIP-114 — Registration with password hashing (merged in PR 29)
- TIP-115 — Login with JWT access and rotating refresh tokens (feature branch ready for review)
- TIP-116 — Current-user dependency, auth rate limits and security headers (feature branch ready for review)
- TIP-117 — Feature registry and configuration discovery (feature branch ready for review)
- TIP-118 — Authentication screens and protected account (feature branch ready for review)
- TIP-119 — Sprint 3 close and Sprint 5 planning review (feature branch ready for review)
- TIP-120 — Trips table and ERD v4 (feature branch ready for review)
- TIP-121 — Owner-scoped trip CRUD API (feature branch ready for review)
- TIP-122 — Trip dashboard (feature branch ready for review; browser verification skipped by request)
- TIP-123 — Create and edit trip form (feature branch ready for review; browser verification skipped by request)
- TIP-124 — Sprint 4 closeout report, release notes and demo (feature branch ready for review)
- TIP-125 — Itinerary schema and day generation, ERD v5 (feature branch ready for review)
- TIP-126 — Activity CRUD (merged in PR 44)
- TIP-127 — Aggregate itinerary endpoint with query-count and edge-case regression tests (feature branch ready for review)
- TIP-128 — Demo seed command (merged in PR 46; direct GNU Make verification pending)
- TIP-129 — Read-only itinerary view with day tabs and activity cards (merged in PR 47)
- TIP-130 — Sprint 5 report, release notes and draft Sprint 7 refinement (merged in PR 48)
- TIP-131 — Add and edit activity drawer (merged in PR 49)
- TIP-132 — Drag-and-drop ordering and cross-day moves (merged in PR 50)
- TIP-133 — Playwright journey and isolated test reset; independent reset safety tests and local Chromium journey passed (local merge pending)

## Parking lot
- Require the `Backend checks` and `Frontend checks` statuses in GitHub branch protection for `main`; repository settings cannot be configured from this local workflow.
- TIP-110: guard and local Git-history tests are implemented; verify a hosted PR with a model-only change fails, then passes after the ERD changes. Keep TIP-110 open until verified.
- TIP-111: full backend suite passed but took 6.80 seconds in one Sprint 2 close-out run; its under-five-second target was not consistent.
- Existing Django-generated files remain for a later scoped cleanup ticket.
- Legacy users have no password credential; login rejects null hashes. A safe recovery path remains future work.
- Authentication rate limits use per-process memory; multi-worker deployments require shared edge limits.
- Frontend refresh requests are coordinated per tab, not across tabs; rotating a shared cookie in multiple tabs can revoke the session family.
- A lost create-trip response may leave the server-side trip saved; retrying could create a duplicate. Consider idempotency or reconciliation.
- Sprint 4's user-facing delete control remains unimplemented; deletion is API-only.
- TIP-125 must use the next available ERD version: trips already use v4, despite the plan assigning v4 to Sprint 5.
- PostgreSQL concurrency behavior for itinerary date updates remains unverified; SQLite concurrency has regression coverage.
- Sprint 3 refinement previously proposed 27h versus 20h; its document was subsequently removed, and capacity approval or splitting remains unresolved.
- Sprint 1 heading budgets 30h but seven 5h tickets sum to 35h. Actual hours for TIP-107 were not independently tracked.
- GNU Make targets remain unverified directly; root npm tooling does not satisfy a standalone frontend-package setup.
- TIP-128's seed command is covered through its Python entry point and API tests, but direct `make seed` execution still requires GNU Make and an isolated local database.
- Sprint 7 draft scope and estimates require review and approved ticket IDs before implementation.
- A lost add-activity response may leave the activity saved; check the itinerary before retrying to avoid duplicates.
- A lost ordering response can hide a successful server-side move; reload the itinerary before retrying.
