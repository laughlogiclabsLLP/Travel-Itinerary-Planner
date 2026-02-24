"""Verify demo seed creation and collision safety."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Trip, User
from app.services.authentication import authenticate
from app.services.demo_seed import DEMO_EMAIL, DEMO_PASSWORD, seed_demo


def test_seed_creates_login_and_five_day_trip(db_session: Session) -> None:
    assert seed_demo(db_session) is True
    user = authenticate(db_session, DEMO_EMAIL, DEMO_PASSWORD)
    assert user is not None
    assert user.password_hash != DEMO_PASSWORD
    trip = db_session.scalar(select(Trip).where(Trip.owner_id == user.id))
    assert trip is not None
    assert len(trip.days) == 5
    assert [day.date for day in trip.days] == sorted(day.date for day in trip.days)
    assert [day.activities[0].title for day in trip.days] == [
        "Explore Gion",
        "Visit Fushimi Inari",
        "Lunch at Nishiki Market",
        "Walk through Arashiyama",
        "Travel to Kyoto Station",
    ]
    assert all(len(day.activities) == 1 and day.activities[0].position == 0 for day in trip.days)


def test_existing_email_is_never_overwritten(db_session: Session) -> None:
    user = User(email=DEMO_EMAIL.upper(), display_name="Existing", password_hash="original")
    db_session.add(user)
    db_session.flush()
    with pytest.raises(ValueError, match="already in use"):
        seed_demo(db_session)
    assert user.display_name == "Existing"
    assert user.password_hash == "original"
    assert db_session.scalar(select(func.count()).select_from(Trip)) == 0


def test_repeat_seed_is_noop(db_session: Session) -> None:
    assert seed_demo(db_session) is True
    assert seed_demo(db_session) is False
    assert db_session.scalar(select(func.count()).select_from(User)) == 1
    assert db_session.scalar(select(func.count()).select_from(Trip)) == 1


def test_seed_refuses_a_database_with_other_users(db_session: Session) -> None:
    db_session.add(User(email="person@example.com", display_name="Person"))
    db_session.flush()
    with pytest.raises(ValueError, match="no existing users"):
        seed_demo(db_session)
    assert db_session.scalar(select(func.count()).select_from(User)) == 1
    assert db_session.scalar(select(func.count()).select_from(Trip)) == 0


def test_repeat_seed_preserves_user_edits(db_session: Session) -> None:
    assert seed_demo(db_session)
    trip = db_session.scalar(select(Trip))
    assert trip is not None
    trip.destination = "Osaka"
    trip.days[0].activities[0].title = "Personal plan"
    db_session.flush()
    assert seed_demo(db_session) is False
    assert trip.destination == "Osaka"
    assert trip.days[0].activities[0].title == "Personal plan"