#!/usr/bin/env bash
# Starts the whole app: see dev.py for what it does.
set -euo pipefail
cd "$(dirname "$0")"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "Python 3.10 or newer is required and was not found on PATH." >&2
  exit 1
fi

exec "$PY" dev.py "$@"
