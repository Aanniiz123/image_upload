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

#### Firebase authentication setup

1. In the Firebase console, enable **Authentication → Sign-in method → Google** and **Email/Password**, then add your frontend domains under **Authorized domains**.
2. Register a Firebase Web app and copy its web configuration into `frontend/.env` using the `VITE_FIREBASE_*` values in `frontend/.env.example`.
3. Create a Firebase Admin service-account key from **Project settings → Service accounts**. Keep the JSON file in `backend/` and set `FIREBASE_SERVICE_ACCOUNT_PATH` in `backend/.env` to its path relative to that directory. Service-account JSON files must never be committed or shared.

Firebase handles Google and email/password authentication in the browser. FastAPI verifies Firebase ID tokens with the Admin SDK and stores the user's Firebase UID, email, display name, profile photo URL, sign-in provider, email-verification status, and login timestamps in PostgreSQL. Email/password registration requires a six-digit code sent through the configured SMTP server; codes expire after 10 minutes, can be resent once per minute, and allow at most five attempts. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, `SMTP_USERNAME`, and `SMTP_PASSWORD` in `backend/.env`. For Gmail, use an app password rather than your account password. Set `OTP_HASH_SECRET` to a random secret (for example, generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`). ID tokens, OTP codes, and service-account private keys are not stored in the database. No Google OAuth client secret is needed.
The backend setup command above applies the database migrations for users, OTP challenges, and image ownership.

The API will be available at `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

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
VITE_API_URL=http://127.0.0.1:8000
```

Set the Firebase web app values as described above. The frontend sends Firebase ID tokens to FastAPI using Axios. User image metadata, uploads, downloads, and deletions are restricted to the authenticated owner.

Open the development URL printed by Vite (typically `http://localhost:5173`).

## API overview

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Basic API health check |
| `GET` | `/db` | Check the database connection |
| `POST` | `/auth/session` | Verify Google or verified email/password sign-in and save the user profile |
| `POST` | `/auth/email/otp` | Send an email verification code |
| `POST` | `/auth/email/otp/verify` | Verify the registration code |
| `GET` | `/auth/me` | Get the authenticated user profile |
| `GET` | `/images` | List the authenticated user's image metadata |
| `POST` | `/images/upload` | Upload an image for the authenticated user |
| `GET` | `/images/{image_id}` | Get owned image metadata |
| `GET` | `/images/{image_id}/file` | Retrieve an owned image file |
| `DELETE` | `/images/{image_id}` | Delete an owned image |

Uploads accept JPEG, PNG, GIF, and WebP images up to 10 MB. Image files are stored under `backend/uploads`; PostgreSQL data is stored in `backend/postgres_data`.
Images that existed before authentication have no owner and are not shown to signed-in users. Their database rows and files remain intact.

## Checks

Run frontend checks from `frontend/`:

```powershell
npm run build
npm run lint
```

There is currently no backend test command configured.
