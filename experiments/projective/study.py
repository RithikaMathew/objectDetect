"""Offline longitudinal sensitivity study. No production writes or model fitting."""

import csv, hashlib, json, sys
from pathlib import Path
from collections import defaultdict, Counter
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from cyclescope.service import (
    gate_speed,
    speed_methods,
    speed_recovery as sr,
    recovery_motion as motion,
)
from cyclescope.service.speed_registry import ATOMIC

ORDER = [
    "track_based",
    "direction_shift",
    "pose",
    *[k for k in ATOMIC if k not in ("track_based", "direction_shift", "pose")],
]
SRC = HERE.parent / "recovery_only/results"
THRESHOLDS = {
    "relaxed": (8, 0.4, 8),
    "standard": (12, 0.6, 12),
    "strict": (20, 1.0, 20),
}


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def calibration(lines):
    src = np.float32(
        [p for k in ("1", "2") for p in sorted(lines[k], key=lambda p: p[1])]
    )
    if (
        not cv2.isContourConvex(src[[0, 1, 3, 2]])
        or min(np.linalg.norm(src[::2] - src[1::2], axis=1)) < 20
    ):
        raise ValueError("degenerate stripe geometry")
    dst = np.float32([[0, 0], [0, 1], [1, 0], [1, 1]])
    return src, dst


def project(src, dst, xy):
    h = cv2.getPerspectiveTransform(src, dst)
    q = np.c_[xy, np.ones(len(xy))] @ h.T
    if np.min(q[:, 2]) * np.max(q[:, 2]) <= 0:
        raise ValueError("projection singularity")
    return q[:, :2] / q[:, 2, None]


def slope(t, x):
    # median of slopes spanning at least a third of the sample
    i, j = np.triu_indices(len(t), 1)
    mask = t[j] - t[i] >= (t[-1] - t[0]) / 3
    return float(np.median((x[j[mask]] - x[i[mask]]) / (t[j[mask]] - t[i[mask]])))


def fit(src, dst, boxes, times, L, limits, shift=0, trim=1):
    if len(boxes) < 3:
        raise ValueError("too few positions")
    fs = np.array(sorted(boxes))
    b = np.array([boxes[f] for f in fs])
    x, y, u, v = b.T
    valid = (x > 1) & (u < 719) & (y > 1) & (v < 479) & (u > x) & (v > y)
    xy = np.c_[(x + u) / 2 + shift * (u - x), v]
    uv = project(src, dst, xy)
    keep = valid & (uv[:, 0] >= 0) & (uv[:, 0] <= 1) & (uv[:, 1] >= 0) & (uv[:, 1] <= 1)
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


def enhance(name, points, fit, L, times, base):
    # Only repair an unsupported crossing, preserving the method's own stronger event.
    own = {k: r for k, r in points.items() if r["recovery"]}
    weak = [k for k in ("1", "2") if k not in own or own[k]["basis"] != "existing"]
    if name in ("track_based", "original_box", "direction_shift"):
        weak = [k for k in ("1", "2") if k not in own or own[k]["basis"] != "existing"]
    if not weak:
        return base, "unchanged · supported", {}
    if fit.get("reason"):
        return base, fit["reason"], {}
    vel = fit["velocity"]
    hits = {
        k: float(np.interp(float(r["recovery"]), np.arange(len(times)), times))
        for k, r in own.items()
    }
    if (
        len(weak) == 2
        and len(own) < 2
        and name not in ("track_based", "original_box", "direction_shift")
    ):
        return base, "no supported method anchor", {}
    if len(weak) == 2:
        if name in ("track_based", "original_box", "direction_shift"):
            proposed = {k: ((int(k) - 1) * L - fit["offset"]) / vel for k in weak}
        else:
            # Preserve this model's timing midpoint, constrain only its recovered duration.
            mid = (hits["1"] + hits["2"]) / 2
            proposed = {"1": mid - L / (2 * vel), "2": mid + L / (2 * vel)}
    else:
        k = weak[0]
        other = "1" if k == "2" else "2"
        proposed = {k: hits[other] + (int(k) - int(other)) * L / vel}
    # Equal time-domain regularization for uncertain hits. Never replace a direct hit.
    if any(k in hits and abs(t - hits[k]) > 0.30 for k, t in proposed.items()):
        return base, "disagreement above 0.30 s", {}
    proposed = {k: (t + hits[k]) / 2 if k in hits else t for k, t in proposed.items()}
    hits.update(proposed)
    if any(
        t < 0 or t > times[-1] or t < fit["start"] - 0.30 or t > fit["end"] + 0.30
        for t in hits.values()
    ):
        return base, "extension beyond 0.30 s", {}
    if (hits["2"] - hits["1"]) * vel <= 0:
        return base, "direction conflict", {}
    speed = L / abs(hits["2"] - hits["1"]) * 15 / 22
    if not 2 <= speed <= 40:
        return base, "invalid proposed speed", {}
    return (
        speed,
        "projected",
        {
            k: float(np.interp(t, times, np.arange(len(times))))
            for k, t in proposed.items()
        },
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
            assert set(refs) == set(ATOMIC)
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
                    return fit(src, dst, boxes, times, L, limits, shift, trim)
                except ValueError as e:
                    return dict(reason=str(e))

            configs = {
                k: attempt(path, p)
                for k, p in THRESHOLDS.items()
                if stage == "dev" or k == "standard"
            }
            standard = configs["standard"]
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
            # Attach reference only after computing all candidates.
            output.append(
                dict(
                    site=rows[0]["site"],
                    video=v,
                    track=tid,
                    pair=pairs.get((v, tid), 0),
                    distance=L,
                    reference=float(refs["pose"]["reference"]),
                    predictions=results,
                    status=status,
                    frames=frames,
                    crossing_errors={
                        k + suffix: [
                            abs(
                                float(r["reference"])
                                - float(
                                    frames[k].get(r["line"], r["recovery"])
                                    if suffix
                                    else r["recovery"]
                                )
                            )
                            for r in rows
                            if r["unit"] == "frames"
                            and r["method"] == k
                            and (r["recovery"] or suffix and r["line"] in frames[k])
                        ]
                        for k in ORDER
                        for suffix in ["", "_H"]
                    },
                    configs=configs,
                    tracked=len(tracked),
                    measured=len(measured),
                    clock="PTS" if pts else "nominal",
                    trim={
                        str(p): attempt(path, (5, 0.25, 6), trim=p)
                        for p in (0.25, 0.5, 0.75, 1)
                    }
                    if stage == "dev"
                    else {},
                )
            )
    return output


def report(data):
    for typ in ["configs", "trim"]:
        for k in data[0][typ]:
            e = [
                abs(abs(r[typ][k]["velocity"]) * 15 / 22 - r["reference"])
                for r in data
                if "velocity" in r[typ][k]
            ]
            print(k, len(e), round(float(np.mean(e)), 3) if e else "-")
    for k in ORDER:
        a = [r for r in data if r["status"][k] == "projected"]
        print(k, len(a), sum(r["predictions"][k] == None for r in a))
    print(Counter(r["configs"]["standard"].get("reason", "accepted") for r in data))


if __name__ == "__main__":
    stage = sys.argv[1]
    assert stage in ["dev", "baxter"]
    freeze = HERE / "freeze.json"
    manifest = dict(
        code=digest(Path(__file__)),
        development=digest(SRC / "dev_detail.csv"),
        thresholds=json.loads(json.dumps(THRESHOLDS)),
    )
    if stage == "baxter" and json.loads(freeze.read_text()) != manifest:
        raise ValueError("development freeze mismatch")
    data = run(stage)
    report(data)
    if "--save" in sys.argv:
        if stage == "dev":
            with freeze.open("x") as f:
                json.dump(manifest, f)
        with (HERE / (stage + ".json")).open("x") as f:
            json.dump(data, f, allow_nan=False)
