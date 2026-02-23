"""Create a non-destructive local demonstration account and itinerary."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Trip, User
from app.models.itinerary import Activity, ActivityCategory
from app.services.authentication import authenticate
from app.services.itinerary import sync_days

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "DemoTravel123!"
DEMO_TITLE = "Demo: Five days in Kyoto"


def seed_demo(session: Session) -> bool:
    """Create the demo once; never overwrite existing accounts or trips.

    Return True when created and False for an intact existing demo.
    The caller owns transaction commit or rollback.
    """
    existing = session.scalar(select(User).where(func.lower(User.email) == DEMO_EMAIL))
    if existing is not None:
        authenticated = authenticate(session, DEMO_EMAIL, DEMO_PASSWORD)
        trip = session.scalar(
            select(Trip).where(Trip.owner_id == existing.id, Trip.title == DEMO_TITLE)
        )
        if authenticated is not None and existing.role == "user" and trip is not None:
            return False
        raise ValueError("Demo email is already in use; no data was changed")

    if session.scalar(select(User.id).limit(1)) is not None:
        raise ValueError("Demo seed requires a database with no existing users")

    user = User(
        email=DEMO_EMAIL,
        display_name="Demo Traveler",
        password_hash=hash_password(DEMO_PASSWORD),
    )
    session.add(user)
    session.flush()
    trip = Trip(
        owner_id=user.id,
        title=DEMO_TITLE,
        destination="Kyoto",
        start_date=date(2027, 4, 12),
        end_date=date(2027, 4, 16),
        currency="JPY",
        status="draft",
    )
    sync_days(trip, trip.start_date, trip.end_date)
    activities = (
        ("Explore Gion", ActivityCategory.SIGHTSEEING),
        ("Visit Fushimi Inari", ActivityCategory.SIGHTSEEING),
        ("Lunch at Nishiki Market", ActivityCategory.FOOD),
        ("Walk through Arashiyama", ActivityCategory.SIGHTSEEING),
        ("Travel to Kyoto Station", ActivityCategory.TRANSPORT),
    )
    for day, (title, category) in zip(trip.days, activities, strict=True):
        day.activities.append(Activity(title=title, category=category, position=0))
    session.add(trip)
    session.flush()
    return True