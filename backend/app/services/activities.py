"""Owner-scoped activity operations and transactional ordering."""

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.itinerary import Activity, ItineraryDay
from app.models.trip import Trip
from app.schemas.activity import ActivityCreate, ActivityOutput, ActivityPatch


def owned_trip(session: Session, owner_id: int, trip_id: int, *, lock: bool = False) -> Trip:
    # SQLite ignores FOR UPDATE; its write lock must precede reading ordering state.
    if lock and session.get_bind().dialect.name == "sqlite":
        session.execute(update(Trip).where(Trip.id == trip_id, Trip.owner_id == owner_id)
                        .values(id=Trip.id, updated_at=Trip.updated_at))
    query = select(Trip).where(Trip.id == trip_id, Trip.owner_id == owner_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    trip = session.scalar(query)
    if trip is None:
        raise HTTPException(status_code=404)
    return trip


def get_day(session: Session, trip_id: int, day_id: int) -> ItineraryDay:
    day = session.scalar(select(ItineraryDay).where(
        ItineraryDay.id == day_id, ItineraryDay.trip_id == trip_id
    ))
    if day is None:
        raise HTTPException(status_code=404)
    return day


def days(session: Session, trip_id: int) -> list[ItineraryDay]:
    return list(session.scalars(select(ItineraryDay).where(ItineraryDay.trip_id == trip_id)
                                .order_by(ItineraryDay.date, ItineraryDay.id)))


def activities(session: Session, day_id: int) -> list[Activity]:
    return list(session.scalars(select(Activity).where(Activity.day_id == day_id)
                                .order_by(Activity.position, Activity.id)
                                .execution_options(populate_existing=True)))


def get_activity(session: Session, trip_id: int, activity_id: int) -> Activity:
    activity = session.scalar(select(Activity).join(ItineraryDay).where(
        Activity.id == activity_id, ItineraryDay.trip_id == trip_id
    ).execution_options(populate_existing=True))
    if activity is None:
        raise HTTPException(status_code=404)
    return activity


def assign_positions(items: list[Activity]) -> None:
    for position, activity in enumerate(items):
        activity.position = position


def commit(session: Session) -> None:
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise


def commit_with_snapshot(session: Session, items: list[Activity]) -> list[ActivityOutput]:
    """Return the committed mutation's values, not a later transaction's state."""
    try:
        session.flush()
        result = [ActivityOutput.model_validate(item) for item in items]
        commit(session)
    except Exception:
        session.rollback()
        raise
    return result


def create(session: Session, day_id: int, data: ActivityCreate) -> ActivityOutput:
    items = activities(session, day_id)
    activity = Activity(day_id=day_id, position=len(items), **data.model_dump())
    assign_positions(items)
    session.add(activity)
    return commit_with_snapshot(session, [activity])[0]


def modify(
    session: Session, trip_id: int, activity: Activity, data: ActivityPatch
) -> ActivityOutput:
    changes = data.model_dump(exclude_unset=True)
    target_day = changes.pop("day_id", activity.day_id)
    position = changes.pop("position", None)
    get_day(session, trip_id, target_day)
    current = {name: getattr(activity, name) for name in ActivityCreate.model_fields}
    try:
        ActivityCreate.model_validate({**current, **changes})
    except ValidationError as exc:
        raise RequestValidationError(
            exc.errors(include_input=False, include_context=False, include_url=False)
        ) from None
    source = activities(session, activity.day_id)
    source.remove(activity)
    target = source if target_day == activity.day_id else activities(session, target_day)
    if position is None:
        position = min(activity.position, len(target)) if target is source else len(target)
    if position > len(target):
        raise HTTPException(status_code=422, detail="Position is outside the destination day")
    for name, value in changes.items():
        setattr(activity, name, value)
    activity.day_id = target_day
    target.insert(position, activity)
    assign_positions(source)
    assign_positions(target)
    return commit_with_snapshot(session, [activity])[0]


def remove(session: Session, activity: Activity) -> None:
    items = activities(session, activity.day_id)
    items.remove(activity)
    session.delete(activity)
    assign_positions(items)
    commit(session)


def reorder(session: Session, day_id: int, ids: list[int]) -> list[ActivityOutput]:
    items = activities(session, day_id)
    by_id = {item.id: item for item in items}
    if len(ids) != len(by_id) or set(ids) != set(by_id):
        raise HTTPException(status_code=422,
                    detail="Provide every activity in this day exactly once")
    ordered = [by_id[activity_id] for activity_id in ids]
    assign_positions(ordered)
    return commit_with_snapshot(session, ordered)