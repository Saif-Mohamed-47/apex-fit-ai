#!/bin/sh
# Migrations run before anything listens, so the API never starts against a
# schema that is older than the code, and the tables the app creates at import
# time are already there.
set -eu

: "${DATABASE_URL:?DATABASE_URL is required - point it at the Postgres database}"

cd /app/backend
echo "running database migrations"
alembic upgrade head

echo "starting the API on 127.0.0.1:8000"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' TERM INT

# The web app can answer before the API does, but its first requests would then
# fail, so wait for the API to be up (60s is generous for a cold database).
i=0
while [ "$i" -lt 60 ]; do
  if python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/docs', timeout=2).status == 200 else 1)" 2>/dev/null; then
    break
  fi
  i=$((i + 1))
  sleep 1
done

echo "starting the web app on port ${PORT:-3000}"
cd /app/frontend
exec node node_modules/next/dist/bin/next start -H 0.0.0.0 -p "${PORT:-3000}"
