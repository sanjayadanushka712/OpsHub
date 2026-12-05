import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# Load environment variables from the .env file
load_dotenv()


def get_connection():
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    return psycopg.connect(
        database_url,
        row_factory=dict_row, # type: ignore
    )
