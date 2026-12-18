#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")/.."
export CYCLESCOPE_HPG_CONFIG="$PWD/cyclescope/hipergator.local.json"
if [[ $# -gt 1 ]]; then
    echo "Usage: bash cyclescope/start-team.sh [username]" >&2
    exit 2
fi
if [[ $# == 0 ]] && ! grep -Eq '"user"[[:space:]]*:' "$CYCLESCOPE_HPG_CONFIG" 2>/dev/null; then
    read -r -p "HiPerGator username: " user
    set -- "$user"
fi
bash cyclescope/scripts/install-local.sh
cyclescope/.venv/bin/python cyclescope/scripts/team_profile.py "$@"
py=cyclescope/.venv/bin/python
group="${CYCLESCOPE_ORANGE_GROUP:-/Volumes/xiangyan}"
if [[ -f cyclescope/orange.local.json ]]; then
    group="$("$py" -c 'import json,pathlib; print(pathlib.Path(json.load(open("cyclescope/orange.local.json"))["root"]).parent)')"
elif [[ -n "${WSL_DISTRO_NAME:-}" && -z "${CYCLESCOPE_ORANGE_GROUP:-}" ]]; then
    group=/mnt/o/xiangyan
fi
if [[ "$(uname)" == Darwin && ! -d "$group/cyclescope-review-v1" ]]; then
    open smb://smb.rc.ufl.edu/orange/xiangyan
    echo "Connect to UF Orange in Finder. Waiting for the team library..."
    for i in {1..60}; do [[ -d "$group/cyclescope-review-v1" ]] && break; sleep 2; done
fi
[[ -s "$group/cyclescope-review-v1/team-v1.json" ]] || { echo "Mount UF Orange and check xiangyan group access."; exit 1; }
"$py" cyclescope/scripts/orange.py join "$group"
orange="$("$py" cyclescope/scripts/orange.py path)"
[[ -n "$orange" && -s "$orange/team-v1.json" ]] || { echo "Shared settings unavailable. Reconnect Orange."; exit 1; }
export CYCLESCOPE_ORANGE="$orange"
echo "Using shared HiPerGator review storage."
bash cyclescope/connect_hipergator.sh || echo "SSH unavailable. Only videos already on Orange or cached are available."
export CYCLESCOPE_OPEN_BROWSER=1
exec bash cyclescope/start.sh
