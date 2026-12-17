"""Offline proposals without speed labels or timing annotations."""

from extract import OUT, project, slope, np, json
from collections import Counter
from scipy.ndimage import median_filter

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


def predict(r):
    for k in ["path", "times", "labels", "display", "anchors", "baseline_labels"]:
        r[k] = {int(f): v for f, v in r[k].items()}
    r["src"] = np.float32(r["src"])
    r["guard"] = False
    live = r["live"] = {f: b for f, b in r["anchors"].items() if f not in r["stalled"]}
    out = dict(
        edge=estimate(r, r["path"]),
        inside=estimate(r, r["path"], inside=True),
        anchors=estimate(r, live),
    )
    out["threshold_only"] = estimate(r, r["path"], short)
    out["window_only"] = estimate(r, r["path"], strict, True)
    path = dict(live)
    counts = Counter()
    times = r["times"]
    frames = sorted(live)
    for i, j in zip(frames, frames[1:]):
        dt = times[j] - times[i]
        if not 0 < dt <= 0.5 or j == i + 1:
            continue
        a, b = np.array(live[i]), np.array(live[j])
        if (np.minimum(a, b)[2:] <= np.maximum(a, b)[:2]).any() and dt > 0.25:
            continue
        for f in range(i + 1, j):
            if f in r["stalled"] or not times[i] < times[f] < times[j]:
                continue
            box = a + (b - a) * (times[f] - times[i]) / dt
            d = r["display"].get(f)
            if d is not None and np.max(abs(box - d)) <= 0.15 * max(
                10, box[2] - box[0]
            ):
                path[f] = d
                counts["saved"] += 1
            else:
                path[f] = box
                counts["linear"] += 1
    r["guard"] = True
    for name, params in [
        ("complete", ()),
        ("segments", (strict, True)),
        ("smooth", (strict, True, True)),
        ("short", (short, True)),
        ("loose", (loose, True)),
    ]:
        out[name] = estimate(r, path, *params)
    if len(r["path"]) < 3:
        out["edge"]["reason"] = f"{len(r['path'])} raw positions < 3"
    elif out["edge"]["usable"] < 3:
        out["edge"]["reason"] = f"{out['edge']['usable']} in bounds and unclipped < 3"
    out["base_counts"] = dict(Counter(r["baseline_labels"].values()))
    out["counts"] = dict(Counter(r["labels"].values()))
    out["stalls"] = len(r["stalled"])
    out["interpolation"] = dict(counts)
    out["continuations"] = r["continuations"]
    return dict(video=r["video"], track=r["track"], site=r["site"], **out)


if __name__ == "__main__":
    for stage in ("dev", "baxter"):
        data = [predict(r) for r in json.loads((OUT / (stage + ".json")).read_bytes())]
        (OUT / (stage + "_results.json")).write_text(json.dumps(data, allow_nan=False))
