"""Unshifted shared box geometry. No access to model outputs or labels."""

from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "boundary_speed"))
from phase1 import live_speed, ROOT, OUT, inputs, roster, TIRE, dev_guard
from phase2 import reliable, physical
from coverage_run import clock

DEST = HERE / "results"
DEST.mkdir(exist_ok=True)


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
