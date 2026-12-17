"""Offline lateral sensitivity study. No production writes or model fitting."""

import json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np

OUT = Path(__file__).resolve().parent
HERE = OUT.parent / "projective"
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from cyclescope.service import (
    gate_speed,
    speed_methods,
    speed_recovery as sr,
)
from experiments.projective.study import (
    ORDER,
    SRC,
    THRESHOLDS,
    read,
    digest,
    calibration,
    project,
    slope,
    enhance,
)


def run(stage):
    pairs = (
        {}
        if stage == "dev"
        else {
            (r["video"], r["track"]): int(r["pair"]) // 2
            for r in read(
                HERE.parent / "boundary_speed/results/coverage_baxter_detail.csv"
            )
        }
    )
    records = defaultdict(lambda: defaultdict(list))
    for r in read(SRC / (stage + "_detail.csv")):
        records[r["video"]][r["track"]].append(r)
    output = []
    for v, riders in records.items():
        if speed_methods.partition(v) == "test":
            raise ValueError("sealed video")
        folder = ROOT / "cyclescope/data/jobs" / v
        s = json.loads((folder / "state.json").read_bytes())
        m = s["meta"]
        if [m["width"], m["height"]] != [720, 480]:
            raise ValueError(v)
        pts = speed_methods.playback_pts(m, folder)
        cache = folder / "interaction_frame_times.json"
        if cache.exists():
            tt = json.loads(cache.read_bytes()).get("times")
            if tt and len(tt) == m["frames"] and np.all(np.diff(tt) > 0):
                pts = tt
        gates = gate_speed.pairs(gate_speed.config(ROOT, s))
        for tid, rows in riders.items():
            refs = {r["method"]: r for r in rows if r["unit"] == "mph"}
            if not refs:
                continue
            assert set(refs) == set(ORDER)
            t = next(t for t in s["tracks"] if str(t["id"]) == tid)
            g = gates[pairs.get((v, tid), 0)]
            clean, aug = sr.augmented(s, t)
            ctx, _ = sr.context(clean, aug, m, g, pts)
            measured, support, _, lines, times, _, _, order, _ = ctx
            L = g["distance_feet"]
            src, dst = calibration(lines)
            # Tracker outputs may supplement direct evidence, never display interpolation.
            tracked = {
                int(f): b
                for f, *b in t.get("tracking_boxes", [])
                if f in support and f not in aug["_display_speed"]
            }
            path = {**tracked, **measured}
            from cyclescope.service import recovery_motion as motion

            manual = {int(k): b for k, b in t.get("keys", {}).items()}
            safe = dict(
                clean,
                observations=[
                    o
                    for o in clean.get("observations", [])
                    if not any(
                        str(o.get(k, 0)).lower() in ("1", "true", "yes")
                        for k in ("predicted", "interpolated", "coasted")
                    )
                ],
            )
            det = motion.reliable(safe, {"_display_speed": {}})
            tracker = {int(f): b for f, *b in t.get("tracking_boxes", [])}
            raw = {int(f): b for f, *b in t.get("boxes", [])}
            disp = {
                f: b
                for f, *b in aug["boxes"]
                if f in aug["_display_speed"]
                and aug["_display_speed"][f][3] != "predicted_continuation"
            }
            keys = set(manual)
            interp = {
                f: b
                for f, b in raw.items()
                if f in t.get("manual_display_frames", [])
                or t.get("source") == "manual"
            }
            anchors = {**tracker, **det, **manual}
            stalled = sr.stagnant(anchors, m, times, keys) - keys
            assert all(0 <= f < len(times) for f in anchors)
            labels = {
                f: "manual" if f in keys else "detector" if f in det else "tracker"
                for f in anchors
            }
            allframes = set(anchors) | set(disp) | set(interp) | set(path)
            output.append(
                dict(
                    site=rows[0]["site"],
                    video=v,
                    track=tid,
                    L=L,
                    src=src.tolist(),
                    times={
                        int(f): times[f]
                        for f in range(min(allframes), max(allframes) + 1)
                    },
                    path=path,
                    labels=labels,
                    anchors=anchors,
                    display={**interp, **disp},
                    stalled=list(map(int, stalled)),
                    baseline_labels={
                        f: "manual"
                        if f in keys
                        else "detector"
                        if f in measured
                        else "tracker"
                        for f in path
                    },
                    raw=len(raw),
                    continuations=sum(
                        x[3] == "predicted_continuation"
                        for x in aug["_display_speed"].values()
                    ),
                )
            )
    return output


if __name__ == "__main__":
    for stage in ["dev", "baxter"]:
        rows = run(stage)
        with (OUT / (stage + ".json")).open("x") as file:
            json.dump(rows, file, allow_nan=False, default=float)
