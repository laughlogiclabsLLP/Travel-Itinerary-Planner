"""Authenticated trip CRUD endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.db.session import get_session
from app.models import User
from app.models.trip import Trip
from app.schemas.activity import ItineraryOutput
from app.schemas.trip import TripCreate, TripOutput, TripPage, TripPatch
from app.services import itinerary, trips

router = APIRouter(prefix="/trips", tags=["trips"])
CurrentUser = Annotated[User, Depends(get_current_user)]
Database = Annotated[Session, Depends(get_session)]


@router.post("", response_model=TripOutput, status_code=status.HTTP_201_CREATED)
def create_trip(data: TripCreate, user: CurrentUser, session: Database) -> Trip:
    return trips.create_trip(session, user.id, data)


@router.get("", response_model=TripPage)
def list_trips(
    user: CurrentUser, session: Database,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    sort: trips.SortField = "start_date",
    order: trips.SortOrder = "asc",
    status_filter: Annotated[str | None, Query(alias="status", min_length=1, max_length=32)] = None,
) -> TripPage:
    items, total = trips.list_trips(session, user.id, limit, offset, sort, order, status_filter)
    return TripPage(items=[TripOutput.model_validate(item) for item in items], total=total,
                    limit=limit, offset=offset)


@router.get("/{trip_id}/itinerary", response_model=ItineraryOutput)
def get_itinerary(trip_id: Annotated[int, Path(gt=0)], user: CurrentUser,
                  session: Database) -> Trip:
    return itinerary.get_itinerary(session, user.id, trip_id)


@router.get("/{trip_id}", response_model=TripOutput)
def get_trip(trip_id: int, user: CurrentUser, session: Database) -> Trip:
    return trips.get_trip(session, user.id, trip_id)


@router.patch("/{trip_id}", response_model=TripOutput)
def update_trip(trip_id: int, data: TripPatch, user: CurrentUser, session: Database) -> Trip:
    return trips.update_trip(session, trips.get_trip(session, user.id, trip_id), data)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(trip_id: int, user: CurrentUser, session: Database) -> Response:
    trips.delete_trip(session, trips.get_trip(session, user.id, trip_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)