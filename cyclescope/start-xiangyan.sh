#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")/.."
if [[ "$(git branch --show-current)" != speed ]]; then
    echo "Open the speed branch before running this launcher."
    exit 1
fi
if [[ ! -f cyclescope/hipergator.local.json ]]; then
    (set -C; echo '{"user":"xiangyan","account":"xiangyan","qos":"xiangyan","remote_root":"/blue/xiangyan/xiangyan/cyclescope_jobs","time":"04:00:00"}' > cyclescope/hipergator.local.json)
fi
export CYCLESCOPE_HPG_CONFIG="$PWD/cyclescope/hipergator.local.json"
if ! grep -Eq '"user"[[:space:]]*:[[:space:]]*"xiangyan"' "$CYCLESCOPE_HPG_CONFIG"; then
    echo "An existing account is configured. No changes made. Ask Rithika to check it."
    exit 1
fi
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
if [[ ! -f cyclescope/.venv/.installed-xiangyan || cyclescope/requirements.txt -nt cyclescope/.venv/.installed-xiangyan ]]; then
    echo "Installing CycleScope. The first download may take several minutes."
    uv pip install --python cyclescope/.venv/bin/python -r cyclescope/requirements.txt
    touch cyclescope/.venv/.installed-xiangyan
fi
if [[ ! -x cyclescope/frontend/node_modules/.bin/vite || cyclescope/frontend/package-lock.json -nt cyclescope/frontend/node_modules/.package-lock.json ]]; then
    npm --prefix cyclescope/frontend ci --no-audit --no-fund
fi
cyclescope/.venv/bin/python -c 'from cyclescope.service.hipergator import settings; import sys; sys.exit(0 if settings()["user"] == "xiangyan" else "Check the configured username.")'
bash cyclescope/connect_hipergator.sh
exec bash cyclescope/start.sh
