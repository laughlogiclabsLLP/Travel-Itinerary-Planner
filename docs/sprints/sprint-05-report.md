# Sprint 5 report

## Delivery

The goal was to give trips days containing ordered activities. The API supports activity creation, editing, moves and reordering; the frontend currently displays itineraries read-only. Activity editing in the browser is planned for Sprint 6.

| Ticket | Estimate | Result |
| --- | ---: | --- |
| TIP-125 | 4h | Itinerary days and activities, safe date changes, migration and ERD v5. |
| TIP-126 | 6h | Owner-scoped activity CRUD, moves and transactional reorder. |
| TIP-127 | 3h | Aggregate itinerary endpoint and query-count regression tests. |
| TIP-128 | 2h | Local demo seed command and documentation; direct GNU Make execution remains unverified. |
| TIP-129 | 4h | Read-only day tabs and activity cards, merged in PR 47. |
| TIP-130 | 1h | This closeout and a proposed Sprint 7 refinement. |

Estimates total 20h; actual hours were not independently tracked. These are local delivery results; hosted CI and branch protection were not independently verified.

## Demo evidence

On 2026-12-29, a local browser signed into a disposable account against the running API and a separately migrated temporary SQLite database. A trip and activities created through the API appeared in the read-only itinerary view. The screenshot shows the first day and two sample activities; it is not evidence of browser editing, reordering or a complete E2E journey.

![Read-only itinerary with day tabs and two sample activities](assets/sprint-05-itinerary.png)

## Verification and carry-over

Local checks for this closeout passed: backend Ruff, mypy and 175 pytest tests (one warning, 98.29% coverage); frontend lint, 69 Vitest tests and a production build (with third-party Rollup comment warnings). They do not replace hosted CI or PostgreSQL verification. The plan calls TIP-125's diagram v4, but v4 was already used for trips; the delivered [ERD](../architecture/erd.md) is v5. The locally modified plan lists Sprint 5 tickets although the earlier [Sprint 5 review](sprint-05-review.md) stated that details were missing.

- PostgreSQL concurrency behavior for itinerary date updates remains unverified.
- The dashboard has no delete control, and activity editing and drag-and-drop are not yet available in the UI.
- Direct GNU Make execution, hosted ERD guard verification and required branch protection remain unverified.
- A lost create-trip response may produce a duplicate on retry; refresh coordination is per tab and rate limiting per process.

## Planning

The [Sprint 7 draft](sprint-07.md) proposes Docker and PostgreSQL work for review. Its candidate scope and estimates are not approved, and no new ticket IDs have been assigned.