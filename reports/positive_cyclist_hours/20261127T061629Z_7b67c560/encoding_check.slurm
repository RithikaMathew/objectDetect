#!/bin/bash
#SBATCH --job-name=cyclescope
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --time=00:05:00
#SBATCH --output=/orange/xiangyan/rithika/vision/cyclescope_jobs/20261127T061629Z_7b67c560/retry02/encoding_check/slurm.log
set -euo pipefail
module load ffmpeg/4.3.1
cd /orange/xiangyan/rithika/vision/cyclescope_jobs/20261127T061629Z_7b67c560/retry02/encoding_check
export PYTHONUNBUFFERED=1
export DETECTOR_WEIGHTS=/orange/xiangyan/rithika/vision/vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt
export PIPELINE_PYTHON=/orange/xiangyan/rithika/vision/yolo_env/bin/python
/orange/xiangyan/rithika/vision/yolo_env/bin/python -m zipfile -e code.zip workspace
PYTHONPATH="$PWD/workspace" /orange/xiangyan/rithika/vision/yolo_env/bin/python -c 'import json; from cyclescope.service.remote_worker import prepare_video; print(json.dumps(prepare_video(".",json.load(open("request.json")))))'
