"""Trip itinerary generation and safe date changes."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users

from app.models import Activity, ActivityCategory, ItineraryDay


def test_days_follow_dates_without_losing_activities(
    client: TestClient, db_session: Session, users: tuple[dict[str, str], dict[str, str]]
) -> None:
    owner, other = users
    response = client.post(URL, headers=owner, json=TRIP)
    assert response.status_code == 201
    trip_id = response.json()["id"]
    trip_url = f"{URL}/{trip_id}"

    def days() -> list[ItineraryDay]:
        return list(db_session.scalars(select(ItineraryDay).where(
            ItineraryDay.trip_id == trip_id).order_by(ItineraryDay.date)))

    initial = days()
    assert [day.date for day in initial] == [date(2027, 5, n) for n in (1, 2, 3)]
    activity = Activity(day_id=initial[0].id, title="Museum", category=ActivityCategory.SIGHTSEEING,
                        position=0, cost_minor=1234)
    db_session.add(activity)
    db_session.commit()
    activity_id, first_day_id = activity.id, initial[0].id
    unauthorized = client.patch(trip_url, headers=other, json={"start_date": "2027-05-02"})
    assert unauthorized.status_code == 404
    assert client.patch(trip_url, headers=owner, json={
        "start_date": "2027-05-02", "title": "Changed"
    }).status_code == 409
    assert client.get(trip_url, headers=owner).json()["title"] == TRIP["title"]
    assert db_session.get(Activity, activity_id) is not None
    assert len(days()) == 3

    assert client.patch(trip_url, headers=owner, json={
        "start_date": "2027-04-30", "end_date": "2027-05-02"
    }).status_code == 200
    assert [day.date for day in days()] == [date(2027, 4, 30), date(2027, 5, 1), date(2027, 5, 2)]
    assert db_session.get(Activity, activity_id).day_id == first_day_id  # type: ignore[union-attr]
    assert client.delete(trip_url, headers=owner).status_code == 204
    assert days() == []
    assert db_session.get(Activity, activity_id) is None