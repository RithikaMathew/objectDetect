"""Generate from geometry and timestamps only. Confidence never gates the fit."""

import numpy as np
from boundary import estimate


def generate(boxes, times, bounds, line):
    times = np.asarray(times, float)
    if not len(times) or not np.isfinite(times).all() or not np.all(np.diff(times) > 0):
        return dict(reason="invalid clock")
    valid = sorted(
        f
        for f, b in boxes.items()
        if 0 <= f < len(times) and np.isfinite(b).all() and b[2] > b[0] and b[3] > b[1]
    )
    if len(valid) < 2:
        return dict(reason="fewer than two positions")
    frames = np.array(valid)
    b = np.asarray([boxes[f] for f in frames], float)
    interior = np.flatnonzero(((b - bounds) * [1, 1, -1, -1]).min(axis=1) > 4)
    full = len(interior) >= 2
    idx = interior if full else np.arange(len(b))
    centers = np.column_stack((b[:, [0, 2]].mean(axis=1), b[:, 3]))
    sizes = b[:, 2:] - b[:, :2]
    a, z = np.array(line, float)
    length = np.linalg.norm(z - a)
    if length == 0:
        return dict(reason="invalid line")
    axis = (z - a) / length
    normal = np.array([-axis[1], axis[0]])
    delta = centers[idx[-1]] - centers[idx[0]]
    if abs(delta @ normal) < 1e-7:
        return dict(reason="no net gate-normal motion")
    normal *= np.sign(delta @ normal)
    ts = times[frames]
    for view in (idx, idx[::-1]):
        end = view[-1]
        chosen = view[np.abs(ts[view] - ts[end]) <= 0.65][-15:]
        if len(chosen) < 2:
            chosen = view[-2:]
        x = ts[chosen] - ts[end]
        v, o = np.polyfit(x, centers[chosen], 1)
        speed = np.linalg.norm(v)
        rate = v @ normal
        if rate <= 1e-7:
            continue
        w, h = np.median(sizes[chosen], axis=0)
        p = o + 0.4 * w * v / speed
        dt = (a - p) @ normal / rate
        if (end == idx[-1]) != (dt >= 0):
            continue
        hit = ts[end] + dt
        if not times[0] <= hit <= times[-1]:
            continue
        along = (p + dt * v - a) @ axis
        residual = np.linalg.norm(centers[chosen] - o - x[:, None] * v, axis=1).max()
        return dict(
            frame=float(np.interp(hit, times, np.arange(len(times)))),
            kind="forward" if dt >= 0 else "reverse",
            seconds=abs(dt),
            n=len(x),
            span=np.ptp(x),
            gap=max(abs(np.diff(x))),
            dimension=np.max(abs(sizes[chosen] / [w, h] - 1)),
            residual=residual / w,
            extension=max(0, -along, along - length) / w,
            travel=abs(dt) * speed / w,
            incidence=rate / speed,
            full=full,
            uncertainty=(residual + 0.15 * speed * abs(dt)) / rate,
        )
    # A missing crossing may lie inside the support. Keep it distinct from extrapolation.
    d = (
        centers[idx] + 0.4 * sizes[idx, :1] * delta / np.linalg.norm(delta) - a
    ) @ normal
    brackets = np.flatnonzero((d[:-1] <= 0) & (d[1:] > 0))
    if len(brackets):
        j = min(brackets, key=lambda j: ts[idx[j + 1]] - ts[idx[j]])
        t = np.interp(0, d[j : j + 2], ts[idx[j : j + 2]])
        return dict(
            frame=float(np.interp(t, times, np.arange(len(times)))),
            kind="interpolation",
            seconds=0.0,
            gap=ts[idx[j + 1]] - ts[idx[j]],
            n=2,
        )
    # Local heading may be noisy. Use the full supported displacement as a last resort.
    wait = -d[0] * (ts[idx[-1]] - ts[idx[0]]) / (delta @ normal)
    t = ts[idx[0]] + wait
    if not times[0] <= t <= times[-1]:
        return dict(reason="outside recording")
    return dict(
        frame=float(np.interp(t, times, np.arange(len(times)))),
        kind="reverse" if wait < 0 else "forward",
        seconds=max(0, ts[idx[0]] - t, t - ts[idx[-1]]),
        n=2,
        fallback=True,
    )


def classify(c):
    if "frame" not in c:
        return "unsupported"
    if c.get("fallback") or c["kind"] == "interpolation" or not c["full"]:
        return "low"
    for label, limit, n, gap, dim, res, ext, travel, inc, unc in [
        ("high", 0.45, 6, 0.12, 0.3, 0.18, 0.5, 1.5, 0.35, 0.10),
        ("medium", 1.0, 4, 0.35, 0.6, 0.35, 1.5, 4, 0.20, 0.30),
    ]:
        if (
            c["seconds"] <= limit
            and c["n"] >= n
            and c["span"] >= 0.15
            and c["gap"] <= gap
            and c["dimension"] <= dim
            and c["residual"] <= res
            and c["extension"] <= ext
            and c["travel"] <= travel
            and c["incidence"] >= inc
            and c["uncertainty"] <= unc
        ):
            return label
    return "low"


def predict(boxes, times, bounds, line):
    c = generate(boxes, times, bounds, line)
    c["tier"] = classify(c)
    f, label = estimate(boxes, times, bounds, line, False, True)
    c.update(strict=f, first_check=label)
    return c
