#!/usr/bin/env bash
# Mode B — supabase start (separate) + GatePass Compose override.
# Option A: Supabase CLI owns Auth/Postgres/Storage; app compose points at host ports.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! command -v supabase >/dev/null 2>&1; then
  echo "Supabase CLI required: https://supabase.com/docs/guides/local-development/cli/getting-started" >&2
  exit 1
fi

echo "Starting local Supabase (CLI stack)…"
supabase start

# shellcheck disable=SC1091
eval "$(bash "$ROOT/scripts/print-supabase-env.sh" | sed -n '/^# --- compose override ---$/,${/^#/d;p}')" || true

# Prefer values from supabase status -o env
STATUS_ENV="$(supabase status -o env 2>/dev/null || true)"
if [[ -n "$STATUS_ENV" ]]; then
  # shellcheck disable=SC2086
  eval "$STATUS_ENV"
fi

export SUPABASE_JWT_SECRET="${JWT_SECRET:-${SUPABASE_JWT_SECRET:-super-secret-jwt-token-with-at-least-32-characters-long}}"
export SUPABASE_SERVICE_ROLE_KEY="${SERVICE_ROLE_KEY:-${SECRET_KEY:-${SUPABASE_SERVICE_ROLE_KEY:-}}}"
export VITE_SUPABASE_ANON_KEY="${ANON_KEY:-${PUBLISHABLE_KEY:-${VITE_SUPABASE_ANON_KEY:-}}}"

unset COMPOSE_PROFILES || true
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build -d

echo
echo "Mode B up (Option A)."
echo "  Studio:  http://127.0.0.1:54323"
echo "  API:     http://127.0.0.1:8000"
echo "  Client:  http://localhost:5173"
echo "Then: cd services && poetry run python manage.py migrate && poetry run python manage.py seed_demo --force --link-supabase"
echo "(If API runs in compose, migrate/seed via: docker compose exec api poetry run python manage.py seed_demo --force --link-supabase)"
