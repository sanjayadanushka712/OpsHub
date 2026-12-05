from psycopg.errors import UniqueViolation

from app import database
from app.exceptions import ServiceAlreadyExistsError


def get_all_services():
    """Fetches all services from the database.

    Returns:
        list[dict]: A list of dictionaries, each representing a service.
    """
    with database.get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, name, url, status, created_at
            FROM services
            ORDER BY id
            """
        )

        return cur.fetchall()


def create_service(name: str, url: str):
    """Inserts a new service into the database.

    Args:
        name (str): The name of the service.
        url (str): The URL of the service.

    Returns:
        dict: The newly created service's details.

    Raises:
        ValueError: If a service with the same name already exists.
    """
    try:
        with database.get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO services (name, url)
                VALUES (%s, %s)
                RETURNING id, name, url, status, created_at
                """,
                (name, url),
            )

            return cur.fetchone()
    except UniqueViolation as error:
        raise ServiceAlreadyExistsError("Service already exists") from error


def get_service(name: str):
    """Fetches a service from the database by its name.

    Args:
        name (str): The name of the service to fetch.

    Returns:
        dict | None: The service's details if found, else None.
    """
    with database.get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, name, url, status, created_at
            FROM services
            WHERE name = %s
            """,
            (name,),
        )

        return cur.fetchone()


def update_service_status(name: str, status: str):
    """Updates the status of a service in the database by its name.

    Args:
        name (str): The name of the service to update.
        status (str): The new status of the service.

    Returns:
        dict | None: The updated service's details, or None if not found.
    """
    with database.get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE services
            SET status = %s
            WHERE name = %s
            RETURNING id, name, url, status, created_at
            """,
            (status, name),
        )

        return cur.fetchone()


def update_service(name: str, url: str):
    """Updates the URL of a service in the database by its name.

    Args:
        name (str): The name of the service to update.
        url (str): The new URL of the service.

    Returns:
        dict | None: The updated service's details, or None if not found.
    """
    with database.get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE services
            SET url = %s
            WHERE name = %s
            RETURNING id, name, url, status, created_at
            """,
            (url, name),
        )

        return cur.fetchone()


def delete_service(name: str):
    """Deletes a service from the database by its name.

    Args:
        name (str): The name of the service to delete.

    Returns:
        dict | None: The deleted service's details, or None if not found.
    """
    with database.get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM services
            WHERE name = %s
            RETURNING id, name, url, status, created_at
            """,
            (name,),
        )

        return cur.fetchone()
