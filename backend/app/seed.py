"""Command-line entry point for the local demo dataset."""

import sys

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_engine
from app.services.demo_seed import seed_demo
from app.services.seed_safety import require_local_demo_database


def main() -> int:
    """Check the target before opening it, then seed in one transaction."""
    try:
        require_local_demo_database(get_settings().database_url)
        with Session(get_engine()) as session, session.begin():
            created = seed_demo(session)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Demo seed failed; check the database and apply migrations first", file=sys.stderr)
        return 1
    print("Demo data created" if created else "Demo data already exists; no changes made")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())