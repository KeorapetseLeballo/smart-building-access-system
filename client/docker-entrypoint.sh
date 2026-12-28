#!/bin/sh
set -e
cd /app
echo "Installing/updating npm dependencies…"
npm install
exec "$@"
