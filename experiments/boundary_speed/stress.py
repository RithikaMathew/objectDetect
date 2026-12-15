"""Simulated side exits. No reference times used to choose a crop."""

import numpy as np
from phase2 import ARMS, physical, reliable, estimate, inputs, roster, OUT, json, ROOT
from score import write, references, speed


def mask(boxes, bounds, line, sign, offset):
    b = np.array([boxes[f] for f in sorted(boxes)])
    w = np.median(b[:, 2] - b[:, 0])
    a, z = np.array(line)
    gate = a[0] + (np.median(b[:, 3]) - a[1]) * (z[0] - a[0]) / (z[1] - a[1])
    side = gate - sign * offset * w
    if not 0 < side < bounds[2]:
        return None
    region = bounds.copy()
    region[2 if sign > 0 else 0] = side
    visible = {}
    for f in sorted(boxes):
        x, y, u, v = boxes[f]
        left, right = max(x, region[0]), min(u, region[2])
        if right - left < 0.35 * (u - x):
            break
        visible[f] = [left, y, right, v]
    if not visible or not any(visible[f] != boxes[f] for f in visible):
        return None
    return visible, region


def predict():
    forecasts = []
    videos, allowed = roster()
    for v, ids in videos.items():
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
            base = replay[tid]["after"]["direction_shift"]
            boxes = reliable(t, aug)
            if len(boxes) < 7:
                continue
            sign = 1 if boxes[max(boxes)][0] > boxes[min(boxes)][0] else -1
            k = "2" if sign == 1 else "1"
            if k not in base:
                continue
            line = physical(g["lines"])[int(k) - 1]
            for offset in (0, 0.5):
                crop = mask(boxes, [0, 0, m["width"], m["height"]], line, sign, offset)
                if crop is None:
                    continue
                visible, bounds = crop
                for name, flags in ARMS.items():
                    f, label = estimate(visible, times, bounds, line, *flags)
                    forecasts.append(
                        (
                            v,
                            tid,
                            allowed[v]["site"],
                            offset,
                            k,
                            name,
                            base,
                            f,
                            label,
                            m,
                            g,
                            times,
                        )
                    )
    return forecasts


def main():
    forecasts = predict()
    refs = {
        (r["video"], r["track"], r["line"]): float(r["reference"])
        for r in references("crossings")
    }
    pairs = {(r["video"], r["track"]): r for r in references("speeds")}
    rows = []
    for v, tid, site, offset, k, name, base, f, label, m, g, times in forecasts:
        if (v, tid, k) not in refs:
            continue
        ref = refs[v, tid, k]
        p = pairs.get((v, tid))

        def mph(frame):
            if p and len(base) == 2:
                return speed(
                    [base[str(3 - int(k))], frame],
                    m,
                    g,
                    times if p["clock"] == "PTS" else [],
                )

        rows.append(
            dict(
                video=v,
                track=tid,
                site=site,
                offset=offset,
                line=k,
                method=name,
                label=label,
                reference=ref,
                unmasked=base[k],
                prediction=f,
                reference_mph=float(p["reference"]) if p else None,
                unmasked_mph=mph(base[k]),
                prediction_mph=mph(f),
            )
        )
    write("stress", rows)
    for offset in (0, 0.5):
        for name in ARMS:
            subset = [r for r in rows if r["offset"] == offset and r["method"] == name]
            print(offset, name, end=" ")
            for suffix in ("", "_mph"):
                for field in ("unmasked", "prediction"):
                    errors = [
                        abs(r[field + suffix] - r["reference" + suffix])
                        for r in subset
                        if r[field + suffix] != None
                    ]
                    print(
                        len(errors),
                        round(np.mean(errors), 3) if errors else "-",
                        end=" | ",
                    )
            print()


if __name__ == "__main__":
    main()
