"""Authenticated day and activity endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.db.session import get_session
from app.models import User
from app.models.itinerary import Activity, ItineraryDay
from app.schemas.activity import (
    ActivityCreate,
    ActivityOutput,
    ActivityPatch,
    DayOutput,
    ReorderActivities,
)
from app.services import activities

router = APIRouter(prefix="/trips/{trip_id}", tags=["activities"])
CurrentUser = Annotated[User, Depends(get_current_user)]
Database = Annotated[Session, Depends(get_session)]


@router.get("/days", response_model=list[DayOutput])
def list_days(trip_id: int, user: CurrentUser, session: Database) -> list[ItineraryDay]:
    activities.owned_trip(session, user.id, trip_id)
    return activities.days(session, trip_id)


@router.get("/days/{day_id}/activities", response_model=list[ActivityOutput])
def list_activities(trip_id: int, day_id: int, user: CurrentUser,
                    session: Database) -> list[Activity]:
    activities.owned_trip(session, user.id, trip_id)
    activities.get_day(session, trip_id, day_id)
    return activities.activities(session, day_id)


@router.post("/days/{day_id}/activities", response_model=ActivityOutput,
             status_code=status.HTTP_201_CREATED)
def create_activity(trip_id: int, day_id: int, data: ActivityCreate, user: CurrentUser,
                    session: Database) -> ActivityOutput:
    activities.owned_trip(session, user.id, trip_id, lock=True)
    activities.get_day(session, trip_id, day_id)
    return activities.create(session, day_id, data)


@router.put("/days/{day_id}/activities/order", response_model=list[ActivityOutput])
def reorder_activities(trip_id: int, day_id: int, data: ReorderActivities, user: CurrentUser,
                       session: Database) -> list[ActivityOutput]:
    activities.owned_trip(session, user.id, trip_id, lock=True)
    activities.get_day(session, trip_id, day_id)
    return activities.reorder(session, day_id, data.activity_ids)


@router.get("/activities/{activity_id}", response_model=ActivityOutput)
def get_activity(trip_id: int, activity_id: int, user: CurrentUser, session: Database) -> Activity:
    activities.owned_trip(session, user.id, trip_id)
    return activities.get_activity(session, trip_id, activity_id)


@router.patch("/activities/{activity_id}", response_model=ActivityOutput)
def update_activity(trip_id: int, activity_id: int, data: ActivityPatch, user: CurrentUser,
                    session: Database) -> ActivityOutput:
    activities.owned_trip(session, user.id, trip_id, lock=True)
    activity = activities.get_activity(session, trip_id, activity_id)
    return activities.modify(session, trip_id, activity, data)


@router.delete("/activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(trip_id: int, activity_id: int, user: CurrentUser,
                    session: Database) -> Response:
    activities.owned_trip(session, user.id, trip_id, lock=True)
    activities.remove(session, activities.get_activity(session, trip_id, activity_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)