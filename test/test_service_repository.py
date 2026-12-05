import pytest
from psycopg.errors import CheckViolation

from app import service_repository as repository
from app.exceptions import ServiceAlreadyExistsError


def test_create_service_returns_database_defaults(db_connection):
    created = repository.create_service("api", "https://api.example.com")

    assert created["id"] is not None
    assert created["name"] == "api"
    assert created["url"] == "https://api.example.com"
    assert created["status"] == "unknown"
    assert created["created_at"] is not None


def test_get_service_returns_created_row(db_connection):
    repository.create_service("api", "https://api.example.com")

    service = repository.get_service("api")

    assert service is not None
    assert service["name"] == "api"
    assert service["url"] == "https://api.example.com"


def test_get_service_returns_none_when_missing(db_connection):
    assert repository.get_service("missing") is None


def test_get_all_services_orders_by_id(db_connection):
    repository.create_service("web", "https://web.example.com")
    repository.create_service("api", "https://api.example.com")

    services = repository.get_all_services()

    assert [service["name"] for service in services] == ["web", "api"]


def test_create_service_rejects_duplicate_name(db_connection):
    repository.create_service("api", "https://api.example.com")

    with pytest.raises(ServiceAlreadyExistsError, match="Service already exists"):
        repository.create_service("api", "https://other.example.com")


def test_update_service_changes_only_url(db_connection):
    created = repository.create_service("api", "https://api.example.com")

    updated = repository.update_service("api", "https://new.example.com")

    assert updated is not None
    assert updated["id"] == created["id"]
    assert updated["url"] == "https://new.example.com"
    assert updated["status"] == "unknown"


def test_update_service_returns_none_when_missing(db_connection):
    assert repository.update_service("missing", "https://api.example.com") is None


def test_update_service_status(db_connection):
    repository.create_service("api", "https://api.example.com")

    updated = repository.update_service_status("api", "active")

    assert updated is not None
    assert updated["status"] == "active"


def test_update_service_status_returns_none_when_missing(db_connection):
    assert repository.update_service_status("missing", "active") is None


def test_database_rejects_invalid_status(db_connection):
    repository.create_service("api", "https://api.example.com")

    with pytest.raises(CheckViolation):
        repository.update_service_status("api", "maintenance")

    # The failed statement aborted the transaction; reset it before cleanup.
    db_connection.rollback()


def test_delete_service_returns_deleted_row(db_connection):
    repository.create_service("api", "https://api.example.com")

    deleted = repository.delete_service("api")

    assert deleted is not None
    assert deleted["name"] == "api"
    assert repository.get_service("api") is None


def test_delete_service_returns_none_when_missing(db_connection):
    assert repository.delete_service("missing") is None


def test_writes_are_visible_across_repository_calls(db_connection):
    repository.create_service("api", "https://api.example.com")

    assert repository.get_service("api") is not None
    assert len(repository.get_all_services()) == 1


def test_rollback_discards_test_data(db_connection):
    repository.create_service("temporary", "https://temporary.example.com")

    db_connection.rollback()

    assert repository.get_service("temporary") is None


def test_each_test_starts_from_an_empty_table(db_connection):
    # The fixture truncates and rolls back around every test, so no earlier
    # test data survives even though the tests share a database.
    assert repository.get_all_services() == []
