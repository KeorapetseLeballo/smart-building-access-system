# GatePass — Smart Building Access

Django REST API (`services/`) + Vite React TypeScript frontend (`client/`).

## Local stack (current)

- **API:** Django + DRF + SimpleJWT (`AUTH_PROVIDER=local`) or Supabase JWT (`AUTH_PROVIDER=supabase`)
- **UI:** Vite + React Router + Tailwind
- **DB:** Compose Postgres (`gatepass`) **or** local Supabase Postgres
- **Photos:** local `services/media` volume

Later production: Supabase Postgres + Supabase Auth + Supabase Storage; Vite on Vercel; Django on a separate API host.

## Mode A — Compose Postgres (default)

Requires `COMPOSE_PROFILES=with-db` (see root `.env.example`).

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
docker compose --profile with-db up -d db redis
cd services && poetry install && poetry run python manage.py migrate && poetry run python manage.py seed_demo
# ASGI (Daphne) required for resident WebSocket notifications:
cd services && poetry run daphne -b 0.0.0.0 -p 8000 config.asgi:application
cd client && npm install && npm run dev
```

Optional: `VITE_WS_URL=ws://127.0.0.1:8000` in `client/.env` if the WebSocket host differs from `VITE_API_URL`.

## Mode B — local Supabase (Auth + Postgres)

Parity with planned production: local Supabase for Postgres and Auth; Redis/Django/Vite unchanged. Visitor photos stay on local disk in this slice.

### Prerequisites

- Docker
- [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started) (`supabase` on PATH)

### Start

```bash
# 1) Local Supabase stack (API :54321, DB :54322, Studio :54323)
supabase start

# 2) Print env mappings
bash scripts/print-supabase-env.sh

# 3a) Full compose (API + client + redis; no compose Postgres)
#     Unset COMPOSE_PROFILES / do not use with-db. Copy JWT keys into the shell env first.
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d

# 3b) Or run API on the host against Supabase Postgres
docker compose up -d redis
# Point services/.env at Mode B values from print-supabase-env.sh, then:
cd services && poetry run python manage.py migrate
cd services && poetry run python manage.py seed_demo --link-supabase
cd services && poetry run daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

Client Mode B (`client/.env`):

```bash
VITE_AUTH_PROVIDER=supabase
VITE_SUPABASE_URL=http://127.0.0.1:54321
VITE_SUPABASE_ANON_KEY=<anon from supabase status>
```

Studio: http://127.0.0.1:54323 — stop with `supabase stop`.

**Do not** run Mode A compose Postgres as the API database while Mode B is active (`DATABASE_URL` must point at `:54322`).

## Demo accounts

Password: `Password123!`

| Role | Email |
|------|-------|
| Admin | `admin@gatepass.local` |
| Resident | `resident1@gatepass.local` |
| Security | `security1@gatepass.local` |

In Mode B, run `seed_demo --link-supabase` so the same emails exist in Supabase Auth and Django (`supabase_user_id` linked).

## API docs

http://127.0.0.1:8000/api/v1/docs/

## Auth modes

| `AUTH_PROVIDER` | Behaviour |
|-----------------|-----------|
| `local` (default) | Email/password → Django JWT |
| `supabase` | Validate Supabase JWT (ES256 via JWKS, or legacy HS256); map `sub`/`email` to `User.supabase_user_id` |

Frontend mirror: `VITE_AUTH_PROVIDER=local|supabase`.

## Notes

- Active app is `services/` (Django) + `client/` (Vite React).
- Django is not intended to run on Vercel; use Docker locally and a conventional API host in production.
- Django owns app schema migrations; do not manage GatePass tables via Supabase SQL migrations.
