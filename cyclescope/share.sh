#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_dir"
exec cyclescope/.venv/bin/python cyclescope/scripts/share.py "$@"
