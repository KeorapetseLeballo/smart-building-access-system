# GatePass — Smart Building Access

Django REST API (`services/`) + Vite React TypeScript frontend (`client/`).

## Local stack (current)

- **API:** Django + DRF + SimpleJWT (`AUTH_PROVIDER=local`)
- **UI:** Vite + React Router + Tailwind
- **DB:** Docker Postgres (`gatepass`)
- **Photos:** local `services/media` volume

Later production: Supabase Postgres + Supabase Auth + Supabase Storage; Vite on Vercel; Django on a separate API host.

## Quick start (Docker Compose — recommended)

```bash
docker compose up --build -d
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API | http://127.0.0.1:8000 |
| API docs | http://127.0.0.1:8000/api/v1/docs/ |

Stop with `docker compose down`.

### Local without containers (optional)

```bash
docker compose up -d db redis
cd services && poetry install && poetry run python manage.py migrate && poetry run python manage.py seed_demo
# ASGI (Daphne) required for resident WebSocket notifications:
cd services && poetry run daphne -b 0.0.0.0 -p 8000 config.asgi:application
cd client && npm install && npm run dev
```

Optional: `VITE_WS_URL=ws://127.0.0.1:8000` in `client/.env` if the WebSocket host differs from `VITE_API_URL`.

## Demo accounts

Password: `Password123!`

| Role | Email |
|------|-------|
| Admin | `admin@gatepass.local` |
| Resident | `resident1@gatepass.local` |
| Security | `security1@gatepass.local` |

## API docs

http://127.0.0.1:8000/api/v1/docs/

## Auth modes

| `AUTH_PROVIDER` | Behaviour |
|-----------------|-----------|
| `local` (default) | Email/password → Django JWT |
| `supabase` | Validate Supabase JWT; map `sub`/`email` to `User.supabase_user_id` |

## Notes

- Legacy Next.js files may still exist at the repo root; the active app is `services/` + `client/`.
- Django is not intended to run on Vercel; use Docker locally and a conventional API host in production.
