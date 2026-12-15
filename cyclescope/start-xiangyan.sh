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
bash cyclescope/scripts/install-local.sh
cyclescope/.venv/bin/python -c 'from cyclescope.service.hipergator import settings; import sys; sys.exit(0 if settings()["user"] == "xiangyan" else "Check the configured username.")'
bash cyclescope/connect_hipergator.sh
exec bash cyclescope/start.sh
