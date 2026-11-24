#!/bin/bash
#SBATCH --job-name=independent-frames
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/phaseB_20261118T024431Z_126f9dd5/slurm.log
set -euo pipefail
module load ffmpeg
cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/phaseB_20261118T024431Z_126f9dd5
/usr/bin/python3 worker.py
/usr/bin/python3 -m zipfile -c frames.zip frames
