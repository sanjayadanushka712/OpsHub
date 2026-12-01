import pytest
from fastapi.testclient import TestClient

from app.main import app, get_services


@pytest.fixture
def client():
    """Give each API test its own in-memory service store."""
    store: list[dict[str, str]] = []
    app.dependency_overrides[get_services] = lambda: store
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to OpsHub!"}


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_docs_are_available(client):
    schema = client.get("/openapi.json")

    assert client.get("/docs").status_code == 200
    assert schema.status_code == 200
    assert "/health" in schema.json()["paths"]
    assert "/services" in schema.json()["paths"]


def test_create_service_returns_201_with_location(client):
    response = client.post(
        "/services",
        json={"name": "api", "url": "https://api.example.com"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "name": "api",
        "url": "https://api.example.com",
        "status": "unknown",
    }
    assert response.headers["location"].endswith("/services/api")


def test_create_service_trims_whitespace(client):
    response = client.post(
        "/services",
        json={"name": "  api  ", "url": "  https://api.example.com  "},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "api"
    assert response.json()["url"] == "https://api.example.com"
    assert client.get("/services/api").status_code == 200


def test_create_service_rejects_duplicate_with_409(client):
    payload = {"name": "api", "url": "https://api.example.com"}
    assert client.post("/services", json=payload).status_code == 201

    response = client.post(
        "/services", json={**payload, "url": "https://other.example.com"}
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Service already exists"}


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   ", "url": "https://api.example.com"},
        {"name": "api", "url": "not-a-url"},
    ],
)
def test_create_service_rejects_invalid_payload_with_400(client, payload):
    response = client.post("/services", json=payload)

    assert response.status_code == 400


def test_malformed_json_returns_422(client):
    response = client.post(
        "/services",
        content='{"name": "api", "url": }',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_list_services(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})
    client.post("/services", json={"name": "web", "url": "https://web.example.com"})

    response = client.get("/services")

    assert response.status_code == 200
    assert [service["name"] for service in response.json()] == ["api", "web"]


def test_trailing_slash_redirects(client):
    response = client.get("/services/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"].endswith("/services")


def test_get_service(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.get("/services/api")

    assert response.status_code == 200
    assert response.json()["status"] == "unknown"


def test_get_missing_service_returns_404(client):
    response = client.get("/services/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found"}


def test_get_service_trims_whitespace_in_path(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.get("/services/%20api%20")

    assert response.status_code == 200
    assert response.json()["name"] == "api"


def test_update_service(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.put(
        "/services/api", json={"url": "https://new-api.example.com"}
    )

    assert response.status_code == 200
    assert response.json()["url"] == "https://new-api.example.com"


def test_update_service_only_changes_url(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})
    client.post("/services", json={"name": "web", "url": "https://web.example.com"})
    client.patch("/services/api/status", json={"status": "active"})

    response = client.put(
        "/services/api", json={"url": "https://new-api.example.com"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "active"
    assert client.get("/services/web").json()["url"] == "https://web.example.com"


def test_update_service_rejects_invalid_url(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.put("/services/api", json={"url": "not-a-url"})

    assert response.status_code == 400
    assert client.get("/services/api").json()["url"] == "https://api.example.com"


def test_update_missing_service_returns_404_even_with_invalid_url(client):
    response = client.put("/services/missing", json={"url": "not-a-url"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found"}


@pytest.mark.parametrize("status_value", ["active", "offline", "unknown"])
def test_update_service_status(client, status_value):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.patch(
        "/services/api/status", json={"status": status_value}
    )

    assert response.status_code == 200
    assert response.json()["status"] == status_value


def test_update_service_status_rejects_unknown_status(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.patch("/services/api/status", json={"status": "maintenance"})

    assert response.status_code == 422


def test_status_update_only_affects_target_service(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})
    client.post("/services", json={"name": "web", "url": "https://web.example.com"})

    response = client.patch("/services/api/status", json={"status": "offline"})

    assert response.status_code == 200
    assert client.get("/services/api").json()["status"] == "offline"
    assert client.get("/services/web").json()["status"] == "unknown"


def test_patch_missing_service_returns_404(client):
    response = client.patch(
        "/services/missing/status", json={"status": "active"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found"}


def test_delete_service_returns_204_with_empty_body(client):
    client.post("/services", json={"name": "api", "url": "https://api.example.com"})

    response = client.delete("/services/api")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/services").json() == []


def test_delete_missing_service_returns_404(client):
    response = client.delete("/services/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found"}


def test_api_tests_do_not_share_state():
    first_store: list[dict[str, str]] = []
    second_store: list[dict[str, str]] = []

    app.dependency_overrides[get_services] = lambda: first_store
    with TestClient(app) as first_client:
        first_client.post(
            "/services", json={"name": "api", "url": "https://api.example.com"}
        )

    app.dependency_overrides[get_services] = lambda: second_store
    with TestClient(app) as second_client:
        assert second_client.get("/services").json() == []

    app.dependency_overrides.clear()
