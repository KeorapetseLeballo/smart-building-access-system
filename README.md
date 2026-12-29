# GatePass — Smart Building Access

Django REST API (`services/`) + Vite React TypeScript frontend (`client/`).

## Stack

| Piece | Technology |
|-------|------------|
| API | Django + DRF, Daphne (ASGI), Channels, Celery |
| UI | React + TypeScript + Vite + Tailwind |
| Auth | Mode A: Django SimpleJWT · Mode B: Supabase Auth (JWT verified in Django) |
| Database | Mode A: Compose Postgres · Mode B: local Supabase Postgres |
| Photos | Mode A: local `services/media` · Mode B: private Supabase Storage (`visitor-photos`) |
| Cache / broker | Redis |

**Supabase is not embedded in the GatePass Compose file.** Local Supabase is started with the Supabase CLI (`supabase start`). GatePass then connects to it (Mode B). That is the supported “Option A” workflow.

---

## Prerequisites

- Docker + Docker Compose
- [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started) (Mode B only)
- Node.js + npm (host frontend, or use the client container)
- Poetry (host API, or use the API container)

Copy env examples before first run:

```bash
cp .env.example .env
cp services/.env.example services/.env
cp client/.env.example client/.env
```

---

## Quick start

### Mode A — all app services in Docker (Compose Postgres)

No Supabase. Local JWT + Compose Postgres + Redis + API + Vite.

```bash
bash scripts/dev-mode-a.sh
```

Equivalent:

```bash
export COMPOSE_PROFILES=with-db
docker compose up --build -d
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API | http://127.0.0.1:8000 |
| API docs | http://127.0.0.1:8000/api/v1/docs/ |
| Postgres | `127.0.0.1:5432` (`gatepass`) |
| Redis | `127.0.0.1:6379` |

The API container runs **Daphne** (WebSockets). Migrations and `seed_demo` run via `services/entrypoint.sh` on API start.

Stop:

```bash
docker compose down
```

---

### Mode B — Supabase CLI + GatePass Compose

Use when you want local **Auth + Postgres + Storage** from Supabase, with GatePass API/UI/Redis in Compose.

**1. Start Supabase (own containers):**

```bash
supabase start
```

**2. Print keys / env mappings:**

```bash
bash scripts/print-supabase-env.sh
```

Copy the printed values into `services/.env` and `client/.env` (or export them for Compose).

**3. Start GatePass against Supabase (do not use `with-db`):**

```bash
bash scripts/dev-mode-b.sh
```

Or manually:

```bash
# Empty COMPOSE_PROFILES so Compose does not reload with-db from .env
export COMPOSE_PROFILES=

# Export keys from `supabase status -o env` (JWT secret, service role, anon key), then:
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d
```

**4. Migrate + seed (link Django users to Supabase Auth):**

Host (API deps via Poetry, DB on `:54322`):

```bash
cd services
# Ensure services/.env has Mode B DATABASE_URL + AUTH_PROVIDER=supabase + storage settings
poetry run python manage.py migrate
poetry run python manage.py seed_demo --force --link-supabase
```

Or inside the API container:

```bash
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec api \
  poetry run python manage.py migrate
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec api \
  poetry run python manage.py seed_demo --force --link-supabase
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API | http://127.0.0.1:8000 |
| Supabase API | http://127.0.0.1:54321 |
| Supabase Studio | http://127.0.0.1:54323 |
| Supabase Postgres | `127.0.0.1:54322` |

Stop GatePass Compose:

```bash
docker compose -f docker-compose.yml -f docker-compose.supabase.yml down
```

Stop Supabase:

```bash
supabase stop
```

**Important:** Do not run Mode A Compose Postgres (`with-db` / port `5432`) as the API database while Mode B is active. Mode B `DATABASE_URL` must point at Supabase Postgres on **`:54322`**.

---

## Mode B env checklist

`services/.env` (after `supabase start` / `print-supabase-env.sh`):

```bash
AUTH_PROVIDER=supabase
FILE_STORAGE_BACKEND=supabase
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_JWT_SECRET=<from supabase status>
SUPABASE_SERVICE_ROLE_KEY=<service_role / secret>
SUPABASE_STORAGE_BUCKET=visitor-photos
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
REDIS_URL=redis://127.0.0.1:6379/0
```

When the API runs **in Docker** against host Supabase, Compose override uses `host.docker.internal` for DB and Supabase URL (see `docker-compose.supabase.yml`). Keep the host `.env` values for local Poetry commands.

`client/.env`:

```bash
VITE_API_URL=http://127.0.0.1:8000/api/v1
VITE_AUTH_PROVIDER=supabase
VITE_SUPABASE_URL=http://127.0.0.1:54321
VITE_SUPABASE_ANON_KEY=<anon / publishable from supabase status>
```

Optional WebSocket host override:

```bash
VITE_WS_URL=ws://127.0.0.1:8000
```

---

## Host-only API / UI (optional)

Useful for day-to-day coding without rebuilding images.

### Mode A (Compose only for db + redis)

```bash
docker compose --profile with-db up -d db redis

cd services
poetry install
poetry run python manage.py migrate
poetry run python manage.py seed_demo --force
poetry run daphne -b 0.0.0.0 -p 8000 config.asgi:application

cd ../client
npm install
npm run dev
```

### Mode B (Supabase + host API)

```bash
supabase start
bash scripts/print-supabase-env.sh   # update services/.env + client/.env

docker compose up -d redis           # no with-db profile

cd services
poetry install
poetry run python manage.py migrate
poetry run python manage.py seed_demo --force --link-supabase
poetry run daphne -b 0.0.0.0 -p 8000 config.asgi:application

cd ../client
npm install
npm run dev
```

Optional Celery worker:

Mode A:

```bash
cd services
poetry run celery -A config worker -l info
# or: docker compose --profile workers up -d worker
```

Mode B (load the Supabase override and the workers profile):

```bash
docker compose -f docker-compose.yml -f docker-compose.supabase.yml --profile workers up -d worker
```

---

## Reset local Supabase (destructive)

Wipes local Supabase Postgres/Auth data. Re-apply Django migrations and reseed afterwards.

```bash
supabase db reset
cd services
poetry run python manage.py migrate
poetry run python manage.py seed_demo --force --link-supabase
```

Django owns GatePass schema. Do **not** add competing GatePass tables via Supabase SQL migrations.

---

## Demo accounts

Password for all: `Password123!`

| Role | Email |
|------|-------|
| Platform super admin | `platform@gatepass.local` |
| Organisation admin | `admin@gatepass.local` |
| Building manager | `manager@gatepass.local` |
| Resident | `resident1@gatepass.local` |
| Security | `security1@gatepass.local` |

Also seeded: `resident2`–`resident4`, `security2`.

Mode B: always use `seed_demo --link-supabase` so the same emails exist in Supabase Auth and Django (`supabase_user_id`).

---

## Auth modes

| Setting | Behaviour |
|---------|-----------|
| `AUTH_PROVIDER=local` | Email/password → Django SimpleJWT |
| `AUTH_PROVIDER=supabase` | Validate Supabase JWT (ES256 via JWKS, or legacy HS256); map `sub` / email to `User.supabase_user_id` |

Frontend must match: `VITE_AUTH_PROVIDER=local` or `supabase`.

| Storage | Behaviour |
|---------|-----------|
| `FILE_STORAGE_BACKEND=local` | Files under `services/media` |
| `FILE_STORAGE_BACKEND=supabase` | Private bucket `visitor-photos` via service role |

---

## Useful commands

```bash
# Backend tests
cd services && poetry run pytest

# Frontend
(cd client && npm run lint)
(cd client && npm run build)

# API schema UI
open http://127.0.0.1:8000/api/v1/docs/

# Supabase status / keys
supabase status
bash scripts/print-supabase-env.sh
```

---

## Notes

- App code lives in `services/` (Django) and `client/` (Vite).
- Prefer `bash scripts/dev-mode-a.sh` or `bash scripts/dev-mode-b.sh` for day-to-day starts.
- Django is not deployed on Vercel; use a conventional API host (e.g. Railway) with Vite on Vercel for PoC.
- Production later can use hosted Supabase; keep secrets out of the browser (anon key only on the client).
