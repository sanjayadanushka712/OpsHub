from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel

from app.services import (
    delete_service,
    get_all_services,
    get_service,
    register_service,
    update_service,
    update_service_status,
)

app = FastAPI(title="OpsHub API", version="1.0.0")


class ServiceCreate(BaseModel):
    name: str
    url: str


class ServiceUpdate(BaseModel):
    url: str


class ServiceStatusUpdate(BaseModel):
    status: Literal["unknown", "active", "offline"]


class ServiceResponse(BaseModel):
    name: str
    url: str
    status: Literal["unknown", "active", "offline"]


class HealthResponse(BaseModel):
    status: Literal["ok"]


def http_error_from(error: ValueError) -> HTTPException:
    """Translate service-layer errors into conventional HTTP responses."""
    message = str(error)
    status_by_message = {
        "Service already exists": status.HTTP_409_CONFLICT,
        "Service not found": status.HTTP_404_NOT_FOUND,
        "Invalid service name": status.HTTP_400_BAD_REQUEST,
        "Invalid service URL": status.HTTP_400_BAD_REQUEST,
        "Invalid service status": status.HTTP_400_BAD_REQUEST,
    }
    return HTTPException(
        status_code=status_by_message.get(message, status.HTTP_400_BAD_REQUEST),
        detail=message,
    )


@app.get("/")
def home():
    return {"message": "Welcome to OpsHub!"}


@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}


@app.get("/services", response_model=list[ServiceResponse])
def list_services():
    return get_all_services()


@app.post(
    "/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service(
    service: ServiceCreate,
    request: Request,
    response: Response,
):
    try:
        created = register_service(service.name, service.url)
    except ValueError as error:
        raise http_error_from(error) from error

    response.headers["Location"] = str(
        request.url_for("read_service", name=created["name"])
    )
    return created


@app.get("/services/{name}", response_model=ServiceResponse)
def read_service(name: str):
    service = get_service(name)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )
    return service


@app.put("/services/{name}", response_model=ServiceResponse)
def edit_service(name: str, service: ServiceUpdate):
    # A missing resource is a 404 even when the payload would be invalid.
    if get_service(name) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    try:
        return update_service(name, service.url)
    except ValueError as error:
        raise http_error_from(error) from error


@app.patch("/services/{name}/status", response_model=ServiceResponse)
def change_service_status(name: str, payload: ServiceStatusUpdate):
    if get_service(name) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    try:
        return update_service_status(name, payload.status)
    except ValueError as error:
        raise http_error_from(error) from error


@app.delete("/services/{name}", status_code=status.HTTP_204_NO_CONTENT)
def remove_service(name: str):
    try:
        delete_service(name)
    except ValueError as error:
        raise http_error_from(error) from error
