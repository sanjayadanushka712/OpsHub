import pytest
from fastapi.testclient import TestClient

from app import service_repository
from app.main import app


class FakeServiceRepository:
    """In-memory stand-in for the database repository used by tests."""

    def __init__(self):
        self.services = []

    def get_all_services(self):
        return [dict(service) for service in self.services]

    def create_service(self, name, url):
        if self._find(name) is not None:
            raise ValueError("Service already exists")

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
