"""Freeze development evaluation before scoring diagnostic Baxter."""

import csv, hashlib, json, sys
from collections import Counter, defaultdict
from scipy.ndimage import median_filter
from motion import *
from phase1 import METHODS, merge_display, gate_speed
from coverage_run import CONFIG, predict_track, physical_lines
from score import speed, references
from candidates import generate, classify


def save(name, rows):
    with (DEST / (name + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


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


def run_one(v, site, t, aug, m, g, before, phase, signals, ref, target, pts, cache):
    times = clock(v, m)
    measured, support, visible = evidence(t, aug)
    lines = {str(i): line for i, line in enumerate(physical(g["lines"]), 1)}
    order = 0
    if len(support) >= 2:
        xs = np.array([center(support[f])[0] for f in sorted(support)])
        n = max(1, min(8, len(xs) // 3))
        order = np.sign(np.median(xs[-n:]) - np.median(xs[:n]))
    ctx = measured, support, visible, lines, times, m, g, order, aug

    def mph(hits):
        if len(hits) != 2:
            return None
        return speed([hits["1"], hits["2"]], m, g, pts)

    if target is not None:
        assert abs(mph(ref) - target) < 0.001
    for name in METHODS:
        initial = phase[name]
        hits, labels = enhance(name, initial, ctx, signals)

        def row(unit, line, truth, b, a, c, source, tier):
            return dict(
                site=site,
                video=v,
                track=t["id"],
                method=name,
                unit=unit,
                line=line,
                reference=truth,
                before=b,
                shared=a,
                after=c,
                source=source,
                tier=tier,
                measured=len(measured),
                manual=len(t.get("keys", {})),
                inferred=len(aug["_display_speed"]),
                anchors=len(support),
                cache=cache,
            )

        for k, f in ref.items():
            source, tier = labels.get(k, ("unsupported", "unsupported"))
            if k in initial and before[name].get(k) != initial[k]:
                source, tier = "shared input", "unrated"
            yield row(
                "frames",
                k,
                f,
                before[name].get(k),
                initial.get(k),
                hits.get(k),
                source,
                tier,
            )
        if target is not None:
            final = mph(hits)
            if (
                final is not None
                and hits != initial
                and (final > 60 or (hits["2"] - hits["1"]) * order <= 0)
            ):
                final = None
            tier = (
                "unsupported"
                if not final
                else "existing"
                if hits == before[name]
                else "low"
                if any(q[1] == "low" for q in labels.values())
                else "unrated"
            )
            yield row(
                "mph",
                "",
                target,
                mph(before[name]),
                mph(initial),
                final,
                " / ".join(labels.get(k, ("missing",))[0] for k in lines),
                tier,
            )


def dev():
    refs = defaultdict(dict)
    for r in references("crossings"):
        refs[r["video"], r["track"]][r["line"]] = float(r["reference"])
    pairs = {(r["video"], r["track"]): r for r in references("speeds")}
    ids, allowed = roster()
    for v in ids:
        replay = json.loads((OUT / "phase1" / (v + ".json")).read_bytes())
        signals = json.loads((DEST / "signals" / (v + ".json")).read_bytes())
        for t, aug, m, g in inputs(v, ids[v]):
            assert replay["sha256"] == m["input_video_sha256"]
            tid = str(t["id"])
            r = replay["riders"][tid]
            p = pairs.get((v, tid))
            yield from run_one(
                v,
                allowed[v]["site"],
                t,
                aug,
                m,
                g,
                r["before"],
                r["after"],
                signals[tid],
                refs[v, tid],
                float(p["reference"]) if p else None,
                clock(v, m) if p and p["clock"] == "PTS" else [],
                "paired replay",
            )


def summarize(rows):
    for site in sorted(set(r["site"] for r in rows)) + ["Total"]:
        for method in METHODS:
            for unit in ("frames", "mph"):
                group = [
                    r
                    for r in rows
                    if r["method"] == method
                    and (site == "Total" or site == r["site"])
                    and r["unit"] == unit
                ]
                row = dict(site=site, method=method, unit=unit, total=len(group))
                for stage in ("before", "shared", "after"):
                    errors = np.array(
                        [
                            abs(r[stage] - r["reference"])
                            for r in group
                            if r[stage] != None
                        ]
                    )
                    row[stage] = len(errors)
                    for k, x in zip(
                        ("mae", "within1", "within2", "within3", "max"),
                        [
                            np.mean(errors),
                            *[100 * np.mean(errors <= j) for j in (1, 2, 3)],
                            np.max(errors),
                        ]
                        if len(errors)
                        else [None] * 5,
                    ):
                        row[stage + "_" + k] = round(x, 4) if x is not None else None
                row["gained"] = sum(
                    r["before"] == None and r["after"] != None for r in group
                )
                row["lost"] = sum(
                    r["before"] != None and r["after"] == None for r in group
                )
                yield row
