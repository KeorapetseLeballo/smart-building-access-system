#!/usr/bin/env bash
# Run this in your normal terminal (Docker socket available).
# Supabase should already be running (`supabase start`).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

unset COMPOSE_PROFILES || true
export SUPABASE_JWT_SECRET="${SUPABASE_JWT_SECRET:-super-secret-jwt-token-with-at-least-32-characters-long}"
export SUPABASE_SERVICE_ROLE_KEY="${SUPABASE_SERVICE_ROLE_KEY:-sb_secret_N7UND0UgjKTVK-Uodkm0Hg_xSvEMPvz}"
export VITE_SUPABASE_ANON_KEY="${VITE_SUPABASE_ANON_KEY:-sb_publishable_ACJWlzQHlZjBrEguHvfOxg_3BJgxAaH}"

echo "==> Starting Redis + API + Client (Mode B override)…"
# Refresh client node_modules volume so new deps (e.g. @supabase/supabase-js) install
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d
docker compose -f docker-compose.yml -f docker-compose.supabase.yml exec -T client npm install || true
docker compose -f docker-compose.yml -f docker-compose.supabase.yml restart client

echo "==> Waiting for API…"
for _ in $(seq 1 90); do
  if curl -sf http://127.0.0.1:8000/api/v1/docs/ >/dev/null 2>&1; then
    echo "API is up."
    break
  fi
  sleep 2
done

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
