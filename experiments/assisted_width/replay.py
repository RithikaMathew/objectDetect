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


def fit(src, dst, boxes, times, L, limits, shift=0, trim=1, margin=0):
    if len(boxes) < 3:
        raise ValueError("too few positions")
    fs = np.array(sorted(boxes))
    b = np.array([boxes[f] for f in fs])
    x, y, u, v = b.T
    valid = (x > 1) & (u < 719) & (y > 1) & (v < 479) & (u > x) & (v > y)
    xy = np.c_[(x + u) / 2 + shift * (u - x), v]
    uv = project(src, dst, xy)
    keep = (
        valid
        & (uv[:, 0] >= 0)
        & (uv[:, 0] <= 1)
        & (uv[:, 1] >= -margin)
        & (uv[:, 1] <= 1 + margin)
    )
    t = np.asarray(times)[fs[keep]]
    z = uv[keep, 0] * L
    xy = xy[keep]
    if len(t) < 3:
        raise ValueError("outside stripe quadrilateral or clipped")
    # Do not bridge breaks in tracking.
    parts = np.split(
        np.arange(len(t)), np.where((np.diff(t) > 0.25) | (np.diff(t) <= 0))[0] + 1
    )
    idx = max(parts, key=lambda j: t[j[-1]] - t[j[0]])
    if trim < 1:
        idx = idx[: max(2, int(len(idx) * trim))]
    idx = idx[np.unique(np.linspace(0, len(idx) - 1, min(90, len(idx))).astype(int))]
    t, z, xy = t[idx], z[idx], xy[idx]
    length, duration, n = limits
    if len(t) < n:
        raise ValueError("too few continuous positions")
    if t[-1] - t[0] < duration:
        raise ValueError("short duration")
    if abs(z[-1] - z[0]) < length:
        raise ValueError("short displacement")
    vel = slope(t, z)
    intercept = np.median(z - vel * t)
    error = np.percentile(abs(z - vel * t - intercept), 90)
    if not 2 <= abs(vel) * 15 / 22 <= 40:
        raise ValueError("implausible speed")
    if error > min(1.2, 0.08 * abs(z[-1] - z[0])):
        raise ValueError("unstable trajectory")
    mid = len(t) // 2
    if (
        max(
            abs(slope(t[j], z[j]) / vel - 1)
            for j in (slice(None, mid + 1), slice(mid, None))
        )
        > 0.25
    ):
        raise ValueError("changing motion")
    # Stress individual endpoints in both axes. Sensitivity is not scale validation.
    delta = 0
    for i in range(8):
        for step in [-2, 2]:
            q = src.copy()
            q.flat[i] += step
            changed = project(q, dst, xy)[:, 0] * L
            delta = max(delta, abs(slope(t, changed) / vel - 1))
    if delta > 0.05:
        raise ValueError("endpoint sensitivity above 5%")
    return dict(
        velocity=vel,
        seconds=float(t[-1] - t[0]),
        feet=float(abs(z[-1] - z[0])),
        n=len(t),
        drift=float(delta),
        residual=float(error),
        start=float(t[0]),
        end=float(t[-1]),
        offset=float(intercept),
    )


def run(stage, margin):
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
            detector = {
                f: b for f, b in measured.items() if str(f) not in t.get("keys", {})
            }

            def attempt(boxes, limits, shift=0, trim=1):
                try:
                    return fit(src, dst, boxes, times, L, limits, shift, trim, margin)
                except ValueError as e:
                    return dict(reason=str(e))

            standard = attempt(path, THRESHOLDS["standard"])
            variants = {
                "original_box": attempt(detector, THRESHOLDS["standard"]),
                "direction_shift": attempt(path, THRESHOLDS["standard"], 0.4 * order),
            }
            results = {}
            status = {}
            frames = {}
            for k in ORDER:
                base = float(refs[k]["recovery"]) if refs[k]["recovery"] else None
                points = {
                    r["line"]: r
                    for r in rows
                    if r["method"] == k and r["unit"] == "frames"
                }
                val, why, new = enhance(
                    k, points, variants.get(k, standard), L, times, base
                )
                results[k] = base
                results[k + "_H"] = val
                status[k] = why
                frames[k] = new
            results["homography"] = (
                abs(standard["velocity"]) * 15 / 22 if "velocity" in standard else None
            )
            assert len(results) == 17
            # Independent velocity needs no crossing times. Derive diagnostic
            # line intersections only within the original time support allowance.
            hits = {}
            if "velocity" in standard:
                for j in (0, 1):
                    when = (j * L - standard["offset"]) / standard["velocity"]
                    if (
                        max(0, standard["start"] - 0.3)
                        <= when
                        <= min(times[-1], standard["end"] + 0.3)
                    ):
                        hits[str(j + 1)] = float(
                            np.interp(when, times, np.arange(len(times)))
                        )
            frames["homography"] = hits
            status["homography"] = standard.get("reason", "projected")
            output.append(
                dict(
                    site=rows[0]["site"],
                    video=v,
                    track=tid,
                    predictions=results,
                    status=status,
                    frames=frames,
                )
            )
    return output


if __name__ == "__main__":
    manifest = json.loads((HERE / "freeze.json").read_bytes())
    assert (
        digest(HERE / "study.py") == manifest["code"]
        and digest(SRC / "dev_detail.csv") == manifest["development"]
    )
    for stage in ["dev", "baxter"]:
        original = json.loads((HERE / (stage + ".json")).read_bytes())
        for width in [0, 25, 50]:
            data = run(stage, width / 100)
            assert len(data) == len(original)
            for a, b in zip(original, data):
                assert (a["video"], a["track"]) == (b["video"], b["track"])
                for k in ORDER:
                    assert a["predictions"][k] == b["predictions"][k]
                if width == 0:
                    assert a["predictions"] == b["predictions"] and a["frames"] == {
                        k: b["frames"][k] for k in ORDER
                    }, (a["video"], a["track"])
            with (OUT / f"{stage}{width}.json").open("x") as f:
                json.dump(data, f, allow_nan=False)
            print(stage, width, len(data), flush=True)
