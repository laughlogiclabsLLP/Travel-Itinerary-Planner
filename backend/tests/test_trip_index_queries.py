"""Exercise trip owner and date indexes with real result sets."""

from datetime import date

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import Trip, User


def test_owner_and_date_queries_and_sqlite_index_plans() -> None:
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            first = User(email="first@example.test", display_name="First")
            second = User(email="second@example.test", display_name="Second")
            session.add_all([first, second])
            session.flush()
            first_id, second_id = first.id, second.id
            for owner_id, title, start, end in [
                (first_id, "before", date(2027, 2, 28), date(2027, 3, 1)),
                (first_id, "lower", date(2027, 3, 1), date(2027, 3, 2)),
                (first_id, "upper", date(2027, 3, 31), date(2027, 4, 1)),
                (first_id, "after", date(2027, 4, 1), date(2027, 4, 2)),
                (second_id, "other", date(2027, 3, 1), date(2027, 3, 31)),
            ]:
                session.add(Trip(owner_id=owner_id, title=title, destination="Paris",
                                 start_date=start, end_date=end, currency="EUR"))
            session.commit()

        queries = [
            ("owner_id = :owner", {"owner": first_id},
             {"before", "lower", "upper", "after"}, {"ix_trips_owner_id"}),
            ("start_date >= :lo AND start_date <= :hi", {"lo": "2027-03-01", "hi": "2027-03-31"},
             {"lower", "upper", "other"}, {"ix_trips_start_date"}),
            ("end_date >= :lo AND end_date <= :hi", {"lo": "2027-03-01", "hi": "2027-03-31"},
             {"before", "lower", "other"}, {"ix_trips_end_date"}),
            ("owner_id = :owner AND start_date >= :lo AND start_date <= :hi",
             {"owner": first_id, "lo": "2027-03-01", "hi": "2027-03-31"},
             {"lower", "upper"}, {"ix_trips_owner_id", "ix_trips_start_date"}),
            ("owner_id = :owner AND end_date >= :lo AND end_date <= :hi",
             {"owner": second_id, "lo": "2027-03-01", "hi": "2027-03-31"},
             {"other"}, {"ix_trips_owner_id", "ix_trips_end_date"}),
        ]
        with engine.connect() as conn:
            for predicate, params, expected, acceptable_indexes in queries:
                sql = f"SELECT title FROM trips WHERE {predicate}"
                assert set(conn.execute(text(sql), params).scalars()) == expected
                details = [row[3].upper() for row in conn.execute(
                    text(f"EXPLAIN QUERY PLAN {sql}"), params
                )]
                assert any(
                    "SEARCH" in detail and "USING INDEX" in detail
                    and any(index.upper() in detail for index in acceptable_indexes)
                    for detail in details
                ), details
    finally:
        engine.dispose()