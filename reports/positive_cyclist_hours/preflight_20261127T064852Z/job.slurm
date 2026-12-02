#!/bin/bash
#SBATCH --job-name=cyclescope-source-check
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:05:00
#SBATCH --output=/orange/xiangyan/rithika/vision/cyclescope_jobs/preflight_20261127T064852Z/slurm.log
set -euo pipefail
module load ffmpeg/4.3.1
cd /orange/xiangyan/rithika/vision/cyclescope_jobs/preflight_20261127T064852Z
/orange/xiangyan/rithika/vision/yolo_env/bin/python worker.py
