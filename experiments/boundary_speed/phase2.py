import json
import numpy as np
from phase1 import roster, inputs, OUT, ROOT
from trajectory_b0b import observed
from boundary import estimate

ARMS = {
    "dimensions": (True, False),
    "extrapolation": (False, True),
    "combined": (True, True),
}


def reliable(t, aug):
    frames, geom = observed(t)
    boxes = {
        int(f): [x - w / 2, y - h, x + w / 2, y]
        for f, (x, y, w, h) in zip(frames, geom)
        if f not in aug["_display_speed"]
    }
    boxes.update({int(k): b for k, b in t.get("keys", {}).items()})
    return boxes


def physical(lines):
    y = (
        max(min(a[1], b[1]) for a, b in lines) + min(max(a[1], b[1]) for a, b in lines)
    ) / 2
    return sorted(
        lines,
        key=lambda l: (
            l[0][0] + (y - l[0][1]) * (l[1][0] - l[0][0]) / (l[1][1] - l[0][1])
        ),
    )


def run():
    results = {}
    for v, ids in roster()[0].items():
        results[v] = {}
        replay = json.loads((OUT / "phase1" / (v + ".json")).read_bytes())["riders"]
        path = ROOT / "cyclescope/data/jobs" / v / "interaction_frame_times.json"
        pts = json.loads(path.read_bytes()).get("times") if path.exists() else []
        for t, aug, m, g in inputs(v, ids):
            times = (
                pts if pts and np.all(np.diff(pts) > 0) else m.get("frame_timestamps_s")
            )
            if not times:
                times = np.arange(m["frames"]) / m["fps"]
            tid = str(t["id"])
            baseline = replay[tid]["after"]["direction_shift"]
            boxes = reliable(t, aug)
            bounds = [0, 0, m["width"], m["height"]]
            results[v][tid] = {}
            for name, flags in ARMS.items():
                hits = {}
                for k, line in enumerate(physical(g["lines"]), 1):
                    key = str(k)
                    hits[key] = (
                        (baseline[key], "inherited")
                        if key in baseline
                        else estimate(boxes, times, bounds, line, *flags)
                    )
                results[v][tid][name] = hits
    (OUT / "variants.json").write_text(json.dumps(results, allow_nan=False))


if __name__ == "__main__":
    run()
