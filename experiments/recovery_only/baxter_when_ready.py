"""One local replay after a successful connection. Only download verified job videos."""

import fcntl, hashlib, re, tempfile, os
from recovery_study import ROOT, DEST, read, json, Path
from cyclescope.service import hipergator
from live_check import run


def replay():
    marker = ROOT / "cyclescope/.share/pending-baxter.json"
    cfg = hipergator.settings()
    if not marker.exists():
        return
    with marker.open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (
            not marker.exists()
            or cfg["user"] != json.load(lock)["user"]
            or cfg["host"] != "hpg.rc.ufl.edu"
        ):
            return
        clips = Path.home() / "cycle-baxter-clips"
        clips.mkdir(mode=0o700, exist_ok=True)
        videos = sorted({r["video"] for r in read(DEST / "baxter_detail.csv")})
        for v in videos:
            if not re.fullmatch("[0-9a-f]{10}", v):
                raise ValueError(v)
            job = ROOT / "cyclescope/data/jobs" / v
            state = json.loads((job / "state.json").read_bytes())
            dest = job / "video.mp4"
            if not dest.exists():
                dest = clips / (v + ".mp4")

            def verify(p):
                with p.open("rb") as stream:
                    if (
                        hashlib.file_digest(stream, "sha256").hexdigest()
                        != state["meta"]["input_video_sha256"]
                    ):
                        raise ValueError(p)

            if not dest.exists():
                remote = state["remote"]["directory"]
                if not re.fullmatch(
                    "/orange/xiangyan/rithika/vision/cyclescope_jobs/[A-Za-z0-9_-]+/"
                    + v,
                    remote,
                ):
                    raise ValueError(v)
                with tempfile.TemporaryDirectory(dir=clips) as folder:
                    part = Path(folder) / "video.mp4"
                    hipergator.copy(cfg, remote + "/video.mp4", part, download=True)
                    verify(part)
                    os.link(part, dest)
            verify(dest)
            print("Verified", v, flush=True)
        run("baxter")
        marker.unlink()
        print("Baxter replay complete")


if __name__ == "__main__":
    replay()
