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

#### Authentication setup

Email registration and login are handled by the API with JWT sessions. New email accounts must verify a six-digit code before they can sign in or access the library. Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, and any required SMTP credentials in `backend/.env`; `OTP_HASH_SECRET` must also be a random secret of at least 32 bytes. Set `JWT_SECRET` to a random secret of at least 16 bytes (for example, `python -c "import secrets; print(secrets.token_urlsafe(16))"`). Optional `JWT_EXPIRE_MINUTES` defaults to 7 days.

Google sign-in uses a Google OAuth web client ID:

1. In Google Cloud Console, create an OAuth 2.0 Web client.
2. Add your frontend origins (for local development, `http://localhost:5173` and `http://127.0.0.1:5173`) under **Authorized JavaScript origins**.
3. Set the same client ID in `frontend/.env` as `VITE_GOOGLE_CLIENT_ID` and in `backend/.env` as `GOOGLE_CLIENT_ID`.

Firebase remains an optional fallback for Google popup/redirect sign-in. If you use it, enable Google in Firebase Authentication, add authorized domains, copy the web app values into `VITE_FIREBASE_*`, and set `FIREBASE_SERVICE_ACCOUNT_PATH` to a service-account JSON file that is never committed.

The backend setup command above applies the database migrations for users, email verification challenges, token revocation, and image ownership. Signing out revokes all currently issued API JWTs for that account.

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

Set `VITE_GOOGLE_CLIENT_ID` and, if you use the Firebase fallback, the `VITE_FIREBASE_*` values as described above. After sign-in, the frontend stores the API JWT and sends it with Axios. User image metadata, uploads, downloads, and deletions are restricted to the authenticated owner.

Open the development URL printed by Vite (typically `http://localhost:5173`).

## API overview

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Basic API health check |
| `GET` | `/db` | Check the database connection |
| `POST` | `/auth/register` | Register with email and password and send a verification code |
| `POST` | `/auth/register/resend-verification` | Resend a registration verification code |
| `POST` | `/auth/register/verify-email` | Verify a registration code and return a JWT |
| `POST` | `/auth/login` | Sign in with email and password and return a JWT |
| `POST` | `/auth/google` | Verify a Google ID token and return a JWT |
| `POST` | `/auth/session` | Verify a Firebase ID token and return a JWT |
| `POST` | `/auth/logout` | Revoke outstanding API JWTs for the account |
| `POST` | `/auth/email/otp/send` | Send an email verification code for legacy Firebase email accounts |
| `POST` | `/auth/email/otp/verify` | Verify the registration code for legacy Firebase email accounts |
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
