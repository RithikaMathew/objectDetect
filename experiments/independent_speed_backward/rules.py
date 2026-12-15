"""Prediction rules take only one method's evidence. No annotations or peer predictions."""

from collections import Counter
import numpy as np
from scipy.ndimage import median_filter


def transition(frames, signal, method):
    pose = method == "pose"
    threshold = 0 if pose else 0.5
    audit = dict(samples=len(frames), threshold=threshold)

    def reject(reason):
        return None, dict(audit, reason=reason)

    if len(frames) < 5:
        return reject("fewer than five usable samples")
    values = median_filter(np.asarray(signal, dtype=float), size=3, mode="nearest")
    start, end = map(float, (np.median(values[:3]), np.median(values[-3:])))
    gaps = np.diff(frames)
    rising = (values[:-1] <= threshold) & (values[1:] > threshold)
    eligible = np.flatnonzero(rising & (gaps > 0) & (gaps <= 3))
    audit.update(
        start=start,
        end=end,
        maximum_gap=int(gaps.max()),
        raw_transitions=int(rising.sum()),
        supported_transitions=len(eligible),
    )
    if end <= start:
        return reject("end median does not exceed start median")
    if not rising.any():
        return reject("no upward threshold crossing")
    if not len(eligible):
        return reject("all transitions span more than three frames")
    if len(eligible) > 1:
        return reject("multiple supported transitions")
    i = eligible[0]
    change = values[i + 1] - values[i]
    if pose and abs(change) / gaps[i] > 18:
        return reject("contact jump exceeds 18 pixels per frame")
    return float(frames[i] + gaps[i] * (threshold - values[i]) / change), dict(
        audit, reason="accepted"
    )


def geometry(boxes, line, fps, method):
    if len(boxes) < 2:
        return None, dict(reason="fewer than two boxes")
    frames = sorted(boxes)
    rect = np.array([boxes[f] for f in frames])
    width = rect[:, 2] - rect[:, 0]
    pts = np.column_stack(((rect[:, 0] + rect[:, 2]) / 2, rect[:, 3]))
    a, b = np.array(line)
    u = b - a
    if method == "direction_shift":
        edge = max(1, min(8, len(frames) // 3))
        delta = np.median(pts[-edge:], axis=0) - np.median(pts[:edge], axis=0)
        if np.linalg.norm(delta) < 3:
            return None, dict(reason="insufficient motion")
        pts += 0.4 * width[:, None] * delta / np.linalg.norm(delta)
    side = (pts[:, 1] - a[1]) * u[0] - (pts[:, 0] - a[0]) * u[1]
    hits = []
    rejected = Counter()
    for i, gap in enumerate(np.diff(frames)):
        x, y = side[i : i + 2]
        if x * y > 0 or x == y:
            continue
        if method == "original_box" and gap != 1:
            rejected["nonadjacent detections"] += 1
            continue
        if method == "direction_shift" and gap > 12:
            rejected["gap exceeds 12 frames"] += 1
            continue
        if method == "track_based" and gap > 1:
            if gap > fps or np.linalg.norm(pts[i + 1] - pts[i]) > 4 * max(
                width[i : i + 2]
            ):
                rejected["gap exceeds time or displacement bound"] += 1
                continue
        frame = float(frames[i] + gap * x / (x - y))
        if not hits or abs(frame - hits[-1]) > 1e-6:
            hits.append(frame)
    if len(hits) == 1 and not rejected:
        return hits[0], dict(reason="accepted")
    reason = (
        "multiple possible brackets"
        if len(hits) + sum(rejected.values()) > 1
        else next(iter(rejected), "no bracket")
    )
    return None, dict(reason=reason, rejected=dict(rejected))


def ridge_features(boxes, line, sign):
    """Direct ridge learns a frame offset from local box geometry, without a prior."""
    f = np.array(sorted(boxes))
    if len(f) < 3:
        return f[:0], np.empty((0, 9))
    rect = np.array([boxes[i] for i in f])
    w = np.maximum(rect[:, 2] - rect[:, 0], 1)
    h = np.maximum(rect[:, 3] - rect[:, 1], 1)
    x = (rect[:, 0] + rect[:, 2]) / 2
    y = rect[:, 3]
    a, b = np.array(line)
    u = (b - a) / np.linalg.norm(b - a)
    d = sign * ((y - a[1]) * u[0] - (x - a[0]) * u[1])
    velocity = np.median(np.diff(d) / np.diff(f))
    v = max(velocity, 0.5)
    return f, np.column_stack(
        [
            d,
            d / w,
            d / h,
            d / v,
            w / v,
            h / v,
            w / h,
            np.gradient(x, f),
            np.gradient(y, f),
        ]
    )


def fit_ridge(features, offsets):
    x = np.vstack(features)
    y = np.concatenate(offsets)
    mean = x.mean(axis=0)
    scale = np.maximum(x.std(axis=0), 1e-6)
    z = (x - mean) / scale
    beta = np.linalg.solve(z.T @ z + 10 * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return mean, scale, beta, y.mean()


def ridge(boxes, line, sign, params):
    f, x = ridge_features(boxes, line, sign)
    if len(f) < 3:
        return None, dict(reason="fewer than three boxes")
    mean, scale, beta, offset = params
    estimates = f + ((x - mean) / scale) @ beta + offset
    frame = float(np.median(estimates))
    mad = float(np.median(abs(estimates - frame)))
    if not f[0] <= frame <= f[-1]:
        return None, dict(reason="outside box support", mad=mad)
    if mad > 3:
        return None, dict(
            reason="median absolute deviation exceeds three frames", mad=mad
        )
    return frame, dict(reason="accepted", mad=mad)
