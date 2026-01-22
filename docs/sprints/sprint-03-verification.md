# Sprint 3 verification and carry-over

On 2026-12-28 the full backend and frontend checks were run for this close-out: Ruff, mypy, pytest, frontend lint and Vitest. The login screenshot is visual evidence only; it does not demonstrate backend connectivity or real credential handling. The prior TIP-118 checks included mocked session restoration, validation and invalid credentials.

## Carry-over

- Refresh rotation is coordinated per tab, so concurrent tabs can revoke a session family.
- Auth rate limiting uses per-process storage; multi-worker deployments need shared edge limits.
- Legacy users with null password hashes need a safe recovery path.
- Hosted fail-then-pass verification of TIP-110 and required-check branch protection remain unverified.
- Backend suite duration has varied around the TIP-111 five-second target; direct GNU Make execution remains unverified.
- The prior Sprint 3 refinement proposed 27h versus the 20h plan; approval or splitting remains unresolved. Actual hours were not tracked.
- Frontend lint targets JS/JSX; TypeScript is checked by the production build.