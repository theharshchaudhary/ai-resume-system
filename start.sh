#!/usr/bin/env bash
# Mac / Linux: run with  bash start.sh
cd "$(dirname "$0")/backend" || exit 1

# Python 3.11, 3.12 or 3.13 (the AI libraries don't support 3.14 yet).
PY=""
for c in python3.12 python3.11 python3.13 python3 python; do
  if command -v "$c" >/dev/null 2>&1 &&
     "$c" -c 'import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo
  echo "  Python 3.11, 3.12 or 3.13 is needed and was not found."
  echo "  Mac:    brew install python@3.12      (or https://www.python.org/downloads/)"
  echo "  Ubuntu: sudo apt install python3.12 python3.12-venv"
  echo
  exit 1
fi

if [ ! -x venv/bin/python ]; then
  echo "Creating a private Python environment for the app (one time)..."
  if ! "$PY" -m venv venv; then
    echo "  Could not create it. On Ubuntu/Debian: sudo apt install python3-venv"
    rm -rf venv
    exit 1
  fi
fi

exec venv/bin/python launcher.py
