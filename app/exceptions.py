class ServiceError(ValueError):
    """Base class for service-layer errors."""


class ServiceValidationError(ServiceError):
    """The submitted service data is invalid."""


class ServiceNotFoundError(ServiceError):
    """The requested service does not exist."""


class ServiceAlreadyExistsError(ServiceError):
    """A service with the same name already exists."""
