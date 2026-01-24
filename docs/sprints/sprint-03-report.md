# Sprint 3 report

## Demo evidence

The sign-in screen was captured from the local Vite application on 2026-12-28. The backend was not running for this screenshot; it demonstrates the rendered form, not a successful login or a complete session flow.

![Local sign-in screen](assets/sprint-03-login.png)

## Delivery

| Ticket | Estimate | Result |
| --- | ---: | --- |
| TIP-114 | 3h | Registration with Argon2 and generic duplicate responses. |
| TIP-115 | 5h | Login and rotating refresh-token families. |
| TIP-116 | 3h | Current-user and role dependencies, rate limits and headers. |
| TIP-117 | 3h | Integration readiness registry, safe discovery and disabled helper. |
| TIP-118 | 5h | Forms, protected account, session restoration and feature hook. |
| TIP-119 | 1h | This close-out, changelog, authentication guide and planning review, pending branch review. |

The plan totals 20h; actual hours were not independently tracked. TIP-114 through TIP-118 were merged locally; hosted merge and required-check status should be verified separately.

## Verification and carry-over

See [verification notes](sprint-03-verification.md) for the checks and remaining risks. The [Sprint 5 review](sprint-05-review.md) records planning gaps without inventing ticket IDs or estimates.