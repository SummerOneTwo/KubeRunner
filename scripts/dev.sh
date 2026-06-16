#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if ! command -v uv >/dev/null 2>&1; then
  echo "Error: uv is required. Install: https://docs.astral.sh/uv/"
  exit 1
fi

if [ ! -d ".venv" ]; then
  uv venv --python 3.12
fi

uv pip install -q -r backend/requirements.txt

export PYTHONPATH="$ROOT_DIR/backend"
exec uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
