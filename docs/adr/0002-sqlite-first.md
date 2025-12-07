# ADR 0002: Use SQLite first

## Status

Accepted for Sprint 2; PostgreSQL is planned for Sprint 7.

## Context

The application needs a reproducible local database and migrations without requiring a database server during early development.

## Decision

Use SQLAlchemy 2 and Alembic with SQLite as the development default. `TIP_DATABASE_URL` selects the database for both the application and migrations. Keep the application SQLite database separate from the inherited Django database. No authentication data is modeled in this decision.

## Consequences

- Developers can migrate a local database without provisioning a server.
- PostgreSQL differences, deployment configuration, and migration testing against PostgreSQL remain future work.
- Local database files must not be committed; use a temporary URL for automated tests.