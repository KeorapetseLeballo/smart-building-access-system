#!/bin/sh
set -e

echo "Waiting for database…"
python - <<'PY'
import os, time
import psycopg

url = os.environ["DATABASE_URL"]
for attempt in range(60):
    try:
        with psycopg.connect(url) as conn:
            conn.execute("SELECT 1")
        break
    except Exception as exc:
        if attempt == 59:
            raise
        print(f"DB not ready ({exc}); retrying…")
        time.sleep(1)
PY

python manage.py migrate --noinput
python manage.py seed_demo
exec "$@"
