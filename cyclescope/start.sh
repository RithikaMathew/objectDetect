#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_dir"
if [[ -z "${CYCLESCOPE_ORANGE:-}" && -f cyclescope/orange.local.json && "${CYCLESCOPE_LOCAL_ONLY:-0}" != 1 ]]; then
    root="$(cyclescope/.venv/bin/python cyclescope/scripts/orange.py path)"
    [[ -n "$root" && -s "$root/team-v1.json" ]] || { echo "Reconnect UF Orange."; exit 1; }
    export CYCLESCOPE_ORANGE="$root"
fi
exec "$repo_dir/cyclescope/.venv/bin/python" "$repo_dir/cyclescope/scripts/dev.py"
