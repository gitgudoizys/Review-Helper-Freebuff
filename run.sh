#!/usr/bin/env sh
# Start Anime Review Studio, then open http://127.0.0.1:3000
cd "$(dirname "$0")" || exit 1

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "Python was not found. Install Python 3.9 or newer and try again."
  exit 1
fi

exec "$PY" server.py
