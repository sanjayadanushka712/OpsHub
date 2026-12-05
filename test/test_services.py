import pytest

from app.services import (
    delete_service,
    get_all_services,
    get_service,
    register_service,
    update_service,
    update_service_status,
    validate_service,
)


@pytest.fixture
def populated_services(services):
  register_service("api", "https://api.example.com")
  register_service("web", "https://web.example.com")
  return services


# --- validate_service ---


@pytest.mark.parametrize("name", ["", "   ", None, 123])
def test_validate_service_rejects_invalid_name(name):
  with pytest.raises(ValueError, match="Invalid service name"):
    validate_service(name, "https://api.example.com")


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        None,
        123,
        "ftp://api.example.com",
        "https://",
        "api.example.com",
        "http://",
    ],
)
def test_validate_service_rejects_invalid_url(url):
  with pytest.raises(ValueError, match="Invalid service URL"):
    validate_service("api", url)


@pytest.mark.parametrize(
    "url",
    [
        "http://api.example.com",
        "https://api.example.com/path",
        "  https://api.example.com  ",
    ],
)
def test_validate_service_accepts_valid_url(url):
  validate_service("api", url)


# --- register_service ---


def test_register_service_adds_service_with_unknown_status(services):
  service = register_service("api", "https://api.example.com")

  assert service == {
      "name": "api",
      "url": "https://api.example.com",
      "status": "unknown",
  }
  assert services == [service]


def test_register_service_strips_whitespace(services):
  service = register_service("  api  ", "  https://api.example.com  ")

  assert service["name"] == "api"
  assert service["url"] == "https://api.example.com"
  assert get_service("api") == service


def test_register_service_accepts_http_url(services):
  service = register_service("web", "http://localhost:8080")

  assert service["url"] == "http://localhost:8080"
  assert get_service("web") == service


def test_register_service_rejects_duplicate_name(services):
  register_service("api", "https://api.example.com")

  with pytest.raises(ValueError, match="Service already exists"):
    register_service("api", "https://other.example.com")

  assert len(services) == 1


def test_register_service_rejects_duplicate_name_with_whitespace(services):
  register_service("api", "https://api.example.com")

  with pytest.raises(ValueError, match="Service already exists"):
    register_service("  api  ", "https://other.example.com")


# --- get_service & get_all_services ---


def test_get_service_returns_service_when_found(populated_services):
  service = get_service("api")

  assert service is not None
  assert service["name"] == "api"


def test_get_service_returns_none_when_not_found(services):
  assert get_service("missing") is None


@pytest.mark.parametrize("invalid_name", [None, 123])
def test_get_service_returns_none_for_non_string_name(
    populated_services, invalid_name
):
  assert get_service(invalid_name) is None


def test_get_all_services_returns_registered_services(populated_services):
  all_services = get_all_services()

  assert len(all_services) == 2
  assert [s["name"] for s in all_services] == ["api", "web"]


def test_get_all_services_returns_empty_list_when_none_registered(services):
  assert get_all_services() == []


# --- update_service_status ---


@pytest.mark.parametrize("status", ["unknown", "active", "offline"])
def test_update_service_status_updates_service_status(
    populated_services, status
):
  updated = update_service_status("api", status)

  assert updated["status"] == status
  assert get_service("api")["status"] == status # pyright: ignore[reportOptionalSubscript]
  assert get_service("web")["status"] == "unknown" # pyright: ignore[reportOptionalSubscript]


def test_update_service_status_rejects_invalid_status(populated_services):
  with pytest.raises(ValueError, match="Invalid service status"):
    update_service_status("api", "maintenance")


def test_update_service_status_raises_when_service_not_found(services):
  with pytest.raises(ValueError, match="Service not found"):
    update_service_status("missing", "active")


# --- update_service ---


def test_update_service_updates_url(populated_services):
  updated = update_service(
      "api", "  https://new-api.example.com  "
  )

  assert updated["url"] == "https://new-api.example.com"
  assert (
      get_service("api")["url"] # pyright: ignore[reportOptionalSubscript]
      == "https://new-api.example.com"
  )
  assert get_service("web")["url"] == "https://web.example.com" # pyright: ignore[reportOptionalSubscript]


def test_update_service_validates_new_url(populated_services):
  with pytest.raises(ValueError, match="Invalid service URL"):
    update_service("api", "invalid-url")

  assert get_service("api")["url"] == "https://api.example.com" # pyright: ignore[reportOptionalSubscript]


def test_update_service_raises_when_service_not_found(services):
  with pytest.raises(ValueError, match="Service not found"):
    update_service("missing", "https://api.example.com")


# --- delete_service ---


def test_delete_service_removes_service_from_services(populated_services):
  deleted = delete_service("api")

  assert deleted["name"] == "api"
  assert get_service("api") is None
  assert get_service("web") is not None
  assert len(populated_services) == 1


def test_delete_service_raises_when_service_not_found(services):
  with pytest.raises(ValueError, match="Service not found"):
    delete_service("missing")
