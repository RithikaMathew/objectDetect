#!/bin/bash
#SBATCH --job-name=cyclescope-web
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=cyclescope-web-%j.log
set -euo pipefail
# Submit from the separate application checkout, not the original research code folder.
cd "${SLURM_SUBMIT_DIR}"
export DETECTOR_WEIGHTS=/orange/xiangyan/rithika/vision/vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt
export PROCESSING_WORKERS=1
export CYCLESCOPE_SERVE_FRONTEND=1
export PIPELINE_PYTHON="$PWD/cyclescope/.venv-hpg/bin/python"
"$PIPELINE_PYTHON" -c 'import torch; assert torch.cuda.is_available(), "CUDA unavailable in this allocation"'
printf 'CycleScope node: %s\nTunnel from your Mac: ssh -N -L 18000:%s:8000 rmathew1@hpg.rc.ufl.edu\nOpen http://localhost:18000\n' "$(hostname)" "$(hostname)"
exec "$PIPELINE_PYTHON" -m uvicorn cyclescope.service.main:app --host 0.0.0.0 --port 8000
