#!/bin/bash
set -euo pipefail
CYCLESCOPE_RESEARCH_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$CYCLESCOPE_RESEARCH_ROOT"
CYCLESCOPE_RESEARCH_PYTHON="${CYCLESCOPE_RESEARCH_PYTHON:-$CYCLESCOPE_RESEARCH_ROOT/cyclescope/.venv/bin/python}"
exec "$CYCLESCOPE_RESEARCH_PYTHON" -m pipeline.scale_validation.phase_a --remote --remote-audit "$@"
