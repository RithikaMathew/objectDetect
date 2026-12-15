#!/usr/bin/env bash
# Run as the dedicated non-root account on the destination after staging the workspace.
set -euo pipefail
cd "$HOME/objectDetect"
[[ "$(uname -s)" == Linux && "$EUID" != 0 ]] || { echo 'Use the Linux host account.' >&2; exit 1; }
for tool in systemctl loginctl ffmpeg ffprobe; do command -v "$tool" >/dev/null; done
[[ "$(loginctl show-user "$USER" -p Linger --value)" == yes ]] || { echo 'The host needs user lingering enabled for startup after reboot.' >&2; exit 1; }
test -s cyclescope/frontend/dist/index.html
test -s cyclescope/config/timing_gates.json
test -d cyclescope/data/jobs
cyclescope/.venv/bin/python -c 'import fastapi, uvicorn, cv2, numpy, torch, httpx'
umask 077
mkdir -p "$HOME/.config/cyclescope" "$HOME/.config/systemd/user"
envfile="$HOME/.config/cyclescope/reviewer.env"
unit="$HOME/.config/systemd/user/cyclescope.service"
if [[ ! -e "$envfile" ]]; then
  cyclescope/.venv/bin/python - "$envfile" <<'PY'
import secrets,sys
with open(sys.argv[1],'x') as stream:
    stream.write('CYCLESCOPE_ACCESS_USER=reviewer\nCYCLESCOPE_ACCESS_PASSWORD='+secrets.token_hex(24)+'\n')
PY
fi
if [[ -e "$unit" ]]; then
  cmp cyclescope/deploy/cyclescope.service "$unit"
else
  install -m 600 cyclescope/deploy/cyclescope.service "$unit"
fi
systemctl --user daemon-reload
systemctl --user enable --now cyclescope.service
echo "Local service enabled. Check the login and HTTPS routing before switching reviewers."
