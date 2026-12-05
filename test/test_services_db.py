import pytest

from app.exceptions import (
    ServiceAlreadyExistsError,
    ServiceNotFoundError,
    ServiceValidationError,
)
from app.services import (
    delete_service,
    get_all_services,
    get_service,
    register_service,
    update_service,
    update_service_status,
)


def test_register_service_persists_public_fields(db_connection):
    created = register_service("api", "https://api.example.com")

    assert created == {
        "name": "api",
        "url": "https://api.example.com",
        "status": "unknown",
    }
    assert get_service("api") == created


def test_register_service_rejects_duplicate(db_connection):
    register_service("api", "https://api.example.com")

    with pytest.raises(ServiceAlreadyExistsError):
        register_service("api", "https://other.example.com")

    assert len(get_all_services()) == 1


def test_update_service_status_persists(db_connection):
    register_service("api", "https://api.example.com")

    updated = update_service_status("api", "offline")

    assert updated["status"] == "offline"
    assert get_service("api")["status"] == "offline"  # pyright: ignore[reportOptionalSubscript]


def test_update_service_status_rejects_invalid_value_before_database(
    db_connection,
):
    register_service("api", "https://api.example.com")

    with pytest.raises(ServiceValidationError):
        update_service_status("api", "maintenance")


def test_update_service_updates_url(db_connection):
    register_service("api", "https://api.example.com")

    updated = update_service("api", "https://new.example.com")

    assert updated["url"] == "https://new.example.com"


def test_update_service_raises_when_missing(db_connection):
    with pytest.raises(ServiceNotFoundError):
        update_service("missing", "https://api.example.com")


def test_delete_service_removes_row(db_connection):
    register_service("api", "https://api.example.com")

    deleted = delete_service("api")

    assert deleted["name"] == "api"
    assert get_service("api") is None


def test_delete_service_raises_when_missing(db_connection):
    with pytest.raises(ServiceNotFoundError):
        delete_service("missing")
