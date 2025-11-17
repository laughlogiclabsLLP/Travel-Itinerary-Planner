# Travel-Itinerary-Planner: agent instructions

## Project
Travel itinerary planner. Backend: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, pytest, ruff, mypy, in `backend/`. Frontend: React, TypeScript, Vite, Tailwind, Vitest, Playwright, in `frontend/`. Docker and PostgreSQL arrive in Sprint 7.

## Sources of truth (read before working)
1. `docs/planning/PLAN.md` for goals, ticket IDs, hours and key policy.
2. `docs/sprints/sprint-NN.md` for the current sprint tickets, if it exists.
3. `docs/agent/STATE.md` for what is already done and which ticket is next.
4. `docs/agent/schedule.md` for commit dates, unless the user gives dates in the prompt.
If these disagree, follow the most specific one and mention the conflict in the completion report.

## Workflow for every ticket
1. Confirm the ticket ID and read its tasks and acceptance criteria. Do not start tickets that were not requested.
2. Create branch `feature/TIP-###-short-name` from the latest `main`.
3. Work in small, logical commits (target 3 to 8 per ticket): for example model and migration, API, tests, UI, docs.
4. Run before every commit: backend `ruff check .`, `mypy app`, `pytest`; frontend `npm run lint`, `npm test`. Fix failures. If the same failure persists after 3 attempts, stop and report it.
5. Update docs in the same commit as the code they describe (rules below).
6. When all acceptance criteria are met, update `docs/agent/STATE.md`, then print the completion report.

## Docs move with code
- Behaviour or setup changes: update the matching README section (Quickstart, Configuration, Database, Docker, and so on). Never rewrite the whole README; append or edit the relevant section.
- Any change to `backend/app/models/` or `backend/migrations/versions/` must change `docs/architecture/erd.md` in the same commit: update the Mermaid diagram, add a row to the version table, and end the commit message with `[ERD vN]`.
- New environment variable: add the name (not the value) to `.env.example` and the README Configuration section.
- New component such as Docker service, Redis or WebSocket: update `docs/architecture/system.md`.
- Each sprint end: add a `CHANGELOG.md` entry.

## External services and keys
- Never ask the user to paste secrets into chat and never commit secret values.
- A feature that needs a key must be registered in `backend/app/integrations/registry.py`. Without the key it stays inactive: the backend returns 503 with code `FEATURE_NOT_CONFIGURED`, and the frontend still shows the button, disabled, with the tooltip: Not configured yet. See docs/integrations/<name>.md.
- Write tests for both the enabled (mocked provider) and disabled states.

## Do
- Keep changes inside the ticket scope. Record follow-up ideas in `docs/agent/STATE.md` under Parking lot.
- Write tests for new logic: unit tests for services, integration tests for endpoints, E2E for user flows from Sprint 6 onward.
- Use conventional commit messages: `feat(scope): summary (TIP-015)`.

## Do not
- Do not edit `.env`, secrets, lock files by hand, or files unrelated to the ticket.
- Do not use `git commit --no-verify`, `git push --force`, `git reset --hard`, or rewrite pushed history unless the user explicitly asks.
- Do not push unless the prompt says to push. When told to push, push only the current feature branch or `main` as instructed.
- Do not mark a ticket complete while any test, lint or type check fails.
- Do not invent commit dates. If no date is available, stop and ask.

## Commit dates (scheduled commits)
When the user supplies dates (in the prompt or `docs/agent/schedule.md`), every commit must carry that date as both author date and committer date.
- Always commit through `scripts/commit-at.ps1`: `.\scripts\commit-at.ps1 -Message "feat(db): add trips table (TIP-020) [ERD v3]" -Date "2027-02-13 09:30:00 -0500" -Paths backend,docs`
- It is equivalent to: set `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE`, run `git commit`, then remove both variables. Never leave those variables set.
- Use dates in the given order. A commit must never be dated earlier than the previous commit on the branch.
- Use exactly the UTC offset the user gives (for example -0500 in winter, -0400 in summer).
- If a ticket needs more commits than there are slots, ask for more slots rather than reusing a date.
- Merging a feature branch: use `git merge --no-ff` with the same two environment variables set to the date of the last commit plus one minute, or fast-forward when possible.
- After committing, verify with `git log -5 --format="%h %ad | %cd | %s" --date=iso` and include the output in the completion report. Author date and committer date must match.

## Completion report (print this when a ticket is finished)
End the final message with this block, exactly in this shape, so it is easy to read or search:

```
TICKET_COMPLETE: TIP-###
Title: <ticket title>
Branch: <branch name>
Hours (estimate vs actual): <x> / <y>
Commits:
  <short hash> | <author date> | <message>
Tests: backend <pass/fail counts>, frontend <pass/fail counts>
Docs changed: <README sections, ERD version, system diagram, CHANGELOG>
Acceptance criteria: <each one, met or not met>
Pushed: <yes/no, branch>
Next ticket: TIP-###
Blockers or questions: <none or list>
```

If the ticket is not finished, print `TICKET_INCOMPLETE: TIP-###` with the same block and the reason.