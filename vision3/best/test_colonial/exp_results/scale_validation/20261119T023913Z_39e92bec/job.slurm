#!/bin/bash
#SBATCH --job-name=facility-windows
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261119T023913Z_39e92bec_facility_windows/slurm.log
set -euo pipefail
module load ffmpeg
cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261119T023913Z_39e92bec_facility_windows
/usr/bin/python3 worker.py
/usr/bin/python3 -m zipfile -c clips.zip clips _SUCCESS
