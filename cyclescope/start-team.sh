#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")/.."
if [[ "$(git branch --show-current)" != speed ]]; then
    echo "Open the speed branch before running this launcher." >&2
    exit 1
fi
export CYCLESCOPE_HPG_CONFIG="$PWD/cyclescope/hipergator.local.json"
if [[ $# -gt 1 ]]; then
    echo "Usage: bash cyclescope/start-team.sh [username]" >&2
    exit 2
fi
if [[ $# == 0 && ! -f "$CYCLESCOPE_HPG_CONFIG" ]]; then
    read -r -p "HiPerGator username: " user
    set -- "$user"
fi
bash cyclescope/scripts/install-local.sh
cyclescope/.venv/bin/python cyclescope/scripts/team_profile.py "$@"
orange="$(cyclescope/.venv/bin/python cyclescope/scripts/orange.py path)"
if [[ -n "$orange" ]]; then
    export CYCLESCOPE_ORANGE="$orange"
    echo "Using shared HiPerGator review storage."
    bash cyclescope/connect_hipergator.sh || echo "SSH unavailable. Only videos already on Orange or cached are available."
else
    cyclescope/.venv/bin/python cyclescope/scripts/team_network.py
    bash cyclescope/connect_hipergator.sh
fi
export CYCLESCOPE_OPEN_BROWSER=1
exec bash cyclescope/start.sh
