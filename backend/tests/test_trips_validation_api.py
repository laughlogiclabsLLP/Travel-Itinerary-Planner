"""Trip validation and edge-case coverage."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1},
                                  {"sort": "owner_id"}, {"order": "sideways"}, {"status": ""}])
def test_invalid_query(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]], params: dict[str, Any]
) -> None:
    assert client.get(URL, headers=users[0], params=params).status_code == 422


@pytest.mark.parametrize("changes", [{"start_date": "2027-05-04"}, {"end_date": "2027-04-30"},
                                   {"currency": "euro"}, {"title": ""}, {"status": None},
                                   {"start_date": None}, {"owner_id": 1}, {"unknown": 1}])
def test_invalid_create_and_patch(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]], changes: dict[str, Any]
) -> None:
    headers = users[0]
    error = {"error": {"code": "VALIDATION_ERROR", "message": "Invalid request"}}
    create = client.post(URL, headers=headers, json={**TRIP, **changes})
    assert create.status_code == 422
    assert create.json() == error
    original = client.post(URL, headers=headers, json=TRIP).json()
    trip_url = f"{URL}/{original['id']}"
    patch = client.patch(trip_url, headers=headers, json=changes)
    assert patch.status_code == 422
    assert patch.json() == error
    assert client.get(trip_url, headers=headers).json() == original


def test_empty_patch_leaves_trip_unchanged(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]]
) -> None:
    headers = users[0]
    original = client.post(URL, headers=headers, json=TRIP).json()
    trip_url = f"{URL}/{original['id']}"
    response = client.patch(trip_url, headers=headers, json={})
    assert response.status_code == 200
    assert response.json() == original
    assert client.get(trip_url, headers=headers).json() == original


def test_patch_dates_together_and_equal_dates(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]]
) -> None:
    headers = users[0]
    original = client.post(URL, headers=headers, json={**TRIP, "end_date": TRIP["start_date"]})
    assert original.status_code == 201
    result = client.patch(f"{URL}/{original.json()['id']}", headers=headers,
                          json={"start_date": "2027-06-01", "end_date": "2027-06-01"})
    assert result.status_code == 200 and result.json()["end_date"] == "2027-06-01"