"""Use the round-two fold checkpoints recorded in the development training ledger."""

import json
import shlex
import sys
from pathlib import Path
from media_fetch import R3, dev_guard, hipergator


def stage(directory):
    dev_guard.partition()
    source = R3.parent / "round2"
    remote = json.loads((source / "pose_job.json").read_text())["remote"]
    runs = json.loads((source / "pose_development.json").read_text())["runs"]
    cfg = hipergator.settings()
    for fold in range(3):
        path = runs[str(fold)]["weights"]
        if path != f"pose_runs/fold_{fold}/weights/last.pt":
            raise ValueError("Unexpected pose checkpoint")
        src = remote + "/" + path
        dest = directory / f"pose-{fold}.pt"
        expected = hipergator.ssh(cfg, "sha256sum " + shlex.quote(src)).split()[0]
        hipergator.copy(cfg, src, dest, download=True)
        if dev_guard.sha(dest) != expected:
            raise ValueError("Checkpoint mismatch")
        print(fold, expected, flush=True)


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
