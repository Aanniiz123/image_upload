# Backend agent instructions

## Stack and layout

- Python 3.13+, FastAPI, async SQLAlchemy, and PostgreSQL.
- `app/router/` defines HTTP endpoints; `app/services/` contains image operations; `app/models/` and `app/schema/` define persistence and API data shapes.
- `app/database.py` configures the async database connection from `DATABASE_URL`.

## Setup and commands

Run commands from `backend/`:

- Install locked dependencies: `uv sync --locked`
- Start PostgreSQL: `docker compose up -d db`
- Run the API in development: `uv run uvicorn app.app:app --reload`
- Apply Alembic migrations: `uv run alembic upgrade head`

Configure `DATABASE_URL` in the local `.env` file. Keep credentials and other local environment values out of source control.

## Implementation guidance

- Keep database and request-handling code asynchronous where it uses SQLAlchemy.
- Put image business logic in `app/services/` and expose it through routers in `app/router/`.
- Keep response schemas and database models consistent when changing API data.
- Preserve existing HTTP status codes and error details for upload, lookup, and deletion operations.
- Keep uploaded image files in the configured storage flow; do not commit uploaded files or local database data.
