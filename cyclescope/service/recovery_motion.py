"""Runtime recovery kernels adapted from the frozen shared_motion study.
No reference labels, saved results or experiment imports are used here.
"""

import numpy as np
from scipy.ndimage import median_filter
from . import live_speed, speed_methods


def observed(track):
    # Repository observation frames have a known one-frame offset in some clips.
    # Resolve it from the recorded box geometry before excluding coasts and edits.
    source = {int(f): np.array(b, float) for f, *b in track.get("boxes", [])}
    entries = []
    for item in track.get("observations", []):
        if (
            str(item.get("coasted", 0)) != "0"
            or item.get("point_source")
            or "track_id" not in item
        ):
            continue
        try:
            f = int(item["frame"])
            geom = np.array(
                [float(item[k]) for k in ("foot_x", "foot_y", "box_w", "box_h")]
            )
        except (KeyError, ValueError, TypeError):
            continue
        entries.append((f, geom))
    boxes = {}
    for f, geom in entries:
        matches = [
            (
                np.linalg.norm(
                    np.array([(b[0] + b[2]) / 2, b[3], b[2] - b[0], b[3] - b[1]]) - geom
                ),
                k,
            )
            for k in (f - 1, f, f + 1)
            if (b := source.get(k)) is not None
        ]
        if matches:
            error, k = min(matches)
            if error <= 2:
                boxes[k] = geom
    if not boxes:
        return np.array([], int), np.empty((0, 4), float)
    frames = np.array(sorted(boxes))
    return frames, np.array([boxes[f] for f in frames])


def reliable(t, aug):
    frames, geom = observed(t)
    boxes = {
        int(f): [x - w / 2, y - h, x + w / 2, y]
        for f, (x, y, w, h) in zip(frames, geom)
        if f not in aug["_display_speed"]
    }
    boxes.update({int(k): b for k, b in t.get("keys", {}).items()})
    return boxes


def merge_display(state, t, clean, extra):
    """Share displayed geometry without promoting estimates to detector observations."""
    path = (
        state.get("analysis", {}).get("assisted_paths", {}).get(str(t["id"]))
        or t.get("assisted_path")
        or {}
    )
    tops = {
        f: y for f, x, y, u, b in (t.get("display_gap_proposal") or {}).get("boxes", [])
    }
    tips = {p["frame"]: p["box"] for p in path.get("points", [])}
    raw = {f: b for f, *b in t.get("boxes", [])}
    keys = {int(k): v for k, v in t.get("keys", {}).items()}
    last = (path.get("anchor_frames") or [None])[-1]
    anchor = keys.get(last) or raw.get(last)
    for f, (x, y, w, kind) in extra.items():
        if not 0 <= f < state["meta"]["frames"] or f in keys:
            raise ValueError(f)
        if kind == "estimated_gap":
            top = tops[f]
        else:
            _, top, _, bottom = tips[f]
            if kind == "predicted_continuation" and anchor:
                top = max(0, (top + bottom - anchor[3] + anchor[1]) / 2)
        raw[f] = [x - w / 2, top, x + w / 2, y]
    raw.update(keys)
    return dict(
        clean, boxes=[[f, *b] for f, b in sorted(raw.items())], _display_speed=extra
    )


def speed(frames, m, g, pts):
    if any(f is None or not 0 <= f < m["frames"] for f in frames):
        return None
    if pts and max(frames) >= len(pts):
        return None
    a, b = (
        np.interp(frames, np.arange(len(pts)), pts)
        if pts
        else np.array(frames) / m["fps"]
    )
    dt = abs(a - b)
    return g["distance_feet"] * 3600 / (5280 * dt) if dt > 1 / m["fps"] else None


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


def evidence(t, aug):
    measured = reliable(t, aug)
    visible = {f: b for f, *b in aug["boxes"] if b[2] > b[0] and b[3] > b[1]}
    valid = {f for f, _ in live_speed.anchors(aug)}
    supported = {
        f: b
        for f, b in visible.items()
        if f in valid and f not in aug["_display_speed"]
    }
    supported.update(measured)
    return measured, supported, visible


def center(b):
    return np.array([(b[0] + b[2]) / 2, b[3]])


def crossing(boxes, line, times, method="track"):
    if len(boxes) < 2:
        return None
    frames = sorted(boxes)
    ts = np.asarray(times)[frames]
    a, z = np.array(line, float)
    axis = z - a
    normal = np.array([-axis[1], axis[0]]) / np.linalg.norm(axis)
    pts = np.array([center(boxes[f]) for f in frames])
    d = (pts - a) @ normal
    count = max(1, min(6, len(ts) // 3))
    delta = np.median(d[-count:]) - np.median(d[:count])
    if abs(delta) < 1:
        return None
    d *= np.sign(delta)
    pairs = np.where((d[:-1] <= 0) & (d[1:] >= 0) & (np.diff(d) > 0))[0]
    if len(pairs):
        j = min(pairs, key=lambda j: ts[j + 1] - ts[j])
        hit = np.interp(0, d[j : j + 2], ts[j : j + 2])
        kind = "interpolation"
    else:
        sel = np.arange(len(ts)) if np.all(d < 0) else np.arange(len(ts))[::-1]
        j = sel[-1]
        local = sel[abs(ts[sel] - ts[j]) <= 0.65][-14:]
        if len(local) < 2:
            local = sel[-2:]
        if method == "box":
            local = local[-2:]
        x = ts[local] - ts[j]
        v, b = np.polyfit(x, d[local], 1)
        if v <= 0 or -b / v * (1 if j else -1) < 0:
            v = (d[-1] - d[0]) / (ts[-1] - ts[0])
            b = d[j]
        if v <= 0:
            return None
        hit = ts[j] - b / v
        kind = (
            "forward" if hit > ts[-1] else "reverse" if hit < ts[0] else "interpolation"
        )
    if not times[0] <= hit <= times[-1]:
        return None
    return float(np.interp(hit, times, np.arange(len(times)))), kind


def box_at(f, boxes, times):
    if f in boxes:
        return boxes[f], "saved"
    fs = sorted(boxes)
    if len(fs) < 2:
        return None, None
    i = np.searchsorted(fs, f)
    if 0 < i < len(fs):
        a, b = fs[i - 1 : i + 1]
        u = (times[f] - times[a]) / (times[b] - times[a])
        return (
            (1 - u) * np.array(boxes[a]) + u * np.array(boxes[b])
        ).tolist(), "interpolation"
    use = fs[:10] if i == 0 else fs[-10:]
    stamps = np.asarray(times)[use] - times[f]
    coords = np.array([boxes[k] for k in use])
    x, y = np.polyfit(stamps, [center(b) for b in coords], 1)[1]
    w, h = np.median(coords[:, 2:] - coords[:, :2], axis=0)
    return [x - w / 2, y - h, x + w / 2, y], "reverse" if i == 0 else "forward"


def series_hit(name, r, times):
    # Extrapolate only a signal moving through the method's own physical zero.
    seq = r.get(name, [])
    if name == "ridge":
        return (seq, "neutral residual") if seq else None
    if len(seq) < 2:
        return None
    f = np.array([int(row[0]) for row in seq])
    y = np.array([row[1] for row in seq])
    if name != "pose":
        y -= 0.5
    y = median_filter(y, size=3, mode="nearest")
    x = np.asarray(times)[f]
    brackets = np.where((y[:-1] <= 0) & (y[1:] >= 0) & (np.diff(y) > 0))[0]
    if len(brackets):
        i = min(brackets, key=lambda i: abs(f[i] - r["neutral"]))
        when = np.interp(0, y[i : i + 2], x[i : i + 2])
        kind = "interpolation"
    else:
        if not (np.all(y < 0) or np.all(y > 0)):
            return None
        part = slice(-8, None) if y[-1] < 0 else slice(0, 8)
        j = -1 if y[-1] < 0 else 0
        slope, offset = np.polyfit(x[part] - x[j], y[part], 1)
        if slope <= 1e-6 or (offset > 0) != (j == 0):
            return None
        when = x[j] - offset / slope
        kind = "forward" if j == -1 else "reverse"
    if not times[0] <= when <= times[-1]:
        return None
    return float(np.interp(when, times, np.arange(len(times)))), kind


def propagate(frame, source, target, boxes, times):
    """Estimate this model's contact offset from its own hit, then move that
    point along the box path, scaling the offset with local box width."""
    if len(boxes) < 2:
        return None
    fs = sorted(boxes)
    vector = center(boxes[fs[-1]]) - center(boxes[fs[0]])
    if np.linalg.norm(vector) < 1:
        return None
    heading = vector / np.linalg.norm(vector)
    lo, hi = int(np.floor(frame)), int(np.ceil(frame))
    b0, _ = box_at(lo, boxes, times)
    b1, _ = box_at(hi, boxes, times)
    box = np.array(b0) + (frame - lo) * (np.array(b1) - b0)
    a, z = np.array(source)
    n = (z - a)[::-1] * [1, -1]
    denom = (n @ heading) * (box[2] - box[0])
    if abs(denom) < 1e-7:
        return None
    frac = ((a - center(box)) @ n) / denom
    moved = {}
    for f, b in boxes.items():
        dx, dy = heading * frac * (b[2] - b[0])
        moved[f] = np.array(b) + [dx, dy, dx, dy]
    return crossing(moved, target, times)


def acceptable(f, k, hits, order, m, g, times):
    if f is None or not np.isfinite(f) or not 0 <= f < m["frames"]:
        return False
    other = str(3 - int(k))
    if other not in hits:
        return True
    pair = {**hits, k: f}
    if (pair["2"] - pair["1"]) * order <= 0:
        return False
    if not g.get("distance_feet"):
        return True
    mph = speed(list(pair.values()), m, g, times)
    return bool(mph and 0 < mph <= 60)


def near_gate(frame, boxes, line, times):
    # A projected signal must coincide with physical support near the gate.
    # Use the full trajectory's normal speed to guard near-zero local slope.
    if len(boxes) < 2 or not 0 <= frame <= len(times) - 1:
        return False
    fs = sorted(boxes)
    a, z = np.asarray(line)
    normal = (z - a)[::-1] * [1, -1] / np.linalg.norm(z - a)
    dist = np.array([(center(boxes[i]) - a) @ normal for i in fs])
    ts = np.asarray(times)[fs]
    w = np.median([boxes[i][2] - boxes[i][0] for i in fs])
    t = np.interp(frame, np.arange(len(times)), times)
    velocity = (dist[-1] - dist[0]) / (ts[-1] - ts[0])
    delta = t - np.clip(t, ts[0], ts[-1])
    return abs(np.interp(t, ts, dist) + delta * velocity) <= 1.5 * w


def enhance(name, initial, ctx, signals):
    measured, support, visible, lines, times, m, g, order, aug = ctx
    hits = dict(initial)
    labels = {k: ("existing", "existing") for k in hits}
    boxes = measured if len(measured) >= 2 else support
    if len(support) < 2:
        return hits, labels
    for k, line in lines.items():
        if k in hits:
            continue
        candidates = []
        if name == "direction_shift":
            c = generate(boxes, times, [0, 0, m["width"], m["height"]], line)
            if "frame" in c:
                candidates.append(
                    (
                        c["frame"],
                        c["kind"],
                        classify(c) if len(measured) >= 2 else "low",
                    )
                )
        elif name in ("original_box", "track_based"):
            # Original's recovery uses adjacent measured boxes. Require detector evidence.
            if name == "original_box":
                if not live_speed.anchors(aug, corrections=False):
                    continue
                paths = [(measured, "box"), (support, "box")]
            else:
                expanded = {
                    **{f: b for f, b in visible.items() if f in aug["_display_speed"]},
                    **support,
                }
                paths = [(expanded, "track"), (support, "track")]
            for path, mode in paths:
                hit = crossing(path, line, times, mode)
                if hit:
                    candidates.append((*hit, "low"))
        else:
            hit = series_hit(name, signals.get(k, {}), times)
            if hit:
                candidates.append((*hit, "low"))
            if (
                name != "ridge"
                and (not hit or hit[1] != "interpolation")
                and len(initial) == 1
            ):
                other = next(iter(initial))
                transferred = propagate(
                    initial[other], lines[other], line, support, times
                )
                if transferred:
                    candidates.insert(
                        0,
                        (
                            transferred[0],
                            "own opposite gate + " + transferred[1],
                            "low",
                        ),
                    )
        for frame, kind, tier in candidates:
            if acceptable(frame, k, hits, order, m, g, times) and (
                name == "direction_shift" or near_gate(frame, support, line, times)
            ):
                hits[k] = frame
                labels[k] = (kind, tier)
                break
    if (
        name not in ("original_box", "track_based", "direction_shift")
        and len(hits) == 1
    ):
        other = next(iter(hits))
        k = str(3 - int(other))
        hit = propagate(hits[other], lines[other], lines[k], support, times)
        if (
            hit
            and acceptable(hit[0], k, hits, order, m, g, times)
            and near_gate(hit[0], support, lines[k], times)
        ):
            hits[k] = hit[0]
            labels[k] = ("own opposite gate + " + hit[1], "low")
    return hits, labels
