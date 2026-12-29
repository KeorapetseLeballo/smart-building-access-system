#!/usr/bin/env bash
# Run this in your normal terminal (Docker socket available).
# Supabase should already be running (`supabase start`).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! command -v supabase >/dev/null 2>&1; then
  echo "Supabase CLI required to discover Mode B keys from the running instance." >&2
  exit 1
fi

eval "$(supabase status -o env)"
JWT_SECRET="${JWT_SECRET:-super-secret-jwt-token-with-at-least-32-characters-long}"
ANON="${ANON_KEY:-${PUBLISHABLE_KEY:-}}"
SERVICE="${SERVICE_ROLE_KEY:-${SECRET_KEY:-}}"

if [[ -z "${SERVICE}" || -z "${ANON}" ]]; then
  echo "Could not discover SUPABASE service role and anon keys from the running instance." >&2
  exit 1
fi

export COMPOSE_PROFILES=
export SUPABASE_JWT_SECRET="${JWT_SECRET}"
export SUPABASE_SERVICE_ROLE_KEY="${SERVICE}"
export VITE_SUPABASE_ANON_KEY="${ANON}"

echo "==> Starting Redis + API + Client (Mode B override)…"
# Refresh client node_modules volume so new deps (e.g. @supabase/supabase-js) install
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T client npm install || true
docker compose -f docker-compose.yml -f docker-compose.supabase.yml restart client

echo "==> Waiting for API…"
api_ready=0
for _ in $(seq 1 90); do
  if curl -sf http://127.0.0.1:8000/api/v1/docs/ >/dev/null 2>&1; then
    echo "API is up."
    api_ready=1
    break
  fi
  sleep 2
done
if [[ "$api_ready" -ne 1 ]]; then
  echo "API did not become ready after 90 attempts." >&2
  exit 1
fi

echo "==> Migrate + seed…"
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T api \
  python manage.py migrate --noinput
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T api \
  python manage.py seed_demo --force --link-supabase

echo
echo "========== RUNNING =========="
echo "Frontend:        http://localhost:5173"
echo "API:             http://127.0.0.1:8000"
echo "API docs:        http://127.0.0.1:8000/api/v1/docs/"
echo "Supabase API:    http://127.0.0.1:54321"
echo "Supabase Studio: http://127.0.0.1:54323"
echo "Supabase DB:     127.0.0.1:54322"
echo "Mailpit:         http://127.0.0.1:54324"
echo "Redis:           127.0.0.1:6379"
echo
echo "Demo password: Password123!"
echo "  platform@gatepass.local"
echo "  admin@gatepass.local"
echo "  manager@gatepass.local"
echo "  resident1@gatepass.local"
echo "  security1@gatepass.local"
docker compose -f docker-compose.yml -f docker-compose.supabase.yml ps
