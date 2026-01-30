"""Foreign-key behavior when deleting trip owners."""

from datetime import date
from sqlite3 import Connection

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import ConnectionPoolEntry

from app.db.base import Base
from app.models import Trip, User


def test_owner_delete_rejected_until_trip_deleted() -> None:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection: Connection, _connection_record: ConnectionPoolEntry
    ) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    try:
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            assert session.connection().exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
            owner = User(email="owner@example.test", display_name="Owner")
            session.add(owner)
            session.flush()
            trip = Trip(owner_id=owner.id, title="Journey", destination="Paris",
                        start_date=date(2027, 3, 1), end_date=date(2027, 3, 5), currency="EUR")
            session.add(trip)
            session.commit()
            owner_id, trip_id = owner.id, trip.id

            session.delete(owner)
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

            remaining = session.scalar(select(Trip).where(Trip.id == trip_id))
            assert remaining is not None
            assert (remaining.owner_id, remaining.title) == (owner_id, "Journey")
            assert session.get(User, owner_id) is not None

            session.delete(remaining)
            session.commit()
            surviving_owner = session.get(User, owner_id)
            assert surviving_owner is not None
            session.delete(surviving_owner)
            session.commit()
            assert session.get(Trip, trip_id) is None
            assert session.get(User, owner_id) is None
    finally:
        engine.dispose()