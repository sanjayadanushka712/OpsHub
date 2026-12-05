from contextlib import AbstractContextManager
from threading import Lock

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import get_settings

_pool: ConnectionPool | None = None
_pool_lock = Lock()


def get_pool() -> ConnectionPool:
    """Return the shared connection pool, creating it on first use."""
    global _pool

    if _pool is not None:
        return _pool

    with _pool_lock:
        if _pool is None:
            settings = get_settings()
            pool = ConnectionPool(
                conninfo=settings.database_url,
                min_size=settings.db_pool_min_size,
                max_size=settings.db_pool_max_size,
                kwargs={"row_factory": dict_row},
                name="opshub",
                open=False,
            )
            try:
                pool.open(wait=True, timeout=settings.db_pool_timeout)
            except Exception:
                pool.close()
                raise
            _pool = pool

    return _pool


def get_connection() -> AbstractContextManager[psycopg.Connection]:
    """Acquire a connection from the pool.

    The returned context manager commits on success and rolls back on error,
    then releases the connection back to the pool.
    """
    return get_pool().connection()


def close_pool() -> None:
    """Close the shared pool, if it has been created."""
    global _pool

    with _pool_lock:
        if _pool is not None:
            _pool.close()
            _pool = None
