#!/bin/sh
# Migrations run before anything listens, so the API never starts against a
# schema that is older than the code, and the tables the app creates at import
# time are already there.
set -eu

: "${DATABASE_URL:?DATABASE_URL is required - point it at the Postgres database}"

cd /app/backend
echo "running database migrations"
alembic upgrade head

# The API goes up in the background so the web app can start listening straight
# away: /auth is a static page that answers without the API, and a platform
# health check on it must pass while a cold database is still warming up.
echo "starting the API on 127.0.0.1:8000"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers &

echo "starting the web app on port ${PORT:-3000}"
cd /app/frontend
exec node node_modules/next/dist/bin/next start -H 0.0.0.0 -p "${PORT:-3000}"
