"""Owner-scoped trip persistence and update validation."""

from typing import Literal

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.itinerary import Activity, ItineraryDay
from app.models.trip import Trip
from app.schemas.trip import TripCreate, TripPatch
from app.services.itinerary import sync_days

SortField = Literal["start_date", "end_date", "title", "created_at"]
SortOrder = Literal["asc", "desc"]


def get_trip(session: Session, owner_id: int, trip_id: int) -> Trip:
    trip = session.scalar(select(Trip).where(Trip.id == trip_id, Trip.owner_id == owner_id))
    if trip is None:
        raise HTTPException(status_code=404)
    return trip


def list_trips(
    session: Session, owner_id: int, limit: int, offset: int, sort: SortField,
    order: SortOrder, status: str | None,
) -> tuple[list[Trip], int]:
    conditions = [Trip.owner_id == owner_id]
    if status is not None:
        conditions.append(Trip.status == status)
    total = session.scalar(select(func.count()).select_from(Trip).where(*conditions)) or 0
    column = getattr(Trip, sort)
    ordering = column.asc() if order == "asc" else column.desc()
    statement = (select(Trip).where(*conditions).order_by(ordering, Trip.id.asc())
                 .offset(offset).limit(limit))
    return list(session.scalars(statement)), total


def create_trip(session: Session, owner_id: int, data: TripCreate) -> Trip:
    trip = Trip(owner_id=owner_id, **data.model_dump())
    sync_days(trip, data.start_date, data.end_date)
    session.add(trip)
    session.commit()
    session.refresh(trip)
    return trip


def update_trip(session: Session, trip: Trip, data: TripPatch) -> Trip:
    changes = data.model_dump(exclude_unset=True)
    # SQLite ignores FOR UPDATE, so acquire its write lock before refreshing state.
    if session.get_bind().dialect.name == "sqlite":
        session.execute(
            update(Trip).where(Trip.id == trip.id).values(id=Trip.id, updated_at=Trip.updated_at)
        )
    locked = session.scalar(
        select(Trip).where(Trip.id == trip.id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None:
        raise HTTPException(status_code=404)
    trip = locked
    session.expire(trip, ["days"])
    current = {name: getattr(trip, name) for name in TripCreate.model_fields}
    try:
        validated = TripCreate.model_validate({**current, **changes})
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False, include_url=False)
        raise RequestValidationError(errors) from None
    if "start_date" in changes or "end_date" in changes:
        sync_days(trip, validated.start_date, validated.end_date)
    for name, value in changes.items():
        setattr(trip, name, value)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        # A concurrent activity insert can win after the check in sync_days.
        # The RESTRICT foreign key is the final guard against losing it.
        code = getattr(exc.orig, "pgcode", None) or getattr(exc.orig, "sqlstate", None)
        if ("start_date" in changes or "end_date" in changes) and (
            code == "23503" or "FOREIGN KEY constraint failed" in str(exc.orig)
        ):
            raise HTTPException(status_code=409, detail="A day has activities") from exc
        raise
    session.refresh(trip)
    return trip


def delete_trip(session: Session, trip: Trip) -> None:
    session.execute(delete(Activity).where(Activity.day_id.in_(
        select(ItineraryDay.id).where(ItineraryDay.trip_id == trip.id)
    )))
    session.delete(trip)
    session.commit()