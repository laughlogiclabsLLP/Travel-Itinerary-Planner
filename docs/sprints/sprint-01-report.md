# Sprint 1 delivery report

Ticket: TIP-107 — Sprint 1 close and refine Sprint 3. Scheduled close-out: 2025-12-03. Live verification was performed on 2026-12-26; scheduled Git dates are not evidence of when execution occurred.

## Delivery summary

The starter FastAPI and React applications run together. Release notes for 0.1.0 and a real browser screenshot are included. No authentication or persistence feature was implemented as part of this close-out.

| Ticket | Delivery | Estimated hours | Previously reported actual hours |
| --- | --- | ---: | --- |
| TIP-101 | Audit and baseline configuration merged | 5 | Not supplied in progress file |
| TIP-102 | FastAPI health API and dependencies merged | 5 | 3 |
| TIP-103 | Backend checks, coverage, and test tooling merged | 5 | 3 |
| TIP-104 | React scaffold and health-state tests merged | 5 | 4 |
| TIP-105 | CI workflow merged; required-check enforcement unverified | 5 | 2 |
| TIP-106 | Setup and contribution docs merged; Make execution unverified | 5 | 3 |
| TIP-107 | Demo, release notes, report, and Sprint 3 refinement delivered on feature branch | 5 | Not independently tracked |

The plan's heading says 30 hours, but its seven 5-hour ticket estimates total **35 hours**. The supplied progress file reports 15 actual hours across TIP-102 through TIP-106; it is not a complete independently timed sprint total. Resolve the budget discrepancy before further scheduling.

## Demo and validation

![Home shows API: ok](assets/sprint-01-home.png)

- Started the existing API on port 8000 and Vite on port 5173; the rendered Home page showed `API: ok` through Vite's `/api` proxy.
- Stopped the API and reloaded Home: `API: unavailable` appeared. Vite emitted expected proxy failures while the upstream API was down.
- Navigated to an unknown path: the rendered 404 page appeared.
- Backend: Ruff and strict mypy passed; pytest **3 passed, 0 failed**, with **100% application coverage**. A dependency deprecation warning remains.
- Frontend: ESLint passed; Vitest **3 passed, 0 failed**; TypeScript/Vite production build passed.
- These local checks are not proof of a hosted Actions run or branch-protection enforcement.

## Decisions and scope corrections

- Preserve inherited Django code while developing the separate FastAPI package.
- Keep npm commands at the repository root, matching the existing package and lockfile. The original frontend-directory installation criterion is not yet satisfied by a standalone frontend package.
- Refine Sprint 3 against the actual health-only API and placeholder auth screens. SQLAlchemy, Alembic, the users model, and an ERD must first arrive in Sprint 2.
- The Sprint 3 source lacks ticket IDs: refinement uses titles, not invented IDs.
- Proposed Sprint 3 estimates total 27 hours versus the 20-hour baseline. Obtain capacity approval or split/defer work; no scope increase is approved by this report.
- No schema changed in TIP-107, so no ERD version was created. No external provider or environment variable was introduced.

## Carry-over and risks

- TIP-105: require and verify `Backend checks` and `Frontend checks` on `main` in GitHub settings; do not treat this as complete merely because the workflow was merged.
- TIP-106: execute GNU Make targets on a machine with Make installed. Their underlying commands pass locally, but that is not direct Make verification.
- Assign and detail Sprint 2 tickets before implementation; the current planning file jumps from Sprint 1 to Sprint 3.
- Preserve the existing npm dependency-audit and TypeScript/JSX coexistence concerns for a scoped follow-up; close-out does not upgrade dependencies or rewrite frontend tooling.

## Documentation delta

- README: added Sprint 1 delivery section and screenshot; existing setup instructions retained.
- CHANGELOG: added 0.1.0 delivered features and limitations.
- Sprint 3: added refined work items, dependencies, estimate rationale, acceptance criteria, and capacity constraints.
- Agent state: records Sprint 1 close-out and carries forward unresolved repository settings and planning prerequisites.
- Schedule: mark TIP-107 slots used **locally only**, outside the committed/pushed diff.

## Next step

Review and merge TIP-107, then approve a Sprint 2 plan with actual ticket IDs and commit slots. Do not jump directly to Sprint 3 authentication.