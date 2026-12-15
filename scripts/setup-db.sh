#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if docker info >/dev/null 2>&1; then
  echo "Starting Postgres with Docker Compose…"
  docker compose up -d
  echo "Waiting for Postgres healthcheck…"
  until docker compose exec -T db pg_isready -U sbas -d smart_building_access >/dev/null 2>&1; do
    sleep 1
  done
else
  echo "Docker is not available."
  echo "Start a PostgreSQL instance and set DATABASE_URL in .env, then re-run this script."
  exit 1
fi

npx prisma migrate deploy
npm run db:seed
echo "Database ready."
