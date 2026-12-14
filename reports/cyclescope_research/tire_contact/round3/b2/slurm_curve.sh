#!/bin/bash
#SBATCH --job-name=cyclescope-b2
#SBATCH --account=xilei.zhao
#SBATCH --qos=xilei.zhao
#SBATCH --partition=hpg-b200,hpg-rtx6000,hpg-turin
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=3
#SBATCH --mem=10G
#SBATCH --time=00:16:00
#SBATCH --array=0-68%12
#SBATCH --output=curve-%A_%a.log

set -euo pipefail
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 YOLO_CONFIG_DIR="$PWD/yolo_config"
"$B2_PYTHON" -u pose_curve.py
