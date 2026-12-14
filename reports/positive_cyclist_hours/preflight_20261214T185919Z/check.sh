#!/bin/bash
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --job-name=cycle-archive-check
#SBATCH --mem=4G
#SBATCH --cpus-per-task=2
#SBATCH --time=00:15:00
#SBATCH --output=check.log
set -eo pipefail
module load ffmpeg/4.3.1
/orange/xiangyan/rithika/vision/yolo_env/bin/python worker.py
