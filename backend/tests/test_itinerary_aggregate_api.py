"""Aggregate itinerary API and query-count regression coverage."""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users

from app.models.itinerary import Activity, ActivityCategory, ItineraryDay


@pytest.mark.parametrize("day_count,activity_count", [(1, 0), (3, 2), (20, 8)])
def test_aggregate_one_query_with_growing_data(
    client: TestClient, db_session: Session, users: tuple[dict[str, str], dict[str, str]],
    day_count: int, activity_count: int,
) -> None:
    created = client.post(URL, headers=users[0], json=TRIP)
    assert created.status_code == 201
    trip_id = created.json()["id"]
    existing = db_session.query(ItineraryDay).filter_by(trip_id=trip_id).all()
    for day in existing:
        db_session.delete(day)
    db_session.flush()
    for offset in reversed(range(day_count)):
        day = ItineraryDay(trip_id=trip_id, date=date(2027, 5, 1) + timedelta(days=offset))
        db_session.add(day)
        db_session.flush()
        for position in reversed(range(activity_count)):
            db_session.add(Activity(day_id=day.id, title=f"Activity {position}",
                                    category=ActivityCategory.FOOD, position=position))
    db_session.flush()
    db_session.expire_all()
    statements: list[str] = []

    def capture(conn: Connection, cursor: Any, statement: str, parameters: Any,
                context: Any, executemany: bool) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get(f"{URL}/{trip_id}/itinerary", headers=users[0])
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert response.status_code == 200
    result = response.json()
    assert result["id"] == trip_id and result["title"] == TRIP["title"]
    assert [day["date"] for day in result["days"]] == [
        (date(2027, 5, 1) + timedelta(days=offset)).isoformat() for offset in range(day_count)
    ]
    for day in result["days"]:
        assert day["trip_id"] == trip_id
        assert [item["position"] for item in day["activities"]] == list(range(activity_count))
        assert [item["title"] for item in day["activities"]] == [
            f"Activity {position}" for position in range(activity_count)
        ]
        assert all(item["day_id"] == day["id"] for item in day["activities"])
    itinerary_queries = [sql for sql in statements if "itinerary_days" in sql.lower()]
    assert len(itinerary_queries) == 1
    assert "activities" in itinerary_queries[0].lower()
    assert len(statements) <= 2  # authentication may load the user separately


def test_aggregate_permissions_and_validation(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip = client.post(URL, headers=users[0], json=TRIP).json()["id"]
    path = f"{URL}/{trip}/itinerary"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=users[1]).status_code == 404
    assert client.get(f"{URL}/999999/itinerary", headers=users[0]).status_code == 404
    for invalid in ("0", "-1", "abc"):
        assert client.get(f"{URL}/{invalid}/itinerary", headers=users[0]).status_code == 422


def test_aggregate_trip_without_days(
    client: TestClient, db_session: Session, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip = client.post(URL, headers=users[0], json=TRIP).json()["id"]
    for day in db_session.query(ItineraryDay).filter_by(trip_id=trip).all():
        db_session.delete(day)
    db_session.flush()
    db_session.expire_all()
    response = client.get(f"{URL}/{trip}/itinerary", headers=users[0])
    assert response.status_code == 200
    assert response.json()["days"] == []