from contextlib import contextmanager

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app import database, service_repository
from app.config import get_settings
from app.exceptions import ServiceAlreadyExistsError
from app.main import app


class FakeServiceRepository:
    """In-memory stand-in for the database repository used by tests."""

    def __init__(self):
        self.services = []

    def get_all_services(self):
        return [dict(service) for service in self.services]

    def create_service(self, name, url):
        if self._find(name) is not None:
            raise ServiceAlreadyExistsError("Service already exists")

        service = {"name": name, "url": url, "status": "unknown"}
        self.services.append(service)
        return dict(service)

    def get_service(self, name):
        service = self._find(name)
        return dict(service) if service is not None else None

    def update_service_status(self, name, status):
        service = self._find(name)
        if service is None:
            return None

        service["status"] = status
        return dict(service)

    def update_service(self, name, url):
        service = self._find(name)
        if service is None:
            return None

        service["url"] = url
        return dict(service)

    def delete_service(self, name):
        service = self._find(name)
        if service is None:
            return None

        self.services.remove(service)
        return dict(service)

    def _find(self, name):
        for service in self.services:
            if service["name"] == name:
                return service
        return None


def install_fake_repository(monkeypatch):
    """Patch the repository module with a fresh in-memory implementation."""
    fake = FakeServiceRepository()
    for method_name in (
        "get_all_services",
        "create_service",
        "get_service",
        "update_service_status",
        "update_service",
        "delete_service",
    ):
        monkeypatch.setattr(
            service_repository, method_name, getattr(fake, method_name)
        )
    return fake


@pytest.fixture
def repository_factory(monkeypatch):
    return lambda: install_fake_repository(monkeypatch)


@pytest.fixture
def repository(repository_factory):
    return repository_factory()


@pytest.fixture
def services(repository):
    return repository.services


@pytest.fixture
def client(repository):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_connection(monkeypatch):
    """Run repository calls in one transaction that is rolled back per test.

    The application's ``get_connection`` is replaced with a context manager
    that reuses a single connection. Repository code therefore never commits,
    and the fixture's final rollback discards every change made by the test.
    """
    settings = get_settings()
    if not settings.test_database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    try:
        connection = psycopg.connect(
            settings.test_database_url, row_factory=dict_row
        )
    except psycopg.OperationalError as error:
        pytest.skip(f"Test database is not reachable: {error}")

    with connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass('public.services') AS services")
        if cursor.fetchone()["services"] is None:
            connection.close()
            pytest.skip(
                "Test database has no services table; run 'alembic upgrade head'"
            )

        # Start each test from a known, committed empty state.
        cursor.execute("TRUNCATE services RESTART IDENTITY")
    connection.commit()

    @contextmanager
    def shared_connection():
        yield connection

    monkeypatch.setattr(database, "get_connection", shared_connection)

    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()
