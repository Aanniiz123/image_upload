# Image Upload

A full-stack image library for uploading, browsing, previewing, and deleting images. The frontend is built with React and TypeScript; the API uses FastAPI, SQLAlchemy, and PostgreSQL.

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- Docker with Docker Compose

## Local development

Start the backend and frontend in separate terminals.

### Backend

From the repository root, run:

```powershell
Set-Location backend
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d db
uv run alembic upgrade head
uv run uvicorn app.app:app --reload
```

The backend reads `DATABASE_URL` from `backend/.env`. The example file is configured for the local PostgreSQL container. Keep real credentials in `.env`, not in source control.

The API will be available at `http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`.

### Frontend

From the repository root, run:

```powershell
Set-Location frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

The frontend reads `VITE_API_URL` from `frontend/.env`. For local development, set it to:

```env
VITE_API_URL=http://localhost:8000
```

Open the development URL printed by Vite (typically `http://localhost:5173`).

## API overview

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Basic API health check |
| `GET` | `/db` | Check the database connection |
| `GET` | `/images` | List image metadata |
| `POST` | `/images/upload` | Upload an image |
| `GET` | `/images/{image_id}` | Get image metadata |
| `GET` | `/images/{image_id}/file` | Retrieve the image file |
| `DELETE` | `/images/{image_id}` | Delete an image |

Uploads accept JPEG, PNG, GIF, and WebP images up to 10 MB. Image files are stored under `backend/uploads`; PostgreSQL data is stored in `backend/postgres_data`.

## Checks

Run frontend checks from `frontend/`:

```powershell
npm run build
npm run lint
```

There is currently no backend test command configured.
