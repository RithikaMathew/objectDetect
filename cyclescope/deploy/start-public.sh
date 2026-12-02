#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$repo_dir"
: "${CYCLESCOPE_ACCESS_PASSWORD:?Set a private shared reviewer password (at least 16 characters)}"
export CYCLESCOPE_PUBLIC=1
export CYCLESCOPE_SERVE_FRONTEND=1
export CYCLESCOPE_ACCESS_USER="${CYCLESCOPE_ACCESS_USER:-reviewer}"
# File-based writes require ONE API process. Do not use --workers or --reload.
exec cyclescope/.venv/bin/python -m uvicorn cyclescope.service.main:app --host 127.0.0.1 --port 8000
