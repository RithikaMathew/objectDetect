#!/usr/bin/env bash
set -euo pipefail
round_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pilot_dir="$(dirname "$round_dir")"
repo_dir="$(cd "$round_dir/../../../.." && pwd)"
python_bin="${CYCLESCOPE_PYTHON:-$repo_dir/cyclescope/.venv/bin/python}"
export MPLCONFIGDIR="$pilot_dir/matplotlib_cache"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
case "${1:-report}" in
    report)
        "$python_bin" "$round_dir/write_results.py"
        ;;
    development)
        "$python_bin" "$round_dir/physical_lines.py"
        "$python_bin" "$round_dir/diagnose_pilot.py"
        "$python_bin" "$round_dir/check_pose_motion.py"
        "$python_bin" "$round_dir/final_evaluation.py"
        ;;
    first-final)
        "$python_bin" "$round_dir/final_evaluation.py" --final
        "$python_bin" "$round_dir/write_results.py"
        ;;
    *)
        printf 'Usage: %s [report|development|first-final]\n' "$0" >&2
        exit 2
        ;;
esac
