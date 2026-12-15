"""Stage missing development clips outside the application cache."""

from pathlib import Path
import json
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
R3 = ROOT / "reports/cyclescope_research/tire_contact/round3"
sys.path[:0] = [str(ROOT), str(R3)]
import dev_guard
from cyclescope.service import hipergator, invalid_marks


def fetch(destination):
    allowed, marks = dev_guard.load()
    videos = sorted(
        {
            r["video"]
            for r in marks
            if r["site"] != "Baxter"
            and not r["duplicate_line"]
            and r["line"] is not None
            and not invalid_marks.reference_exposure(r["video"], {"id": r["track"]})
        }
    )
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)

    def stage(video):
        dev_guard.check(video, allowed)
        folder = ROOT / "cyclescope/data/jobs" / video
        target = destination / f"{video}.mp4"
        if (folder / "video.mp4").exists() or target.exists():
            return
        state = json.loads((folder / "state.json").read_bytes())
        expected = state["meta"]["input_video_sha256"]
        tmp = target.with_suffix(".part")
        hipergator.copy(
            hipergator.settings(), allowed[video]["remote_playback"], tmp, download=True
        )
        if dev_guard.sha(tmp) != expected:
            raise ValueError(f"Playback hash mismatch for {video}")
        tmp.replace(target)
        print(video, target.stat().st_size, flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(stage, videos))


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
