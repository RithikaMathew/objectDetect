#!/usr/bin/env bash
# Run from a fresh private directory. The production video cache is never modified.
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${PYTHON:-../../cyclescope/.venv/bin/python}"
export CYCLE_DEV_DIR="$(mktemp -d "${TMPDIR:-/tmp}/cycle-dev.XXXXXXXX")"
trap 'rm -rf -- "$CYCLE_DEV_DIR"' EXIT
"$python_bin" media_fetch.py "$CYCLE_DEV_DIR"
"$python_bin" pose_weights.py "$CYCLE_DEV_DIR"
"$python_bin" evidence.py
"$python_bin" fit_cnn.py
"$python_bin" replay.py
"$python_bin" replay.py --cnn
"$python_bin" score_independent.py
"$python_bin" tables.py
"$python_bin" order_check.py
