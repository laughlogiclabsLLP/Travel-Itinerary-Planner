"""Exercise activity mutations using independent SQLite connections and requests."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session
from trip_api_helpers import SECRET, TRIP, URL
from trip_api_helpers import auth_settings as auth_settings

from app.db.base import Base
from app.db.session import _enable_sqlite_foreign_keys, get_session
from app.main import create_app
from app.models import User
from app.services import activities
from app.services.authentication import access_token


@pytest.fixture
def concurrent_api(tmp_path: Path) -> Iterator[tuple[TestClient, Engine, dict[str, str],
                                                      dict[str, str], str, list[int]]]:
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'concurrency.db').as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 5},
    )
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        owner = User(email="owner@example.test", display_name="Owner")
        other = User(email="other@example.test", display_name="Other")
        session.add_all([owner, other])
        session.commit()
        headers = {"Authorization": f"Bearer {access_token(owner.id, SECRET)}"}
        other_headers = {"Authorization": f"Bearer {access_token(other.id, SECRET)}"}

    app = create_app()

    def request_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = request_session
    try:
        with TestClient(app) as client:
            response = client.post(URL, headers=headers, json=TRIP)
            assert response.status_code == 201
            trip = f"{URL}/{response.json()['id']}"
            days = client.get(f"{trip}/days", headers=headers)
            assert days.status_code == 200
            yield client, engine, headers, other_headers, trip, [d["id"] for d in days.json()]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def add(client: TestClient, trip: str, day: int, headers: dict[str, str], title: str) -> int:
    response = client.post(f"{trip}/days/{day}/activities", headers=headers,
                           json={"title": title, "category": "food"})
    assert response.status_code == 201
    return int(response.json()["id"])


def assert_day(client: TestClient, trip: str, day: int, headers: dict[str, str],
               ids: list[int]) -> None:
    response = client.get(f"{trip}/days/{day}/activities", headers=headers)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ids
    assert [item["position"] for item in response.json()] == list(range(len(ids)))


@pytest.mark.parametrize(
    "scenario", ["create", "reorder", "reorders", "move", "delete", "rollback"]
)
def test_serialized_mutations(
    concurrent_api: tuple[TestClient, Engine, dict[str, str], dict[str, str], str, list[int]],
    scenario: str,
) -> None:
    client, engine, owner, other, trip, (day, target, third) = concurrent_api
    a = add(client, trip, day, owner, "A")
    b = add(client, trip, day, owner, "B")
    locked, second_attempt, second_acquired, release = (Event() for _ in range(4))
    guard = Lock()
    calls = 0
    connections: list[Any] = []
    statements: list[str] = []

    def before_cursor(conn: Connection, cursor: Any, statement: str, parameters: Any,
                      context: Any, executemany: bool) -> None:
        nonlocal calls
        if statement.lstrip().upper().startswith("UPDATE TRIPS SET"):
            with guard:
                calls += 1
                number = calls
                connections.append(conn.connection.driver_connection)
                statements.append(statement)
            context._activity_test_number = number
            if number == 2:
                second_attempt.set()

    def after_cursor(conn: Connection, cursor: Any, statement: str, parameters: Any,
                     context: Any, executemany: bool) -> None:
        number = getattr(context, "_activity_test_number", 0)
        if number == 1:
            conn.info["activity_test_first"] = True
            locked.set()
            if not release.wait(5):
                raise TimeoutError("first mutation was not released")
        elif number == 2:
            second_acquired.set()

    def fail_commit(session: Session) -> None:
        if scenario == "rollback" and session.connection().info.pop("activity_test_first", False):
            session.flush()
            raise RuntimeError("injected failure after flush")

    event.listen(engine, "before_cursor_execute", before_cursor)
    event.listen(engine, "after_cursor_execute", after_cursor)
    event.listen(Session, "before_commit", fail_commit)
    create_path = f"{trip}/days/{day}/activities"
    move_path = f"{trip}/activities/{a}"
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            if scenario in ("create", "reorder", "rollback"):
                first = pool.submit(client.post, create_path, headers=owner,
                                    json={"title": "C", "category": "food"})
            elif scenario == "reorders":
                first = pool.submit(client.put, f"{create_path}/order", headers=owner,
                                    json={"activity_ids": [b, a]})
            elif scenario == "delete":
                first = pool.submit(client.delete, move_path, headers=owner)
            else:
                first = pool.submit(client.patch, move_path, headers=owner,
                                    json={"day_id": target})
            try:
                assert locked.wait(5), "first request did not acquire the SQLite write lock"
                if scenario == "reorder":
                    second = pool.submit(client.put, f"{create_path}/order", headers=owner,
                                         json={"activity_ids": [b, a]})
                elif scenario == "reorders":
                    second = pool.submit(client.put, f"{create_path}/order", headers=owner,
                                         json={"activity_ids": [a, b]})
                elif scenario == "move":
                    second = pool.submit(client.patch, move_path, headers=owner,
                                         json={"day_id": third})
                else:
                    second = pool.submit(client.post, create_path, headers=owner,
                                         json={"title": "D", "category": "food"})
                assert second_attempt.wait(5), "second request did not attempt the lock"
                assert not second_acquired.wait(0.2), "second writer did not wait for the lock"
            finally:
                release.set()
            if scenario == "rollback":
                with pytest.raises(RuntimeError, match="injected failure"):
                    first.result(timeout=10)
            else:
                assert first.result(timeout=10).status_code in (200, 201, 204)
            result = second.result(timeout=10)
            assert second_acquired.is_set()
            assert connections[0] is not connections[1]
            assert all("trips.owner_id" in statement for statement in statements[:2])
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor)
        event.remove(engine, "after_cursor_execute", after_cursor)
        event.remove(Session, "before_commit", fail_commit)

    if scenario == "reorder":
        assert result.status_code == 422  # The first create invalidated the submitted permutation.
        items = client.get(create_path, headers=owner).json()
        assert_day(client, trip, day, owner, [a, b, items[2]["id"]])
    elif scenario == "move":
        assert result.status_code == 200
        assert_day(client, trip, day, owner, [b])
        assert_day(client, trip, target, owner, [])
        assert_day(client, trip, third, owner, [a])
    elif scenario == "reorders":
        assert result.status_code == 200
        assert_day(client, trip, day, owner, [a, b])
    elif scenario == "delete":
        assert result.status_code == 201
        assert_day(client, trip, day, owner, [b, result.json()["id"]])
    else:
        assert result.status_code == 201
        expected = [a, b, result.json()["id"]] if scenario == "rollback" else [
            a, b, first.result().json()["id"], result.json()["id"]
        ]
        assert_day(client, trip, day, owner, expected)
    assert client.patch(move_path, headers=other, json={"day_id": target}).status_code == 404
    assert client.get(move_path, headers=other).status_code == 404


@pytest.mark.parametrize("scenario", ["create", "move", "reorder"])
def test_response_survives_delete_after_commit(
    concurrent_api: tuple[TestClient, Engine, dict[str, str], dict[str, str], str, list[int]],
    monkeypatch: pytest.MonkeyPatch,
    scenario: str,
) -> None:
    client, _, owner, _, trip, (day, target, _) = concurrent_api
    a = add(client, trip, day, owner, "A")
    committed, release = Event(), Event()
    guard = Lock()
    original_commit = activities.commit
    calls = 0

    def pause_after_commit(session: Session) -> None:
        nonlocal calls
        with guard:
            calls += 1
            first = calls == 1
        original_commit(session)
        if first:
            committed.set()
            if not release.wait(5):
                raise TimeoutError("first response was not released")

    monkeypatch.setattr(activities, "commit", pause_after_commit)
    path = f"{trip}/days/{day}/activities"
    with ThreadPoolExecutor(max_workers=1) as pool:
        if scenario == "create":
            first = pool.submit(client.post, path, headers=owner,
                                json={"title": "B", "category": "food"})
        elif scenario == "move":
            first = pool.submit(client.patch, f"{trip}/activities/{a}", headers=owner,
                                json={"day_id": target})
        else:
            first = pool.submit(client.put, f"{path}/order", headers=owner,
                                json={"activity_ids": [a]})
        try:
            assert committed.wait(5)
            deleted = (
                client.get(path, headers=owner).json()[-1]["id"] if scenario == "create" else a
            )
            assert client.delete(f"{trip}/activities/{deleted}", headers=owner).status_code == 204
        finally:
            release.set()
        response = first.result(timeout=10)
    assert response.status_code == (201 if scenario == "create" else 200)
    payload = response.json()
    if scenario == "reorder":
        assert [item["id"] for item in payload] == [deleted]
    else:
        assert payload["id"] == deleted