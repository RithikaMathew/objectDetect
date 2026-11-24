#!/bin/bash
set -euo pipefail
CYCLESCOPE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec "$CYCLESCOPE_ROOT/cyclescope/.venv/bin/python" "$CYCLESCOPE_ROOT/cyclescope/scripts/hpg_connection.py"
