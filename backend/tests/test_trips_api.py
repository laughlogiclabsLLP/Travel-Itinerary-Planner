"""Trip CRUD, authentication, and cross-account isolation coverage."""

import pytest
from fastapi.testclient import TestClient
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users


def test_crud_and_ownership(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]]
) -> None:
    owner, other = users
    response = client.post(URL, headers=owner, json=TRIP)
    assert response.status_code == 201
    trip = response.json()
    trip_url = f"{URL}/{trip['id']}"
    assert trip["status"] == "draft" and trip["cover_url"] is None
    assert client.get(trip_url, headers=owner).json() == trip
    assert client.get(URL, headers=other).json()["total"] == 0
    assert client.get(trip_url, headers=other).status_code == 404
    assert client.patch(trip_url, headers=other, json={"title": "Stolen"}).status_code == 404
    assert client.delete(trip_url, headers=other).status_code == 404
    assert client.get(trip_url, headers=owner).json() == trip
    reassigned = client.patch(trip_url, headers=owner, json={"owner_id": trip["owner_id"] + 1})
    assert reassigned.status_code == 422
    updated = client.patch(
        trip_url, headers=owner, json={"title": "Rome", "cover_url": "https://example.test/a"}
    )
    assert updated.status_code == 200 and updated.json()["title"] == "Rome"
    cleared = client.patch(trip_url, headers=owner, json={"cover_url": None})
    assert cleared.json()["cover_url"] is None
    deleted = client.delete(trip_url, headers=owner)
    assert deleted.status_code == 204 and not deleted.content
    assert client.get(trip_url, headers=owner).status_code == 404
    assert client.patch(trip_url, headers=owner, json={"title": "Missing"}).status_code == 404
    assert client.delete(trip_url, headers=owner).status_code == 404


@pytest.mark.parametrize("method,path", [("get", ""), ("post", ""), ("get", "/1"),
                                      ("patch", "/1"), ("delete", "/1")])
def test_auth_required(client: TestClient, method: str, path: str) -> None:
    body = TRIP if method in {"post", "patch"} else None
    response = client.request(method, URL + path, json=body)
    assert response.status_code == 401
