#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not available. Start Docker Desktop / dockerd, then re-run." >&2
  exit 1
fi
if ! command -v supabase >/dev/null; then
  echo "Install Supabase CLI first." >&2
  exit 1
fi

echo "==> Starting Supabase…"
supabase start

eval "$(supabase status -o env)"
API_URL="${API_URL:-http://127.0.0.1:54321}"
DB_URL="${DB_URL:-postgresql://postgres:postgres@127.0.0.1:54322/postgres}"
JWT_SECRET="${JWT_SECRET:-super-secret-jwt-token-with-at-least-32-characters-long}"
ANON="${ANON_KEY:-${PUBLISHABLE_KEY:-}}"
SERVICE="${SERVICE_ROLE_KEY:-${SECRET_KEY:-}}"

mkdir -p services client
cat > services/.env <<ENVEOF
DEBUG=True
DJANGO_SECRET_KEY=dev-django-secret-change-me-in-production-32
DATABASE_URL=${DB_URL}
REDIS_URL=redis://127.0.0.1:6379/0
AUTH_PROVIDER=supabase
FILE_STORAGE_BACKEND=supabase
CODE_HMAC_SECRET=dev-code-hmac-secret-change-me-too
ALLOWED_HOSTS=localhost,127.0.0.1,api
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SUPABASE_URL=${API_URL}
SUPABASE_JWT_SECRET=${JWT_SECRET}
SUPABASE_SERVICE_ROLE_KEY=${SERVICE}
SUPABASE_STORAGE_BUCKET=visitor-photos
ENVEOF

cat > client/.env <<ENVEOF
VITE_API_URL=http://127.0.0.1:8000/api/v1
VITE_AUTH_PROVIDER=supabase
VITE_SUPABASE_URL=${API_URL}
VITE_SUPABASE_ANON_KEY=${ANON}
VITE_WS_URL=ws://127.0.0.1:8000
ENVEOF

# Root .env for compose
cat > .env <<ENVEOF
# Mode B — no compose Postgres
SUPABASE_JWT_SECRET=${JWT_SECRET}
SUPABASE_SERVICE_ROLE_KEY=${SERVICE}
VITE_SUPABASE_ANON_KEY=${ANON}
ENVEOF

echo "==> Keys written to services/.env, client/.env, .env"
echo "ANON_KEY length: ${#ANON}"
echo "SERVICE_ROLE length: ${#SERVICE}"

unset COMPOSE_PROFILES || true
export SUPABASE_JWT_SECRET JWT_SECRET SERVICE_ROLE_KEY="${SERVICE}" VITE_SUPABASE_ANON_KEY="${ANON}"
export SUPABASE_SERVICE_ROLE_KEY="${SERVICE}"

echo "==> Starting GatePass Compose (Mode B override)…"
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d

echo "==> Waiting for API…"
for i in $(seq 1 60); do
  if curl -sf http://127.0.0.1:8000/api/v1/docs/ >/dev/null 2>&1; then break; fi
  sleep 2
done

echo "==> Migrate + seed (link Supabase Auth)…"
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T api \
  poetry run python manage.py migrate --noinput || true
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T api \
  poetry run python manage.py seed_demo --force --link-supabase || \
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T api \
  python manage.py seed_demo --force --link-supabase

echo
echo "========== RUNNING =========="
supabase status 2>/dev/null | head -40 || true
docker compose -f docker-compose.yml -f docker-compose.supabase.yml ps
echo
echo "Frontend:     http://localhost:5173"
echo "API:          http://127.0.0.1:8000"
echo "API docs:     http://127.0.0.1:8000/api/v1/docs/"
echo "Supabase API: http://127.0.0.1:54321"
echo "Studio:       http://127.0.0.1:54323"
echo "DB:           127.0.0.1:54322"
echo "Redis:        127.0.0.1:6379"
echo "Demo password: Password123!"
echo "  platform@gatepass.local / admin@ / manager@ / resident1@ / security1@"
