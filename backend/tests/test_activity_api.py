"""Activity API integration tests, including isolation and transaction failures."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import Session
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users


@pytest.fixture
def setup_trip(client: TestClient, users: tuple[dict[str, str], dict[str, str]],
               ) -> tuple[str, list[int]]:
    response = client.post(URL, headers=users[0], json=TRIP)
    assert response.status_code == 201
    trip = f"{URL}/{response.json()['id']}"
    days = client.get(f"{trip}/days", headers=users[0])
    assert days.status_code == 200
    return trip, [day["id"] for day in days.json()]


def add(client: TestClient, trip: str, day: int, headers: dict[str, str], title: str) -> int:
    response = client.post(f"{trip}/days/{day}/activities", headers=headers,
                           json={"title": title, "category": "food"})
    assert response.status_code == 201
    return int(response.json()["id"])


def listing(client: TestClient, trip: str, day: int,
            headers: dict[str, str]) -> list[dict[str, Any]]:
    response = client.get(f"{trip}/days/{day}/activities", headers=headers)
    assert response.status_code == 200
    return list(response.json())


def assert_order(items: list[dict[str, Any]], ids: list[int]) -> None:
    assert [item["id"] for item in items] == ids
    assert [item["position"] for item in items] == list(range(len(ids)))


def test_crud_reorder_move_and_compaction(client: TestClient, setup_trip: tuple[str, list[int]],
                                          users: tuple[dict[str, str], dict[str, str]]) -> None:
    trip, (first, second, _) = setup_trip
    owner = users[0]
    a, b, c = [add(client, trip, first, owner, title) for title in ("A", "B", "C")]
    d = add(client, trip, second, owner, "D")
    assert_order(listing(client, trip, first, owner), [a, b, c])
    ordered = client.put(f"{trip}/days/{first}/activities/order", headers=owner,
                         json={"activity_ids": [c, a, b]})
    assert ordered.status_code == 200
    assert_order(ordered.json(), [c, a, b])
    moved = client.patch(f"{trip}/activities/{a}", headers=owner,
                         json={"day_id": second, "position": 0, "title": "Moved"})
    assert moved.status_code == 200 and moved.json()["day_id"] == second
    assert client.get(f"{trip}/activities/{a}", headers=owner).json()["title"] == "Moved"
    assert_order(listing(client, trip, first, owner), [c, b])
    assert_order(listing(client, trip, second, owner), [a, d])
    assert client.patch(f"{trip}/activities/{a}", headers=owner,
                        json={"position": 1}).status_code == 200
    assert_order(listing(client, trip, second, owner), [d, a])
    assert client.delete(f"{trip}/activities/{d}", headers=owner).status_code == 204
    assert_order(listing(client, trip, second, owner), [a])
    assert client.get(f"{trip}/activities/{d}", headers=owner).status_code == 404
    assert client.patch(f"{trip}/activities/{b}", headers=owner,
                        json={"day_id": second}).status_code == 200
    assert_order(listing(client, trip, second, owner), [a, b])


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/days", None), ("GET", "/days/1/activities", None),
    ("POST", "/days/1/activities", {"title": "A", "category": "food"}),
    ("PUT", "/days/1/activities/order", {"activity_ids": []}),
    ("GET", "/activities/1", None), ("PATCH", "/activities/1", {"title": "A"}),
    ("DELETE", "/activities/1", None),
])
def test_authentication_required(client: TestClient, method: str, path: str, body: Any) -> None:
    assert client.request(method, f"{URL}/1{path}", json=body).status_code == 401


def test_owner_and_trip_isolation(client: TestClient, setup_trip: tuple[str, list[int]],
                                  users: tuple[dict[str, str], dict[str, str]]) -> None:
    trip, (day, _, _) = setup_trip
    owner, other = users
    activity = add(client, trip, day, owner, "Private")
    other_trip = f"{URL}/{client.post(URL, headers=other, json=TRIP).json()['id']}"
    other_day = client.get(f"{other_trip}/days", headers=other).json()[0]["id"]
    requests = [
        ("GET", f"{trip}/days", None), ("GET", f"{trip}/days/{day}/activities", None),
        ("POST", f"{trip}/days/{day}/activities", {"title": "X", "category": "food"}),
        ("PUT", f"{trip}/days/{day}/activities/order", {"activity_ids": [activity]}),
        ("GET", f"{trip}/activities/{activity}", None),
        ("PATCH", f"{trip}/activities/{activity}", {"title": "X"}),
        ("DELETE", f"{trip}/activities/{activity}", None),
        ("GET", f"{other_trip}/activities/{activity}", None),
        ("POST", f"{other_trip}/days/{day}/activities", {"title": "X", "category": "food"}),
    ]
    for method, path, body in requests:
        assert client.request(method, path, headers=other, json=body).status_code == 404
    assert client.patch(f"{trip}/activities/{activity}", headers=owner,
                        json={"day_id": other_day}).status_code == 404
    assert_order(listing(client, trip, day, owner), [activity])


@pytest.mark.parametrize("payload", [
    {"title": "", "category": "food"}, {"title": "X", "category": "bad"},
    {"title": "X", "category": "food", "cost_minor": -1},
    {"title": "X", "category": "food", "cost_minor": 1.5},
    {"title": "X", "category": "food", "start_time": "12:00", "end_time": "11:00"},
    {"title": "X", "category": "food", "start_time": "12:00:00Z"},
    {"title": "X", "category": "food", "position": 0},
])
def test_create_validation(client: TestClient, setup_trip: tuple[str, list[int]],
                           users: tuple[dict[str, str], dict[str, str]],
                           payload: dict[str, Any]) -> None:
    trip, days = setup_trip
    response = client.post(f"{trip}/days/{days[0]}/activities", headers=users[0], json=payload)
    assert response.status_code == 422
    assert listing(client, trip, days[0], users[0]) == []


def test_invalid_updates_and_reorders_are_atomic(
    client: TestClient, setup_trip: tuple[str, list[int]],
    users: tuple[dict[str, str], dict[str, str]],
) -> None:
    trip, (day, other_day, _) = setup_trip
    owner = users[0]
    a = add(client, trip, day, owner, "A")
    b = add(client, trip, day, owner, "B")
    c = add(client, trip, other_day, owner, "C")
    for ids in ([a], [a, a], [a, c], [a, b, 999999]):
        assert client.put(f"{trip}/days/{day}/activities/order", headers=owner,
                          json={"activity_ids": ids}).status_code == 422
        assert_order(listing(client, trip, day, owner), [a, b])
    for data in ({"day_id": other_day, "position": 2}, {"position": -1},
                 {"title": None}, {"start_time": "12:00", "end_time": "11:00"}):
        assert client.patch(f"{trip}/activities/{a}", headers=owner, json=data).status_code == 422
    assert_order(listing(client, trip, day, owner), [a, b])
    assert_order(listing(client, trip, other_day, owner), [c])
    assert client.patch(f"{trip}/activities/{a}", headers=owner,
                        json={"start_time": "12:00"}).status_code == 200
    assert client.patch(f"{trip}/activities/{a}", headers=owner,
                        json={"end_time": "11:00"}).status_code == 422


@pytest.mark.parametrize("operation", ["reorder", "move"])
def test_database_failure_rolls_back_all_changes(client: TestClient, db_session: Session,
        setup_trip: tuple[str, list[int]], users: tuple[dict[str, str], dict[str, str]],
        operation: str) -> None:
    trip, (day, other_day, _) = setup_trip
    owner = users[0]
    a = add(client, trip, day, owner, "A")
    b = add(client, trip, day, owner, "B")
    c = add(client, trip, other_day, owner, "C")

    def fail_after_flush(session: Session) -> None:
        session.flush()
        raise RuntimeError("injected failure after writes")

    event.listen(db_session, "before_commit", fail_after_flush)
    try:
        with pytest.raises(RuntimeError, match="injected failure"):
            if operation == "reorder":
                client.put(f"{trip}/days/{day}/activities/order", headers=owner,
                           json={"activity_ids": [b, a]})
            else:
                client.patch(f"{trip}/activities/{a}", headers=owner,
                             json={"day_id": other_day, "position": 0})
    finally:
        event.remove(db_session, "before_commit", fail_after_flush)
    assert_order(listing(client, trip, day, owner), [a, b])
    assert_order(listing(client, trip, other_day, owner), [c])