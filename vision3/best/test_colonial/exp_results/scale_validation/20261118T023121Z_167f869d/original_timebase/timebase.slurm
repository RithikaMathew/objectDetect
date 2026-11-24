#!/bin/bash
#SBATCH --job-name=cyclescope-timebase
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T022554Z_734f7586_originals_timebase/slurm.log
set -euo pipefail
module load ffmpeg
cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/scale_validation/20261118T022554Z_734f7586_originals_timebase
/orange/xiangyan/rithika/vision/yolo_env/bin/python timebase.py --manifest manifest.csv --out results --workers 4
