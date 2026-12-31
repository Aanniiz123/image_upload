# Frontend agent instructions

## Stack and layout

- React, TypeScript, Vite, and Tailwind CSS.
- `src/components/` contains UI components, `src/lib/api.ts` contains backend requests, and `src/types/` contains shared frontend data types.

## Setup and commands

Run commands from `frontend/`:

- Install dependencies: `npm install`
- Start the development server: `npm run dev`
- Build and type-check: `npm run build`
- Lint: `npm run lint`

Set `VITE_API_URL` in the local `.env` file to the backend origin (for local development, `http://localhost:8000`). Vite embeds `VITE_*` values into the client at build time; never put secrets in frontend environment variables.

## Implementation guidance

- Keep components and API helpers typed; update `src/types/` when API response shapes change.
- Route backend requests through `src/lib/api.ts` so API URL handling and error behavior stay consistent.
- Preserve the existing React hooks and component patterns.
- Keep responsive styling consistent with the existing Tailwind utility-class approach.
- Run `npm run build` and `npm run lint` after frontend code changes. There is currently no test script in `package.json`.
