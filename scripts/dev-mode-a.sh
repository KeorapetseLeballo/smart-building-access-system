#!/usr/bin/env bash
# Mode A — Compose Postgres + Redis + API (Daphne) + Vite client.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export COMPOSE_PROFILES="${COMPOSE_PROFILES:-with-db}"
docker compose up --build -d
echo "Mode A up. Frontend http://localhost:5173  API http://127.0.0.1:8000"
echo "Seed runs in API entrypoint. Demo password: Password123!"
