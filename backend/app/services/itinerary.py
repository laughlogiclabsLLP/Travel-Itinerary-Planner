"""Synchronize itinerary days without discarding activities."""

from datetime import date, timedelta

from fastapi import HTTPException

from app.models.itinerary import ItineraryDay
from app.models.trip import Trip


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