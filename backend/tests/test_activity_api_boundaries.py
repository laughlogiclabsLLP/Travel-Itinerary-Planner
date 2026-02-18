"""Additional activity validation, ordering, and rollback regression tests."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import Session
from test_activity_api import add, assert_order, listing
from test_activity_api import setup_trip as setup_trip
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users


@pytest.mark.parametrize("field,value", [
    ("position", True), ("position", "0"), ("day_id", 0), ("day_id", True),
    ("category", None), ("day_id", None), ("position", None),
    ("cost_minor", True), ("cost_minor", "0"),
])
def test_invalid_patch_field_preserves_activity(
    client: TestClient, setup_trip: tuple[str, list[int]],
    users: tuple[dict[str, str], dict[str, str]], field: str, value: Any,
) -> None:
    trip, (day, _, _) = setup_trip
    owner = users[0]
    activity = add(client, trip, day, owner, "Original")
    before = listing(client, trip, day, owner)
    response = client.patch(f"{trip}/activities/{activity}", headers=owner,
                            json={field: value, "title": "Changed"})
    assert response.status_code == 422
    assert listing(client, trip, day, owner) == before


def test_equal_times_and_nullable_fields_on_patch(
    client: TestClient, setup_trip: tuple[str, list[int]],
    users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip, (day, _, _) = setup_trip
    owner = users[0]
    response = client.post(f"{trip}/days/{day}/activities", headers=owner, json={
        "title": "Timed", "category": "food", "start_time": "12:00",
        "end_time": "12:00", "notes": "note", "cost_minor": 0,
    })
    assert response.status_code == 201
    activity = response.json()["id"]
    # A partial update must be validated against the stored end time.
    response = client.patch(f"{trip}/activities/{activity}", headers=owner,
                            json={"start_time": "12:01", "notes": "changed"})
    assert response.status_code == 422
    unchanged = client.get(f"{trip}/activities/{activity}", headers=owner).json()
    assert unchanged["start_time"] == "12:00:00"
    assert unchanged["notes"] == "note"
    response = client.patch(f"{trip}/activities/{activity}", headers=owner, json={
        "start_time": None, "end_time": None, "notes": None, "cost_minor": None,
    })
    assert response.status_code == 200
    assert all(response.json()[field] is None for field in
               ("start_time", "end_time", "notes", "cost_minor"))


def test_empty_reorder_and_position_boundaries(
    client: TestClient, setup_trip: tuple[str, list[int]],
    users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip, (day, destination, _) = setup_trip
    owner = users[0]
    response = client.put(f"{trip}/days/{destination}/activities/order", headers=owner,
                          json={"activity_ids": []})
    assert response.status_code == 200 and response.json() == []
    a = add(client, trip, day, owner, "A")
    b = add(client, trip, day, owner, "B")
    c = add(client, trip, destination, owner, "C")
    # Same-day maximum is measured after removing the moving activity.
    response = client.patch(f"{trip}/activities/{a}", headers=owner, json={"position": 2})
    assert response.status_code == 422
    assert_order(listing(client, trip, day, owner), [a, b])
    response = client.patch(f"{trip}/activities/{a}", headers=owner,
                            json={"day_id": destination, "position": 1})
    assert response.status_code == 200
    assert_order(listing(client, trip, day, owner), [b])
    assert_order(listing(client, trip, destination, owner), [c, a])


@pytest.mark.parametrize("operation", ["create", "delete"])
def test_create_delete_failure_after_flush_rolls_back(
    client: TestClient, db_session: Session, setup_trip: tuple[str, list[int]],
    users: tuple[dict[str, str], dict[str, str]], operation: str,
) -> None:
    trip, (day, _, _) = setup_trip
    owner = users[0]
    a = add(client, trip, day, owner, "A")
    b = add(client, trip, day, owner, "B")
    before = listing(client, trip, day, owner)

    def fail_after_flush(session: Session) -> None:
        session.flush()
        raise RuntimeError("injected failure after flush")

    event.listen(db_session, "before_commit", fail_after_flush)
    try:
        with pytest.raises(RuntimeError, match="injected failure after flush"):
            if operation == "create":
                client.post(f"{trip}/days/{day}/activities", headers=owner,
                            json={"title": "C", "category": "food"})
            else:
                client.delete(f"{trip}/activities/{a}", headers=owner)
    finally:
        event.remove(db_session, "before_commit", fail_after_flush)
    assert listing(client, trip, day, owner) == before
    assert_order(listing(client, trip, day, owner), [a, b])