#!/usr/bin/env bash
set -euo pipefail
round_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pilot_dir="$(dirname "$round_dir")"
repo_dir="$(cd "$round_dir/../../../.." && pwd)"
python_bin="${CYCLESCOPE_PYTHON:-$repo_dir/cyclescope/.venv/bin/python}"
export MPLCONFIGDIR="$pilot_dir/matplotlib_cache"
export PYTHONPATH="$pilot_dir${PYTHONPATH:+:$PYTHONPATH}"
"$python_bin" "$round_dir/gate_a.py"
"$python_bin" "$round_dir/extract_pixels.py" "$round_dir/local_requests.json" "$round_dir/local_pixels"
if [[ ! -f "$round_dir/remote_pixels/pixels.npz" ]]; then
    "$python_bin" "$round_dir/remote_pixels.py" fetch
fi
"$python_bin" "$round_dir/report_gate_a.py"
