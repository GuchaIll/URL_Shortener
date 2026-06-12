"""API integration tests aligned with the architecture and schema docs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api import app, get_store
from app.store.memory import MemoryStore


@pytest.fixture
def client() -> TestClient:
    store = MemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_shorten_creates_short_url_with_initial_hit_count(client: TestClient) -> None:
    response = client.post("/shorten", json={"url": "https://example.com/articles/a"})

    assert response.status_code == 201
    assert response.json() == {
        "code": "1",
        "short_url": "http://testserver/1",
        "long_url": "https://example.com/articles/a",
        "hit_count": 0,
        "created_at": response.json()["created_at"],
        "last_accessed_at": None,
    }


def test_shorten_is_idempotent_for_the_same_long_url(client: TestClient) -> None:
    created = client.post("/shorten", json={"url": "https://example.com/x"})
    reused = client.post("/shorten", json={"url": "https://example.com/x"})

    assert created.status_code == 201
    assert reused.status_code == 200
    assert created.json()["code"] == reused.json()["code"]
    assert reused.json()["hit_count"] == 0


def test_redirect_increments_hit_count(client: TestClient) -> None:
    create_response = client.post("/shorten", json={"url": "https://example.com/a"})
    code = create_response.json()["code"]

    redirect_response = client.get(f"/{code}", follow_redirects=False)
    stats_response = client.get(f"/urls/{code}")

    assert redirect_response.status_code == 302
    assert redirect_response.headers["location"] == "https://example.com/a"
    assert stats_response.status_code == 200
    assert stats_response.json()["hit_count"] == 1
    assert stats_response.json()["last_accessed_at"] is not None


def test_unknown_code_returns_404_for_redirect_and_stats(client: TestClient) -> None:
    assert client.get("/nope", follow_redirects=False).status_code == 404
    assert client.get("/urls/nope").status_code == 404


def test_invalid_url_is_rejected(client: TestClient) -> None:
    assert client.post("/shorten", json={"url": "not-a-url"}).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"url": ""},                       # empty string
        {"url": "   "},                    # whitespace only
        {"url": "ftp://example.com/x"},    # non-http(s) scheme
        {"url": "example.com/no-scheme"},  # missing scheme
        {},                                # missing field entirely
    ],
)
def test_malformed_urls_return_422(client: TestClient, payload: dict) -> None:
    assert client.post("/shorten", json=payload).status_code == 422


def test_surrounding_whitespace_is_trimmed_and_idempotent(client: TestClient) -> None:
    padded = client.post("/shorten", json={"url": "  https://example.com/a  "})
    clean = client.post("/shorten", json={"url": "https://example.com/a"})

    assert padded.status_code == 201
    assert padded.json()["long_url"] == "https://example.com/a"
    assert clean.status_code == 200  # recognized as the same URL
    assert padded.json()["code"] == clean.json()["code"]


def test_distinct_urls_get_sequential_codes(client: TestClient) -> None:
    codes = [
        client.post("/shorten", json={"url": f"https://example.com/{i}"}).json()["code"]
        for i in range(3)
    ]
    assert codes == ["1", "2", "3"]


def test_repeated_redirects_accumulate_hits(client: TestClient) -> None:
    code = client.post("/shorten", json={"url": "https://example.com/a"}).json()["code"]
    for _ in range(3):
        assert client.get(f"/{code}", follow_redirects=False).status_code == 302

    assert client.get(f"/urls/{code}").json()["hit_count"] == 3


def test_storage_failure_returns_detailed_500() -> None:
    """A backend error on /shorten surfaces as 500 with a message, not a stack trace."""

    class BrokenStore:
        def get_by_long_url(self, long_url: str):
            raise RuntimeError("db is locked")

        def create(self, long_url: str):
            raise RuntimeError("db is locked")

    app.dependency_overrides[get_store] = lambda: BrokenStore()
    try:
        client = TestClient(app, raise_server_exceptions=False)
        response = client.post("/shorten", json={"url": "https://example.com/a"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 500
    assert "db is locked" in response.json()["detail"]


def test_openapi_schema_loads(client: TestClient) -> None:
    assert client.get("/openapi.json").status_code == 200


def test_shorten_documents_created_and_error_responses(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()["paths"]["/shorten"]["post"]
    assert set(spec["responses"]) >= {"200", "201", "422", "500"}
