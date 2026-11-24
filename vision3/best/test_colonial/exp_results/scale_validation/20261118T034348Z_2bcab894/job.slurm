#!/bin/bash
#SBATCH --job-name=timing-line-frames
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T034348Z_2bcab894_timing_frames/slurm.log
set -euo pipefail
module load ffmpeg
cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T034348Z_2bcab894_timing_frames
/usr/bin/python3 worker.py
/usr/bin/python3 -m zipfile -c frames.zip frames
