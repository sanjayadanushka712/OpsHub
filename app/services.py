from urllib.parse import urlparse

from app import service_repository as repository
from app.exceptions import (
  ServiceAlreadyExistsError,
  ServiceNotFoundError,
  ServiceValidationError,
)

ALLOWED_STATUSES = {"unknown", "active", "offline"}

PUBLIC_FIELDS = ("name", "url", "status")


def _clean_name(name):
  if not isinstance(name, str) or not name.strip():
    raise ServiceValidationError("Invalid service name")
  return name.strip()


def _clean_url(url):
  if not isinstance(url, str) or not url.strip():
    raise ServiceValidationError("Invalid service URL")

  clean_url = url.strip()
  result = urlparse(clean_url)
  if result.scheme not in ("http", "https") or not result.hostname:
    raise ServiceValidationError("Invalid service URL")
  return clean_url


def _lookup_name(name):
  """Normalise a name used for lookups without raising on bad input."""
  if not isinstance(name, str):
    return None
  return name.strip()


def _to_public(row):
  """Project a database row onto the API-facing service shape."""
  return {field: row[field] for field in PUBLIC_FIELDS}


def validate_service(name, url):
  _clean_name(name)
  _clean_url(url)


def register_service(name, url):
  clean_name = _clean_name(name)
  clean_url = _clean_url(url)

  if repository.get_service(clean_name) is not None:
    raise ServiceAlreadyExistsError("Service already exists")

  service = repository.create_service(clean_name, clean_url)
  return _to_public(service)


def get_service(name):
  clean_name = _lookup_name(name)
  if not clean_name:
    return None

  service = repository.get_service(clean_name)
  return _to_public(service) if service is not None else None


def get_all_services():
  return [_to_public(service) for service in repository.get_all_services()]


def update_service_status(name, status):
  if not isinstance(status, str) or status not in ALLOWED_STATUSES:
    raise ServiceValidationError("Invalid service status")

  clean_name = _lookup_name(name)
  service = (
    repository.update_service_status(clean_name, status)
    if clean_name
    else None
  )
  if service is None:
    raise ServiceNotFoundError("Service not found")
  return _to_public(service)


def update_service(name, url):
  clean_name = _clean_name(name)
  clean_url = _clean_url(url)

  service = repository.update_service(clean_name, clean_url)
  if service is None:
    raise ServiceNotFoundError("Service not found")
  return _to_public(service)


def delete_service(name):
  clean_name = _lookup_name(name)
  service = (
    repository.delete_service(clean_name) if clean_name else None
  )
  if service is None:
    raise ServiceNotFoundError("Service not found")
  return _to_public(service)
