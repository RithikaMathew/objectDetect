#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if ! command -v uv >/dev/null || ! command -v npm >/dev/null || ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null || ! command -v ssh >/dev/null; then
    if [[ "$(uname)" == Darwin ]]; then
        command -v brew >/dev/null || { echo 'Install Homebrew from https://brew.sh and run this command again.'; exit 1; }
        brew install uv node ffmpeg
    else
        sudo apt-get update
        sudo apt-get install -y curl ca-certificates openssh-client nodejs npm ffmpeg libgl1 libglib2.0-0t64
        if ! command -v uv >/dev/null; then curl -LsSf https://astral.sh/uv/install.sh | sh; fi
    fi
fi
if [[ ! -x cyclescope/.venv/bin/python ]]; then uv venv --python 3.12 cyclescope/.venv; fi
marker=cyclescope/.venv/.installed-team
if [[ -f cyclescope/.venv/.installed-xiangyan ]]; then marker=cyclescope/.venv/.installed-xiangyan; fi
if [[ ! -f "$marker" || cyclescope/requirements.txt -nt "$marker" ]]; then
    echo "Installing CycleScope. The first download may take several minutes."
    uv pip install --python cyclescope/.venv/bin/python -r cyclescope/requirements.txt
    touch "$marker"
fi
if [[ ! -x cyclescope/frontend/node_modules/.bin/vite || cyclescope/frontend/package-lock.json -nt cyclescope/frontend/node_modules/.package-lock.json ]]; then
    npm --prefix cyclescope/frontend ci --no-audit --no-fund
fi
