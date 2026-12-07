#!/bin/bash
#SBATCH --job-name=cyclescope-b2-pack
#SBATCH --account=xilei.zhao
#SBATCH --qos=xilei.zhao
#SBATCH --partition=hpg-b200,hpg-rtx6000,hpg-turin
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=9
#SBATCH --mem=24G
#SBATCH --time=00:16:00
#SBATCH --output=packed-%A_%a.log

set -euo pipefail
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
slot="$SLURM_ARRAY_TASK_ID"
ids=$("$B2_PYTHON" -c 'import json,sys;print(*json.load(open("packed_indices.json"))[int(sys.argv[1])])' "$slot")
pids=()
for index in $ids; do
    if [[ -s "pose_results/$index.json" ]]; then
        continue
    fi
    SLURM_ARRAY_TASK_ID="$index" YOLO_CONFIG_DIR="$PWD/yolo_config_$index" \
        "$B2_PYTHON" -u pose_curve.py > "packed_model_$index.log" 2>&1 &
    pids+=("$!")
done
rc=0
for pid in "${pids[@]}"; do
    wait "$pid" || rc=1
done
exit "$rc"
