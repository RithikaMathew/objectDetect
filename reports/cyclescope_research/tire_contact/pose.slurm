#!/bin/bash
#SBATCH --job-name=cyclescope-contact
#SBATCH --account=xilei.zhao
#SBATCH --qos=xilei.zhao
#SBATCH --partition=hpg-turin
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --output=pose-%j.log

set -euo pipefail
: "${CYCLESCOPE_POSE_PYTHON:?Set the path to the Python environment with Ultralytics installed}"
export MPLCONFIGDIR="$PWD/matplotlib_cache"
"$CYCLESCOPE_POSE_PYTHON" pose_experiment.py --device 0 --epochs 8
