import os
from dotenv import load_dotenv
import psycopg

# Load environment variables from the .env file
load_dotenv()


def get_connection():
    database_url = os.environ["DATABASE_URL"]
    return psycopg.connect(database_url)
