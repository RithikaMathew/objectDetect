"""Forward-only recovery at an observed exit. Coordinates are never capped at the image."""

import numpy as np


class Reject(ValueError):
    pass


def require(test, reason):
    if not test:
        raise Reject(reason)


def estimate(boxes, times, bounds, line, rebuild, forecast):
    try:
        return recover(
            boxes,
            np.asarray(times),
            np.asarray(bounds),
            np.asarray(line, float),
            rebuild,
            forecast,
        )
    except Reject as exc:
        return None, str(exc)


def recover(boxes, times, bounds, line, rebuild, forecast):
    require(len(boxes) >= 7, "too few reliable boxes")
    frames = np.array(sorted(boxes))
    require(
        frames[0] >= 0 and frames[-1] < len(times) and np.all(np.diff(times) > 0),
        "invalid clock",
    )
    b = np.array([boxes[f] for f in frames], float)
    require(np.isfinite(b).all() and (b[:, 2:] > b[:, :2]).all(), "invalid box")
    gaps = (b - bounds) * [1, 1, -1, -1]
    interior = np.flatnonzero(gaps.min(axis=1) > 4)
    require(len(interior) > 0 and interior[-1] < len(b) - 1, "no terminal clipping")
    i = interior[-1]
    stamps = times[frames]
    idx = interior[stamps[i] - stamps[interior] <= 0.65][-15:]
    require(len(idx) >= 6, "short history")
    x = stamps[idx] - stamps[i]
    require(
        -x[0] >= 0.15 and max(np.diff(x)) <= 0.12 and stamps[i + 1] - stamps[i] <= 0.12,
        "sparse history",
    )
    size = b[idx, 2:] - b[idx, :2]
    w, h = np.median(size, axis=0)
    require(
        min(w, h) >= 8 and np.max(np.abs(size / [w, h] - 1)) <= 0.3,
        "unstable dimensions",
    )
    centers = np.column_stack((b[idx][:, [0, 2]].mean(axis=1), b[idx, 3]))
    velocity, origin = np.polyfit(x, centers, 1)
    speed = np.linalg.norm(velocity)
    require(-x[0] * speed >= 0.5 * w, "insufficient motion")
    heading = velocity / speed
    residual = np.linalg.norm(centers - origin - x[:, None] * velocity, axis=1)
    require(residual.max() <= 0.18 * w, "position residual")
    for part in (slice(0, (len(x) + 1) // 2), slice(len(x) // 2, None)):
        local = np.polyfit(x[part], centers[part], 1)[0]
        require(
            np.linalg.norm(local - velocity) <= 0.35 * speed, "velocity disagreement"
        )
    edge = gaps[i + 1].argmin()
    require((heading[edge % 2] * (1 if edge >= 2 else -1)) > 0.25, "not exiting")
    require(np.all(gaps[i + 1 :, edge] <= 4), "edge changed")
    a, z = line
    axis = z - a
    length = np.linalg.norm(axis)
    require(length > 0, "invalid gate")
    axis /= length
    normal = np.array([-axis[1], axis[0]])
    if normal @ velocity < 0:
        normal = -normal
    rate = normal @ velocity
    require(rate > 0.35 * speed, "grazing gate")
    point = origin + 0.4 * w * heading
    start = stamps[i]

    def distance(p):
        return (p - a) @ normal

    require(
        distance(point) < 0 and distance(centers[-1] + 0.4 * w * heading) < 0,
        "already past gate",
    )

    def accept(t, p, label):
        dt = t - stamps[i]
        require(0 < dt <= 0.45 and speed * dt <= 1.5 * w and t <= times[-1], "horizon")
        require(-0.5 * w <= (p - a) @ axis <= length + 0.5 * w, "outside gate support")
        require(
            (residual.max() + 0.15 * speed * dt) / rate <= 0.10, "timing uncertainty"
        )
        return float(np.interp(t, times, np.arange(len(times)))), label

    if rebuild:
        for j in range(i + 1, len(b)):
            require(stamps[j] - start <= 0.12, "clipped gap")
            left, top, right, bottom = b[j]
            L, T, R, B = gaps[j] <= 4
            require(not ((L and R) or (T and B)), "opposite edges hidden")
            require(
                0.12 * w <= right - left <= 1.3 * w
                and 0.12 * h <= bottom - top <= 1.3 * h,
                "unreliable fragment",
            )
            cx = right - w / 2 if L else left + w / 2 if R else (left + right) / 2
            p = np.array([cx, top + h if B else bottom]) + 0.4 * w * heading
            dt = stamps[j] - stamps[i]
            require(
                np.linalg.norm(p - origin - 0.4 * w * heading - velocity * dt)
                <= 0.22 * w,
                "fragment disagreement",
            )
            require(distance(p) > distance(point), "reversal")
            if distance(p) >= 0:
                u = -distance(point) / (distance(p) - distance(point))
                return accept(
                    start + u * (stamps[j] - start),
                    point + u * (p - point),
                    "dimension_reconstructed",
                )
            point, start = p, stamps[j]
    require(forecast, "no reconstructed bracket")
    wait = -distance(point) / rate
    return accept(
        start + wait,
        point + wait * velocity,
        "reconstructed_extrapolated" if rebuild else "extrapolated",
    )
