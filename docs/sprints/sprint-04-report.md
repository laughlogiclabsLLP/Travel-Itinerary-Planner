# Sprint 4 report

## Delivery and scope

The goal was to create, list, edit and delete trips. The API supports all four operations, but the dashboard has no delete control: the full user-facing goal is **not yet met**.

| Ticket | Estimate | Delivered or remaining |
| --- | ---: | --- |
| TIP-120 | 4h | Trips model, migration, owner/date indexes and ERD v4. |
| TIP-121 | 5h | Authenticated owner-scoped CRUD, pagination, sorting, status filtering and date validation. |
| TIP-122 | 5h | Dashboard cards, countdowns, Upcoming/Past/Draft tabs, loading, empty and retry states. |
| TIP-123 | 4h | Create/edit form with date inputs, currency selection, validation and optimistic save with rollback. |
| TIP-124 | 2h | This documentation closeout and demo, pending review and commit. |

The estimates total 20h; actual hours were not independently tracked. TIP-120–123 are in the current branch's main ancestry; hosted checks and merge protection were not independently verified here.

## Demo evidence — local browser

On 2026-12-28, a local Vite frontend used the running FastAPI backend and a separately migrated temporary SQLite database. A disposable demo account signed in, created the example trip, and the dashboard displayed it again after a reload; the server logged a successful create and subsequent list request. The screenshot is a browser capture of the rendered dashboard region with fictitious trip data. The temporary database was removed afterward. This is a manual smoke test, not evidence of delete, edit, cross-account isolation, mobile behavior or every error path.

![Dashboard with a locally created example trip](assets/sprint-04-dashboard.png)

## Verification — automated checks run for this closeout

On 2026-12-28, from the current branch, backend Ruff and mypy passed; pytest reported **99 passed, 0 failed**, one warning and 99% displayed coverage. Frontend ESLint passed, Vitest reported **63 passed, 0 failed** across 11 files, and the TypeScript/Vite production build passed. ESLint targets JS/JSX; TypeScript is checked by the build. These are local results, not hosted CI results.

Existing backend tests exercise owner CRUD and denial of cross-account reads, edits and deletes, list queries, date validation, migration and indexes. Frontend tests exercise grouping/loading, validation and optimistic create/edit rollback; these tests use mocked responses and are not browser E2E tests. The browser smoke test above is separately labeled and narrower.

## Planning and ERD conflicts

- Sprint 4's TIP-120 text calls the trips diagram **ERD v3**, but v3 was already assigned to refresh tokens in TIP-115. The implemented [ERD version table](../architecture/erd.md) assigns trips **v4**. Sprint 5's TIP-125 currently calls its planned schema ERD v4 too; resolve the next version before that migration rather than reusing v4.
- The earlier [Sprint 5 review](sprint-05-review.md) and [agent state](../agent/STATE.md) say detailed Sprint 5 tickets were absent. The current working-tree [plan](../planning/PLAN.md) now lists TIP-125–130 and estimates, but it is locally modified; approval and alignment with those older notes are not established. This report does not change planning or agent state.

## Limitations and carry-over

- No frontend delete action or confirmation exists, despite the Sprint 4 goal; authenticated deletion is currently API-only.
- A lost create response may leave a saved trip even if the UI rolls back; a retry may duplicate it. Paginated dashboard loading is not a snapshot, so concurrent changes can cause omissions.
- The form uses native date inputs, not a bespoke range-picker widget. Status is a free-form string; only `draft` is special to dashboard grouping.
- Auth refresh is coordinated per tab, not across tabs; rate limits are per process; legacy users without password hashes still need a recovery path.
- Hosted fail-then-pass ERD-guard verification and required branch-protection checks remain unverified. Direct GNU Make execution remains unverified.

## Next sprint

The current working-tree plan describes Sprint 5 as itinerary days and ordered activities (TIP-125–130), including date-change safety, activity CRUD/reorder, an aggregate endpoint, seed command and read-only view. Confirm scope, acceptance criteria, capacity and the ERD version conflict before implementation; this closeout does not implement Sprint 5.