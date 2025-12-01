# Contributing

## Development setup

Follow the repository README Quickstart to install dependencies and run the API and frontend. Python dependencies are isolated under `backend/`; JavaScript dependencies are managed by the root `package-lock.json`.

## Branches and commits

- Create one focused branch per ticket from the latest `main`: `feature/TIP-###-short-name`.
- Use conventional commit messages, for example `feat(api): add trip endpoint (TIP-123)`.
- When a ticket supplies scheduled commit dates, create commits through `scripts/commit-at.ps1` using the assigned slots and paths for that commit. Do not reuse or invent slots.
- Do not commit secrets, local environment files, generated build output, or unrelated changes.
- Do not push unless the ticket or reviewer explicitly requests it.

## Pull request checklist

- Keep the pull request focused on its ticket and link the ticket in the description.
- Explain the behavior and any setup or migration requirements.
- Add or update tests for changed behavior; ensure lint, type checks, tests, and builds pass.
- Update the matching README section when behavior or setup changes.
- Update the ERD with schema changes and the system diagram when adding a service or infrastructure component.
- Add new environment variable names to `.env.example` without values.
- Note any deferred work or blocker in `docs/agent/STATE.md`.
