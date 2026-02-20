"""Synchronize itinerary days without discarding activities."""

from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.itinerary import ItineraryDay
from app.models.trip import Trip


def get_itinerary(session: Session, owner_id: int, trip_id: int) -> Trip:
    """Load the owner's complete itinerary in one SQL statement."""
    statement = (
        select(Trip)
        .where(Trip.id == trip_id, Trip.owner_id == owner_id)
        .options(joinedload(Trip.days).joinedload(ItineraryDay.activities))
        .execution_options(populate_existing=True)
    )
    trip = session.execute(statement).unique().scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=404)
    return trip


def sync_days(trip: Trip, start: date, end: date) -> None:
    existing = {day.date: day for day in trip.days}
    removed = [day for day in trip.days if not start <= day.date <= end]
    if any(day.activities for day in removed):
        raise HTTPException(status_code=409)
    for day in removed:
        trip.days.remove(day)
    for offset in range((end - start).days + 1):
        day_date = start + timedelta(days=offset)
        if day_date not in existing:
            trip.days.append(ItineraryDay(date=day_date))