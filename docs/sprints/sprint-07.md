# Sprint 7 refinement — draft

The roadmap identifies Docker and PostgreSQL as the Sprint 7 theme. This is a proposal for review, not an approved backlog: the current local plan provides no Sprint 7 ticket IDs, detailed scope or estimates. Do not treat these items as authorized implementation tickets.

| Candidate | Estimate | Draft acceptance criteria |
| --- | ---: | --- |
| Containerize API and frontend | 5h | Reproducible development images run the existing applications; configuration and build contexts are documented, and secrets are not baked into images. |
| Compose and PostgreSQL | 6h | Compose starts the app and a persistent PostgreSQL service; migrations run against a fresh database and the API connects without hard-coded credentials. |
| PostgreSQL verification and migration guidance | 5h | Automated integration checks cover migrations, ownership and itinerary writes against PostgreSQL; document backup, migration and rollback considerations for existing SQLite data. |
| Developer workflow and architecture | 2h | Document startup, ports, volumes, configuration and teardown in the README; update the system diagram to reflect the delivered services. |
| Sprint close and next refinement | 2h | Record demonstrated results, test evidence, carry-over and next planning decisions. |

These draft estimates total 20h; actual capacity and ticket identifiers require approval. Split work if investigation exceeds the budget. PostgreSQL concurrency behavior for itinerary date changes remains unverified and should be covered explicitly. Avoid claiming SQLite data migration works until a tested procedure exists. Decide the migration execution strategy, health checks, supported development platforms and CI service configuration before implementation. No credentials or external keys are required for the proposed local setup.