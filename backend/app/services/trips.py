"""Owner-scoped trip persistence and update validation."""

from typing import Literal

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.trip import Trip
from app.schemas.trip import TripCreate, TripPatch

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
    session.add(trip)
    session.commit()
    session.refresh(trip)
    return trip


def update_trip(session: Session, trip: Trip, data: TripPatch) -> Trip:
    changes = data.model_dump(exclude_unset=True)
    current = {name: getattr(trip, name) for name in TripCreate.model_fields}
    try:
        TripCreate.model_validate({**current, **changes})
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False, include_url=False)
        raise RequestValidationError(errors) from None
    for name, value in changes.items():
        setattr(trip, name, value)
    session.commit()
    session.refresh(trip)
    return trip


def delete_trip(session: Session, trip: Trip) -> None:
    session.delete(trip)
    session.commit()