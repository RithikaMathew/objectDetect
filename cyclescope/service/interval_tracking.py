"""Read-only interval recovery. No speed labels or crossing times enter the fit."""

from pathlib import Path
import json
import numpy as np
import cv2
from . import (
    recovery_motion as motion,
    speed_recovery as sr,
    speed_methods,
    gate_speed,
    video_cache,
    repository,
)
from experiments.projective.study import project, slope, calibration
from scipy.ndimage import median_filter

D = repository.ROOT / "experiments/interval_tracking"


def cases():
    return json.loads((D.parent / "trajectory_review/unresolved.json").read_bytes())


DST = np.float32([[0, 0], [0, 1], [1, 0], [1, 1]])


def groups(r, path, inside=False):
    fs = np.array(sorted(path), int)
    stats = dict(total=len(fs), outside=0, clipped=0, usable=0)
    if not len(fs):
        return [], stats
    b = np.array([path[f] for f in fs])
    x, y, u, v = b.T
    xy = np.c_[(x + u) / 2, v]
    uv = project(r["src"], DST, xy)
    mask = (uv[:, 0] >= 0) & (uv[:, 0] <= 1)
    if inside:
        mask &= (uv[:, 1] >= 0) & (uv[:, 1] <= 1)
    good = (x > 1) & (u < 719) & (y > 1) & (v < 479) & (u > x) & (v > y)
    ids = np.flatnonzero(mask & good)
    stats.update(
        outside=int(sum(~mask)), clipped=int(sum(mask & ~good)), usable=len(ids)
    )
    if not len(ids):
        return [], stats
    t = np.array([r["times"][f] for f in fs])
    dt = np.diff(t[ids])
    parts = np.split(ids, np.flatnonzero((dt > 0.25) | (dt <= 0)) + 1)
    return [
        (fs[g], t[g], xy[g], uv[g, 0] * r["L"])
        for g in sorted(parts, key=lambda g: t[g[0]] - t[g[-1]])
    ], stats


def check(r, g, limits, smooth=False):
    frames, t, xy, z = g
    idx = np.unique(np.linspace(0, len(t) - 1, min(90, len(t))).astype(int))
    frames, t, xy, z = [v[idx] for v in g]
    n = len(t)
    sec = t[-1] - t[0] if n else 0
    ft = abs(z[-1] - z[0]) if n else 0
    anchors = sum(f in r["live"] for f in frames)
    info = dict(
        n=n,
        seconds=float(sec),
        feet=float(ft),
        mph=None,
        start=int(frames[0]) if n else None,
        end=int(frames[-1]) if n else None,
        anchor_n=anchors,
    )

    def fail(reason):
        return dict(info, reason=reason)

    count, duration, length, noise, change = limits
    if n < count:
        return fail(f"{n} < {count} positions")
    if sec < duration:
        return fail(f"{sec:.4f} < {duration} s")
    if ft < length:
        return fail(f"{ft:.3f} < {length} ft")
    if r["guard"] and anchors < max(4, count // 2):
        return fail("insufficient independent support")
    if r["guard"]:
        supported = np.array([f in r["live"] for f in frames])
        at = t[supported]
        if at[-1] - at[0] < sec * 0.7:
            return fail("anchors span under 70% of window")
        av = slope(at, z[supported])
        if abs(av / slope(t, z) - 1) > 0.1:
            return fail("anchor speed disagreement >10%")
    if smooth:
        # Local median of detrended residuals. Never shift manual keyframes.
        trend = slope(t, z) * t
        sm = trend + median_filter(z - trend, 3, mode="nearest")
        z = np.where([r["labels"].get(f) == "manual" for f in frames], z, sm)
    vel = slope(t, z)
    mph = abs(vel) * 15 / 22
    if not 2 <= mph <= 40:
        return fail("speed outside 2–40 mph")
    err = np.percentile(abs(z - vel * t - np.median(z - vel * t)), 90)
    cap = min(1.2, 0.08 * ft) * noise
    if err > cap:
        return fail(f"P90 residual {err:.4f} > {cap:.4f} ft")
    drift = max(
        abs(slope(t[j], z[j]) / vel - 1)
        for j in (slice(None, n // 2 + 1), slice(n // 2, None))
    )
    if drift > change:
        return fail(f"half slope deviation {100 * drift:.2f}% > {100 * change:g}%")
    raw = slope(t, project(r["src"], DST, xy)[:, 0] * r["L"])
    if abs(raw / vel - 1) > 0.05:
        return fail("smoothing change >5%")
    for i in range(8):
        for step in [-2, 2]:
            src = r["src"].copy()
            src.flat[i] += step
            if abs(slope(t, project(src, DST, xy)[:, 0] * r["L"]) / raw - 1) > 0.05:
                return fail("endpoint sensitivity >5%")
    return dict(info, mph=float(mph), reason="pass")


strict = (12, 0.6, 12, 1, 0.25)
short = (8, 0.4, 8, 1, 0.25)
loose = (6, 0.3, 6, 1.5, 0.4)


def estimate(r, path, limits=strict, search=False, smooth=False, inside=False):
    parts, stats = groups(r, path, inside)
    empty = (np.array([]),) * 4
    result = check(r, parts[0] if parts else empty, limits, smooth)
    if search and not result["mph"]:
        windows = []
        for g in parts:
            n = len(g[0])
            for frac in (1, 0.85, 0.7, 0.55):
                size = int(n * frac)
                if size < limits[0]:
                    continue
                for i in sorted({0, (n - size) // 2, n - size}):
                    windows.append(tuple(v[i : i + size] for v in g))
        for g in sorted(windows, key=lambda g: g[1][0] - g[1][-1]):
            candidate = check(r, g, limits, smooth)
            if candidate["mph"]:
                result = candidate
                break
    return dict(stats, **result)


def center(b):
    return np.array([(b[0] + b[2]) * 0.5, (b[1] + b[3]) * 0.5])


def follow(images, anchors, direction):
    """Re-seed at known positions. Require moving features that round-trip."""
    out = {}
    box = None
    for f in sorted(images, reverse=direction < 0):
        if f in anchors:
            box = np.array(anchors[f], float)
            points = None
            continue
        if box is None:
            continue
        prev = images[f - direction]
        img = images[f]
        if points is None or len(points) < 10:
            x, y, u, v = box.round().astype(int)
            mask = np.zeros_like(img)
            mask[max(y, 0) : v, max(x, 0) : u] = 255
            points = cv2.goodFeaturesToTrack(prev, 100, 0.01, 3, mask=mask)
        if points is None or len(points) < 5:
            box = None
            continue
        new, status, _ = cv2.calcOpticalFlowPyrLK(prev, img, points, None)
        rev, back, _ = cv2.calcOpticalFlowPyrLK(img, prev, new, None)
        delta = (new - points)[:, 0]
        keep = (
            (status[:, 0] * back[:, 0] > 0)
            & (np.linalg.norm((rev - points)[:, 0], axis=1) < 1.5)
            & (np.abs(delta[:, 0]) > 0.7)
        )
        if keep.sum() < 5:
            box = None
            continue
        med = np.median(delta[keep], axis=0)
        keep &= np.linalg.norm(delta - med, axis=1) < max(2.5, abs(med[0]) * 0.4)
        if keep.sum() < 5:
            box = None
            continue
        points = new[keep]
        step = np.median(delta[keep], axis=0)
        box += np.tile(step, 2)
        if not 0 < center(box)[0] < 720:
            box = None
            continue
        out[f] = box.tolist()
    return out


def propagate(images, anchors):
    back = follow(images, anchors, -1)
    forward = follow(images, anchors, 1)
    flow = {}
    for f in sorted(set(back) | set(forward)):
        if f in back and f in forward:
            if np.linalg.norm(center(back[f]) - center(forward[f])) > 24:
                continue
            flow[f] = np.mean([back[f], forward[f]], axis=0).tolist()
        else:
            flow[f] = back.get(f, forward.get(f))
    return flow, back, forward


def fit_path(src, length, times, path, manual):
    r = dict(
        src=src,
        L=length,
        times=times,
        guard=False,
        live=path,
        labels={f: "manual" for f in manual},
    )
    for level, limits in [("strict", strict), ("short", short), ("low", loose)]:
        result = estimate(r, path, limits, True)
        if result["mph"]:
            return dict(result, level=level)
    if result["seconds"] >= 0.6 and result["n"] >= 12 and 5.5 <= result["feet"] < 6:
        small = estimate(r, path, (12, 0.6, 5.5, 1, 0.25))
        if small["mph"]:
            return dict(small, level="adaptive")
    return dict(result, level="unavailable")


def recover(s, folder, case):
    v = case["video"]
    tid = case["track"]
    assert s["id"] == v
    if speed_methods.partition(v) == "test":
        raise ValueError("Reserved video")
    tr = next(t for t in s["tracks"] if str(t["id"]) == tid)
    gate = gate_speed.pairs(gate_speed.config(repository.ROOT, s))[0]
    src, _ = calibration(
        {
            str(i + 1): gate["lines"][j]
            for i, j in enumerate(speed_methods.physical_order(gate["lines"]))
        }
    )
    times = speed_methods.playback_pts(s["meta"], folder)
    cache = folder / "interaction_frame_times.json"
    if cache.exists():
        tt = json.loads(cache.read_bytes()).get("times")
        if tt and len(tt) == s["meta"]["frames"] and np.all(np.diff(tt) > 0):
            times = tt
    if not times:
        times = np.arange(s["meta"]["frames"]) / s["meta"]["fps"]
    marks = [tr["speed_contacts"][k + "_crossing"]["frame"] for k in ("0", "1")]
    start = max(min(marks) - 12, 0)
    end = min(max(marks) + 12, len(times) - 1)
    if end - start > 600:
        raise ValueError("Interval exceeds 600 frames")
    manual = {int(f): b for f, b in tr.get("keys", {}).items()}
    clean = dict(
        tr,
        observations=[
            o
            for o in tr.get("observations", [])
            if not any(
                str(o.get(k, 0)).lower() in ("1", "true", "yes")
                for k in ("predicted", "interpolated", "coasted")
            )
        ],
    )
    observed = motion.reliable(clean, {"_display_speed": {}})
    anchors = {
        **{int(f): b for f, *b in tr.get("tracking_boxes", [])},
        **observed,
        **manual,
    }
    stalls = sr.stagnant(anchors, s["meta"], times, set(manual)) - set(manual)
    anchors = {
        f: b for f, b in anchors.items() if start <= f <= end and f not in stalls
    }
    path = video_cache.ensure(folder, s)
    cap = cv2.VideoCapture(str(path))
    frames = {}
    try:
        cap.set(1, start)
        for f in range(start, end + 1):
            ok, image = cap.read()
            if not ok:
                raise ValueError("Interval unavailable")
            frames[f] = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    finally:
        cap.release()
    flow, back, forward = propagate(frames, anchors)
    stem = v + "-" + tid
    samfile = D / (stem + "-sam.json")
    sam = {}
    if samfile.exists():
        obj = json.loads(samfile.read_bytes())
        if obj["seed"] in anchors and np.allclose(obj["box"], anchors[obj["seed"]]):
            sam = {int(f): b for f, b in obj["boxes"].items() if start <= int(f) <= end}
    # Disable stale mask propagation if a corrected anchor contradicts it.
    for f, b in manual.items():
        if sam:
            i = min(sam, key=lambda j: abs(j - f))
            if abs(i - f) <= 2 and iou(sam[i], b) < 0.25:
                sam = {}
    detections = {}
    for f, choices in json.loads((D / (stem + ".json")).read_bytes()).items():
        i = int(f)
        ref = anchors.get(i, flow.get(i, sam.get(i)))
        if ref is None:
            continue
        valid = [
            b
            for b in choices
            if b[5] == 2
            and abs(center(b)[1] - center(ref)[1]) < 35
            and np.linalg.norm(center(b) - center(ref)) < 55
        ]
        if valid:
            detections[i] = max(
                valid,
                key=lambda b: b[4] - 0.006 * np.linalg.norm(center(b) - center(ref)),
            )[:4]
    paths = {
        "anchors": anchors,
        "backward": {**back, **anchors},
        "forward": {**forward, **anchors},
        "flow": {**flow, **anchors},
        "sam": {**sam, **anchors},
        "detector": {**detections, **anchors},
        "combined": {**flow, **sam, **detections, **anchors},
    }
    if not tr.get("deleted") and not tr.get("suppressed"):
        for k in ("sam", "detector"):
            if not (sam if k == "sam" else detections):
                paths.pop(k)
    else:
        paths = {}
        for a in s["tracks"]:
            if (
                str(a["id"]) in case["compare"]
                and not a.get("deleted")
                and not a.get("suppressed")
            ):
                paths[str(a["id"])] = {
                    f: b
                    for f, b in [(int(f), b) for f, *b in a["boxes"]]
                    + [(int(f), b) for f, b in a.get("keys", {}).items()]
                    if start <= f <= end
                }

    def fit(p):
        return fit_path(src, gate["distance_feet"], times, p, manual)

    results = {k: fit(p) for k, p in paths.items()}
    for name, result in results.items():
        if (
            result["mph"]
            and any(
                f in paths[name] and not np.allclose(b, paths[name][f])
                for f, b in manual.items()
            )
            and not name.isdigit()
        ):
            raise ValueError("Manual correction conflict")
    selected, confidence = choose(results)
    # Two paths which share detections can agree even when the independent
    # image propagators disagree substantially. Flag this before scoring.
    checks = [results.get(k, {}).get("mph") for k in ("flow", "sam")]
    if all(checks) and max(checks) / min(checks) > 1.25:
        confidence = "motion review"
    overlaps = {}
    if tr.get("deleted") or tr.get("suppressed"):
        for k, p in paths.items():
            common = set(p) & set(sam)
            overlaps[k] = (
                float(np.median([iou(sam[i], p[i]) for i in common])) if common else 0.0
            )
        selected = (
            max(overlaps, key=overlaps.get)
            if overlaps and max(overlaps.values()) > 0.3
            else None
        )
        confidence = "identity review"
    if v == "106f56e8a1" and tid == "11" and sam and not manual:
        wheel = json.loads((D / "trailer.json").read_bytes())
        points = {
            int(f): [x - 2, y - 4, x + 2, y]
            for f, (x, y) in wheel["boxes"].items()
            if int(f) in sam
        }
        paths["wheel"] = {**points, **manual}
        results["wheel"] = fit(paths["wheel"])
    labels = {
        f: "manual" if f in manual else "detector" if f in observed else "tracker"
        for f in anchors
    }
    return dict(
        labels=labels,
        video=v,
        track=tid,
        results=results,
        paths=paths,
        selected=selected,
        confidence=confidence,
        overlaps=overlaps,
        manual=list(manual),
        contacts=marks,
        lines=gate["lines"],
        counts=dict(
            back=len(back),
            forward=len(forward),
            both=len(set(back) & set(forward)),
            sam=len(sam),
            redetected=len(detections),
        ),
    )


def iou(a, b):
    overlap = np.maximum(0, np.minimum(a[2:], b[2:]) - np.maximum(a[:2], b[:2]))
    area = float(np.prod(overlap))
    return area / max(
        1.0, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - area
    )


def choose(results):
    # Favor full evidence, provided separate proposal paths agree.
    chosen = None
    names = ["combined", "sam", "flow", "detector"]
    for level in ("strict", "short", "low", "adaptive"):
        for k in names:
            a = results.get(k)
            if not a or a["level"] != level:
                continue
            if chosen is None:
                chosen = k
            if any(
                j != k
                and results.get(j, {}).get("mph")
                and abs(results[j]["mph"] / a["mph"] - 1) <= 0.15
                for j in names
            ):
                return k, level if level == "strict" else "review"
    return chosen, "review" if chosen else "missing"


from functools import lru_cache
from threading import Lock
import hashlib

_lock = Lock()
_preview = {}


def preview(folder, case, refresh):
    """Refresh on edits without changing state.json or the saved experiment."""
    with _lock:
        key = (case["video"], case["track"])
        raw = (folder / "state.json").read_bytes()
        version = hashlib.sha256(raw).hexdigest()
        if not refresh and _preview.get(key, {}).get("version") == version:
            return _preview[key]
        state = json.loads(raw)
        if state.get("research_label_only"):
            raise ValueError("Unavailable")
        result = recover(state, folder, case)
        result["version"] = version
        _preview[key] = result
        return result
