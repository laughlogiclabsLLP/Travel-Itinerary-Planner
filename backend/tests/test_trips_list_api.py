"""Trip list filtering, sorting, and pagination coverage."""

from fastapi.testclient import TestClient
from trip_api_helpers import TRIP, URL
from trip_api_helpers import auth_settings as auth_settings
from trip_api_helpers import users as users


def test_list_filter_sort_and_pagination(
    client: TestClient, users: tuple[dict[str, str], dict[str, str]]
) -> None:
    owner, other = users
    for title, day, status in [("B", "02", "draft"), ("A", "01", "draft"),
                               ("C", "03", "planned"), ("D", "01", "draft")]:
        data = {**TRIP, "title": title, "start_date": f"2027-05-{day}", "status": status}
        assert client.post(URL, headers=owner, json=data).status_code == 201
    assert client.post(URL, headers=other, json=TRIP).status_code == 201
    page = client.get(
        URL, headers=owner,
        params={"status": "draft", "sort": "title", "order": "desc", "limit": 2, "offset": 1},
    ).json()
    assert page["total"] == 3 and page["limit"] == 2 and page["offset"] == 1
    assert [item["title"] for item in page["items"]] == ["B", "A"]
    default = client.get(URL, headers=owner).json()
    assert [item["title"] for item in default["items"]] == ["A", "D", "B", "C"]
    assert client.get(URL, headers=owner, params={"offset": 99}).json()["items"] == []
    assert client.get(URL, headers=owner, params={"status": "missing"}).json()["total"] == 0
    for sort in ("end_date", "created_at"):
        assert client.get(URL, headers=owner, params={"sort": sort}).status_code == 200