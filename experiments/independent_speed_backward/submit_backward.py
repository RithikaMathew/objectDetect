"""From the Mac, validate inputs and optionally stage a fresh HPG run."""
import argparse
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EXP = Path("experiments/independent_speed")
TIRE = Path("reports/cyclescope_research/tire_contact")
R3 = TIRE / "round3"
BASE = "/orange/xiangyan/rithika/vision"
JOB = """#!/bin/bash
#SBATCH --job-name=backward
#SBATCH --account=xiangyan
#SBATCH --qos=xiangyan
#SBATCH --partition=hpg-turin
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=backward-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export CYCLE_DEV_DIR="$PWD/clips"
"$1" -c 'import torch; assert torch.cuda.is_available(), "CUDA unavailable"'
"$1" -u experiments/independent_speed/backward_detect.py --device 0
dest=experiments/independent_speed_backward
test ! -e "$dest"
cp -R experiments/independent_speed "$dest"
cp evidence.py "$dest/"
cat "$dest/run.sh"
"""


def stage(folder):
    def link(source, dest=None):
        if not source.is_file():
            raise FileNotFoundError(source)
        target = folder / (dest or source)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source.absolute())

    for directory in (TIRE, Path("cyclescope/service")):
        for source in directory.rglob("*.py"):
            link(source)
    for pattern in ("*.py", "run.sh", "results/*.csv"):
        for source in EXP.glob(pattern):
            if source.name != "backward_detect.py":
                link(source)
    link(Path("tools/audit_cyclescope_research.py"))
    link(Path("vision3/best/test_colonial/code/eval_truth.py"))
    downloads = Path.home() / "Downloads"
    link(downloads / "backward_detect.py", EXP / "backward_detect.py")
    link(downloads / "evidence.py", Path("evidence.py"))
    design = R3 / "b2/final_evaluation_design.json"
    link(design)
    link(Path(json.loads(design.read_text())["support_upgrade"]["checkpoint"]))
    link(TIRE / "split_manifest.json")
    link(Path("cyclescope/config/timing_gates.json"))
    sys.path.insert(0, str(R3))
    import dev_guard
    allowed = dev_guard.partition()
    with (EXP / "results/crossings.csv").open() as stream:
        videos = {row["video"] for row in csv.DictReader(stream)}
    clips = Path(os.environ.get("CYCLE_DEV_DIR", Path.home() / "cycle-dev-clips"))
    for video in sorted(videos):
        dev_guard.check(video, allowed)
        job = Path("cyclescope/data/jobs") / video
        link(job / "state.json")
        local = job / "video.mp4"
        link(local if local.is_file() else clips / f"{video}.mp4", Path(f"clips/{video}.mp4"))
    (folder / "backward.slurm").write_text(JOB)
    subprocess.run(["bash", "-n", folder / "backward.slurm"], check=True)
    size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    print(f"{len(videos)} development videos, {size / 2**30:.2f} GiB total", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit", action="store_true", help="Upload and submit one GPU job")
    parser.add_argument("--python", default=BASE + "/yolo_env/bin/python", help="HPG Python path")
    args = parser.parse_args()
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        stage(folder)
        if not args.submit:
            return
        host = "rmathew1@hpg.rc.ufl.edu"
        ssh = ["ssh", "-o", "ControlMaster=auto", "-o", "ControlPersist=10m",
               "-o", "ControlPath=~/.ssh/cyclescope-%C"]
        python = shlex.quote(args.python)
        remote = subprocess.check_output(ssh + [host,
            f"test -x {python} && mktemp -d {BASE}/backward.XXXXXXXX"], text=True).strip()
        if not remote.startswith(BASE + "/backward.") or not remote.split(".")[-1].isalnum() or "/" in remote[len(BASE)+1:]:
            raise ValueError(f"Unexpected HPG directory: {remote!r}")
        print(f"HPG directory: {remote}", flush=True)
        subprocess.run(["rsync", "-rLt", "--progress", "-e", shlex.join(ssh),
                        tmp + "/", host + ":" + remote + "/"], check=True)
        subprocess.run(ssh + [host, f"cd {shlex.quote(remote)} && sbatch backward.slurm {python}"], check=True)


if __name__ == "__main__":
    main()
