#!/bin/bash
#SBATCH --job-name=cyclist-crossings
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T032945Z_6fd7d394_cyclist_clips/slurm.log
set -euo pipefail
module load ffmpeg
cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T032945Z_6fd7d394_cyclist_clips
/usr/bin/python3 worker.py
/usr/bin/python3 -m zipfile -c clips.zip clips
