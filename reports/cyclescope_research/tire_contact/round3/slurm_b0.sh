#!/bin/bash
#SBATCH --job-name=cyclescope-b0
#SBATCH --account=xilei.zhao
#SBATCH --qos=xilei.zhao
#SBATCH --partition=hpg-turin,hpg-rtx6000,hpg-b200
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=00:20:00
#SBATCH --array=0-2
#SBATCH --output=b0-%A_%a.log

set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 YOLO_CONFIG_DIR="$PWD/yolo_config"
"$B0_PYTHON" -u recovery_worker.py --weights "$B0_WEIGHTS" --git-head "$B0_HEAD" \
   --shard "$SLURM_ARRAY_TASK_ID" --shards 3 --requests development_requests.json
