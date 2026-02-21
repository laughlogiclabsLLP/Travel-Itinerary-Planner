"""Distinct aggregate itinerary regressions across persistence and activity mutations."""

from datetime import time
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import event, update
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users

from app.models.itinerary import Activity, ActivityCategory
from app.models.trip import Trip
from app.schemas.activity import ItineraryOutput
from app.services.itinerary import get_itinerary


def create_trip(client: TestClient, headers: dict[str, str]) -> str:
    response = client.post(URL, headers=headers, json=TRIP)
    assert response.status_code == 201
    return f"{URL}/{response.json()['id']}"


def aggregate(client: TestClient, trip: str, headers: dict[str, str]) -> dict[str, Any]:
    response = client.get(f"{trip}/itinerary", headers=headers)
    assert response.status_code == 200
    return dict(response.json())


def add_activity(client: TestClient, trip: str, day_id: int,
                 headers: dict[str, str], title: str) -> int:
    response = client.post(f"{trip}/days/{day_id}/activities", headers=headers,
                           json={"title": title, "category": "food"})
    assert response.status_code == 201
    return int(response.json()["id"])


def test_mixed_empty_days_and_tied_positions_preserve_every_activity(
    client: TestClient, db_session: Session, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip = create_trip(client, users[0])
    days = aggregate(client, trip, users[0])["days"]
    first, middle, last = (day["id"] for day in days)
    records = [
        Activity(day_id=middle, title="Later", category=ActivityCategory.FOOD, position=5),
        Activity(day_id=middle, title="Tie A", category=ActivityCategory.OTHER, position=2),
        Activity(day_id=middle, title="Tie B", category=ActivityCategory.TRANSPORT, position=2),
    ]
    db_session.add_all(records)
    db_session.flush()
    ids = {record.id for record in records}
    db_session.expire_all()

    result = aggregate(client, trip, users[0])["days"]
    assert [day["id"] for day in result] == [first, middle, last]
    assert result[0]["activities"] == result[2]["activities"] == []
    items = result[1]["activities"]
    assert [item["position"] for item in items] == [2, 2, 5]
    assert {item["id"] for item in items} == ids
    assert {item["title"] for item in items[:2]} == {"Tie A", "Tie B"}
    assert all(item["day_id"] == middle for item in items)


def test_aggregate_isolates_trips_for_same_and_different_owners(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    owner, other = users
    trips = [create_trip(client, owner), create_trip(client, owner), create_trip(client, other)]
    for trip, headers, title in zip(trips, (owner, owner, other), ("A", "B", "Private"),
                                    strict=True):
        day = aggregate(client, trip, headers)["days"][0]["id"]
        add_activity(client, trip, day, headers, title)

    for trip, headers, title in zip(trips, (owner, owner, other), ("A", "B", "Private"),
                                    strict=True):
        days = aggregate(client, trip, headers)["days"]
        assert [item["title"] for day in days for item in day["activities"]] == [title]
    forbidden = client.get(f"{trips[2]}/itinerary", headers=owner)
    missing = client.get(f"{URL}/999999/itinerary", headers=owner)
    assert forbidden.status_code == missing.status_code == 404
    assert forbidden.json() == missing.json()


def test_serialization_uses_loaded_snapshot_and_refreshes_existing_identity(
    client: TestClient, db_session: Session, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip_path = create_trip(client, users[0])
    trip_id = int(trip_path.rsplit("/", 1)[1])
    day_id = aggregate(client, trip_path, users[0])["days"][0]["id"]
    activity_id = add_activity(client, trip_path, day_id, users[0], "Before")
    trip = db_session.get(Trip, trip_id)
    assert trip is not None
    owner_id = trip.owner_id
    assert trip.days[0].activities[0].title == "Before"
    # Bypass the identity map to model a previously loaded, stale object graph.
    db_session.connection().execute(update(Activity).where(Activity.id == activity_id).values(
        title="After", category=ActivityCategory.TRANSPORT, start_time=time(9, 15),
        end_time=time(10, 30), notes="Platform 2", cost_minor=0,
    ))
    statements: list[str] = []

    def capture(conn: Connection, cursor: Any, statement: str, parameters: Any,
                context: Any, executemany: bool) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", capture)
    try:
        loaded = get_itinerary(db_session, owner_id, trip_id)
        assert loaded is trip
        assert len(statements) == 1
        db_session.expunge_all()
        result = ItineraryOutput.model_validate(loaded).model_dump(mode="json")
        assert len(statements) == 1
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    item = result["days"][0]["activities"][0]
    assert (item["id"], item["title"], item["category"]) == (activity_id, "After", "transport")
    assert (item["start_time"], item["end_time"], item["notes"], item["cost_minor"]) == (
        "09:15:00", "10:30:00", "Platform 2", 0,
    )
    assert result["days"][1]["activities"] == []


def test_aggregate_reflects_reorder_move_delete_and_failed_mutation(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]],
) -> None:
    owner = users[0]
    trip = create_trip(client, owner)
    first, second, _ = [day["id"] for day in aggregate(client, trip, owner)["days"]]
    a = add_activity(client, trip, first, owner, "A")
    b = add_activity(client, trip, first, owner, "B")
    c = add_activity(client, trip, second, owner, "C")
    assert client.put(f"{trip}/days/{first}/activities/order", headers=owner,
                      json={"activity_ids": [b, a]}).status_code == 200
    assert client.patch(f"{trip}/activities/{a}", headers=owner,
                        json={"day_id": second, "position": 0, "title": "Moved"}).status_code == 200
    assert client.delete(f"{trip}/activities/{c}", headers=owner).status_code == 204
    before = aggregate(client, trip, owner)["days"]
    assert [[(item["id"], item["title"], item["position"]) for item in day["activities"]]
            for day in before] == [[(b, "B", 0)], [(a, "Moved", 0)], []]
    assert client.patch(f"{trip}/activities/{b}", headers=owner,
                        json={"day_id": second, "position": 9}).status_code == 422
    assert aggregate(client, trip, owner)["days"] == before