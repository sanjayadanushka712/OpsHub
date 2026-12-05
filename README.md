# OpsHub — Infrastructure & Service Monitoring Platform

[![CI/CD](https://github.com/sanjayadanushka712/OpsHub/actions/workflows/ci.yml/badge.svg)](https://github.com/sanjayadanushka712/OpsHub/actions/workflows/ci.yml)

A small FastAPI service for registering and monitoring infrastructure services.
Service records are stored in PostgreSQL, validated in a dedicated service layer,
and exposed through a REST API.

## Features

- CRUD REST API for services (`name`, `url`, `status`, timestamps).
- PostgreSQL persistence via `psycopg` 3 with a shared connection pool.
- Schema migrations with Alembic.
- Pydantic settings for environment-based configuration.
- Typed service-layer errors mapped to HTTP status codes.
- Unit/API tests with an in-memory repository fake.
- Database integration tests against PostgreSQL with per-test rollback isolation.
- GitHub Actions CI (lint + tests + migrations) and CD (container image to GHCR).

## Tech stack

- Python 3.13+
- FastAPI, Pydantic v2, pydantic-settings
- PostgreSQL 16, psycopg 3, psycopg-pool
- Alembic
- pytest, Ruff

## Project layout

```text
app/
  config.py              # Environment settings
  database.py            # Connection pool and connection lifecycle
  exceptions.py          # Service-layer exception types
  main.py                # FastAPI application and routes
  service_repository.py  # SQL / database access
  services.py            # Validation and business rules
alembic/
  env.py                 # Alembic runtime configuration
  versions/              # Migration scripts
test/
  conftest.py            # Fake repository and database fixtures
  test_api.py            # API tests
  test_config.py         # Settings tests
  test_service_repository.py  # PostgreSQL CRUD tests
  test_services.py       # Service-layer tests (in-memory)
  test_services_db.py    # Service layer against PostgreSQL
.github/workflows/ci.yml # CI/CD pipeline
Dockerfile
requirements.txt
```

## Getting started

### 1. Prerequisites

- Python 3.13 or newer
- PostgreSQL 16 (or compatible)

### 2. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# edit .env with your PostgreSQL credentials
```

`.env` is ignored by git. Only `.env.example` is committed.

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | yes | — | PostgreSQL URL for the application |
| `TEST_DATABASE_URL` | for DB tests | — | Separate database used by integration tests |
| `ENVIRONMENT` | no | `development` | Deployment environment label |
| `DB_POOL_MIN_SIZE` | no | `1` | Minimum pooled connections |
| `DB_POOL_MAX_SIZE` | no | `10` | Maximum pooled connections |
| `DB_POOL_TIMEOUT` | no | `10` | Seconds to wait for a connection |
| `ALEMBIC_DATABASE_URL` | no | `DATABASE_URL` | Overrides the URL Alembic uses |

### 4. Create databases and apply migrations

```bash
createdb opshub
createdb opshub_test

alembic upgrade head
```

If your application role cannot run DDL, point Alembic at a migration role:

```bash
ALEMBIC_DATABASE_URL="postgresql://migration_user:password@localhost:5432/opshub" \
  alembic upgrade head
```

### 5. Run the API

```bash
uvicorn app.main:app --reload
```

- API docs: <http://127.0.0.1:8000/docs>
- OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Welcome message |
| `GET` | `/health` | Health check |
| `GET` | `/services` | List services |
| `POST` | `/services` | Create a service (`201`, `Location` header) |
| `GET` | `/services/{name}` | Get a service |
| `PUT` | `/services/{name}` | Update a service URL |
| `PATCH` | `/services/{name}/status` | Update status (`unknown`, `active`, `offline`) |
| `DELETE` | `/services/{name}` | Delete a service (`204`) |

Errors are returned as `{"detail": "..."}` with conventional status codes:

- `404` — service not found
- `409` — duplicate service name
- `400` — invalid name, URL, or status
- `422` — request body failed schema validation

## Database migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Show current revision
alembic current

# Create a new empty migration to edit by hand
alembic revision -m "add service tags"

# Move one revision back / forward
alembic downgrade -1
alembic upgrade +1
```

`alembic/env.py` reads `ALEMBIC_DATABASE_URL` first, then `DATABASE_URL`, and
normalises the URL for SQLAlchemy's psycopg 3 driver. The initial migration is
idempotent, so it can be applied to an existing `services` table safely.

## Testing

The suite has two layers:

1. **Unit / API tests** replace the repository with an in-memory
   `FakeServiceRepository`, so they need no database.
2. **Database integration tests** use `TEST_DATABASE_URL` and run against real
   PostgreSQL.

Integration tests isolate data with a transaction rollback strategy:

- Each test truncates `services` and commits, giving a clean baseline.
- `app.database.get_connection` is replaced with a context manager that reuses
  one connection and never commits.
- Repository/service calls therefore run inside one transaction.
- The fixture rolls the transaction back after every test, so tests cannot
  affect each other or leave data behind.

```bash
# Everything (integration tests need TEST_DATABASE_URL and a migrated DB)
pytest -q

# Only unit/API tests
pytest -q test/test_api.py test/test_services.py

# Only database tests
pytest -q test/test_service_repository.py test/test_services_db.py
```

Integration tests skip automatically when `TEST_DATABASE_URL` is unset, the
database is unreachable, or the schema has not been migrated.

## Linting

```bash
ruff check app test alembic
ruff format --check app test alembic   # optional
```

## CI/CD

`.github/workflows/ci.yml` runs on pushes and pull requests to `main`:

1. Starts a PostgreSQL 16 service container.
2. Installs dependencies.
3. Applies Alembic migrations.
4. Runs Ruff.
5. Runs pytest (unit + database integration tests).

On pushes to `main`, a second job builds the Docker image and publishes it to
GitHub Container Registry:

```text
ghcr.io/sanjayadanushka712/opshub:latest
ghcr.io/sanjayadanushka712/opshub:sha-<commit>
```

The image expects `DATABASE_URL` to be supplied at runtime, for example:

```bash
docker run --rm -p 8000:8000 \
  -e DATABASE_URL="postgresql://user:pass@host:5432/opshub" \
  ghcr.io/sanjayadanushka712/opshub:latest
```

Migrations are not run automatically by the image; run `alembic upgrade head`
as a separate deployment step.

## Security notes

- `.env` was previously tracked. It has been removed from the index and added
  to `.gitignore`; rotate any credentials that appeared in git history.
- Use a dedicated, least-privileged database role for the application and a
  separate role for migrations.
- All SQL uses parameterised queries.
