#!/usr/bin/env bash
# Print GatePass env lines from `supabase status -o env`.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if command -v supabase >/dev/null 2>&1; then
  STATUS_CMD=(supabase status -o env)
else
  echo "Supabase CLI not found. Install: https://supabase.com/docs/guides/local-development/cli/getting-started" >&2
  exit 1
fi

# shellcheck disable=SC1090
eval "$("${STATUS_CMD[@]}")"

JWT_SECRET="${JWT_SECRET:-super-secret-jwt-token-with-at-least-32-characters-long}"
API_URL="${API_URL:-http://127.0.0.1:54321}"
DB_URL="${DB_URL:-postgresql://postgres:postgres@127.0.0.1:54322/postgres}"
ANON="${ANON_KEY:-${PUBLISHABLE_KEY:-}}"
SERVICE="${SERVICE_ROLE_KEY:-${SECRET_KEY:-}}"

cat <<EOF
# --- services/.env (Mode B) ---
AUTH_PROVIDER=supabase
SUPABASE_URL=${API_URL}
SUPABASE_JWT_SECRET=${JWT_SECRET}
SUPABASE_SERVICE_ROLE_KEY=${SERVICE}
DATABASE_URL=${DB_URL}

# --- client/.env (Mode B) ---
VITE_AUTH_PROVIDER=supabase
VITE_SUPABASE_URL=${API_URL}
VITE_SUPABASE_ANON_KEY=${ANON}

# --- compose override ---
SUPABASE_JWT_SECRET=${JWT_SECRET}
SUPABASE_SERVICE_ROLE_KEY=${SERVICE}
EOF
