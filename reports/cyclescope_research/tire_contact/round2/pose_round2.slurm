#!/bin/bash
#SBATCH --job-name=cyclescope-pose2
#SBATCH --account=xilei.zhao
#SBATCH --qos=xilei.zhao
#SBATCH --partition=hpg-turin,hpg-rtx6000,hpg-b200
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:35:00
#SBATCH --output=pose2-%j.log

set -euo pipefail
export MPLCONFIGDIR="$PWD/matplotlib_cache" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
"$CYCLESCOPE_POSE_PYTHON" -u train_pose.py --checkpoint "$PWD/yolo11n-pose.pt"
cp pose_runs/fold_final/weights/last.pt pose_final.pt
