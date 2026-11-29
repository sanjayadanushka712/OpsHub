from urllib.parse import urlparse

ALLOWED_STATUSES = {"unknown", "active", "offline"}


def validate_service(name, url):
  if not isinstance(name, str) or not name.strip():
    raise ValueError("Invalid service name")
  if not isinstance(url, str) or not url.strip():
    raise ValueError("Invalid service URL")

  clean_url = url.strip()
  result = urlparse(clean_url)
  if result.scheme not in ("http", "https") or not result.hostname:
    raise ValueError("Invalid service URL")


def register_service(name, url, services):
  validate_service(name, url)
  clean_name = name.strip()
  clean_url = url.strip()

  if get_service(clean_name, services):
    raise ValueError("Service already exists")

  service = {"name": clean_name, "url": clean_url, "status": "unknown"}
  services.append(service)
  return service.copy()


def get_service(name, services):
  if not isinstance(name, str):
    return None
  clean_name = name.strip()
  for service in services:
    if service["name"] == clean_name:
      return service
  return None


def get_all_services(services):
  return [service.copy() for service in services]


def update_service_status(name, status, services):
  if not isinstance(status, str) or status not in ALLOWED_STATUSES:
    raise ValueError("Invalid service status")
  service = get_service(name, services)
  if not service:
    raise ValueError("Service not found")
  service["status"] = status
  return service.copy()


def update_service(name, url, services):
  validate_service(name, url)
  service = get_service(name, services)
  if not service:
    raise ValueError("Service not found")
  service["url"] = url.strip()
  return service.copy()


def delete_service(name, services):
  service = get_service(name, services)
  if service is None:
    raise ValueError("Service not found")
  services.remove(service)
  return service.copy()
