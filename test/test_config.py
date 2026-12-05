import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_read_database_url_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@db:5432/opshub")
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://user:pass@db:5432/test")
    monkeypatch.setenv("DB_POOL_MAX_SIZE", "4")

    settings = Settings(_env_file=None)

    assert settings.database_url == "postgresql://user:pass@db:5432/opshub"
    assert settings.test_database_url == "postgresql://user:pass@db:5432/test"
    assert settings.db_pool_max_size == 4
    assert settings.app_version == "1.0.0"


def test_settings_require_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
