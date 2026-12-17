"""Read-only spatial extrapolation test on audited track samples."""

import cv2
import numpy as np

UNIT = np.float32([[0, 0], [0, 1], [1, 0], [1, 1]])
MODES = {
    "edge_strip": (0, np.inf),
    "full_frame": (np.inf, np.inf),
    "inside": (0, 0),
    "across25": (0, 0.25),
    "across50": (0, 0.5),
    "along25": (0.25, 0),
    "both25": (0.25, 0.25),
    "both50": (0.5, 0.5),
    "pose_across50": (0, 0.5),
    "pose_inside": (0, 0),
    "pose_both25": (0.25, 0.25),
}


def validate(src):
    a = np.float32(src)
    if (
        a.shape != (4, 2)
        or not np.isfinite(a).all()
        or (a < 0).any()
        or (a > [719, 479]).any()
    ):
        raise ValueError("Choose four points inside the frame")
    ring = a[[0, 1, 3, 2]]
    if (
        not cv2.isContourConvex(ring)
        or cv2.contourArea(ring) < 400
        or np.min(np.linalg.norm(ring - np.roll(ring, 1, axis=0), axis=1)) < 12
    ):
        raise ValueError(
            "Use a convex rectangle in A–B–D–C perimeter order, with well separated corners"
        )
    return a


def project(src, xy):
    h = cv2.getPerspectiveTransform(src, UNIT)
    q = np.c_[xy, np.ones(len(xy))] @ h.T
    ref = src @ h[2, :2] + h[2, 2]
    if not np.isfinite(q).all() or np.any(
        q[:, 2] * np.sign(ref[0]) <= 0.05 * np.max(abs(ref))
    ):
        raise ValueError("Projection too close to horizon")
    return q[:, :2] / q[:, 2, None]


def slope(t, x):
    i, j = np.triu_indices(len(t), 1)
    mask = t[j] - t[i] >= (t[-1] - t[0]) / 3
    return float(np.median((x[j[mask]] - x[i[mask]]) / (t[j[mask]] - t[i[mask]])))


def fit(r, mode, pose=None, custom=None, detail=False):
    src = validate(custom["corners"] if custom else r["src"])
    length = custom["length"] if custom else r["distance"]
    a, b = MODES[mode]
    pts = []
    for p in r["points"]:
        if p["status"] not in ("selected", "outside", "gap") or p["source"] not in (
            "manual",
            "detector",
            "tracker",
        ):
            continue
        if mode.startswith("pose"):
            if p["f"] not in pose:
                continue
            x, y, c = pose[p["f"]]
            p = dict(p, x=x, y=y, confidence=c)
        pts.append(p)
    result = dict(n=0, feet=0, seconds=0, outside=0)
    if not pts:
        return dict(result, reason="No supported points")
    xy = np.array([[p["x"], p["y"]] for p in pts])
    t = np.array([p["t"] for p in pts])
    try:
        uv = project(src, xy)
        ids = np.where(((uv >= [-a, -b]) & (uv <= [1 + a, 1 + b])).all(axis=1))[0]
        chosen = []
        if len(ids):
            dt = np.diff(t[ids])
            parts = np.split(ids, np.where((dt > 0.25) | (dt <= 0))[0] + 1)
            group = max(parts, key=lambda g: t[g[-1]] - t[g[0]])
            chosen = group[
                np.unique(
                    np.linspace(0, len(group) - 1, min(90, len(group))).astype(int)
                )
            ]
        selected = set(chosen)
        outside = ((uv < 0) | (uv > 1)).any(axis=1)
        if detail:
            result["points"] = [
                dict(
                    f=p["f"],
                    x=p["x"],
                    y=p["y"],
                    u=float(u),
                    v=float(v),
                    used=i in selected,
                    outside=bool(outside[i]),
                    source="Pose" if mode.startswith("pose") else p["source"],
                )
                for i, (p, (u, v)) in enumerate(zip(pts, uv))
            ]
        if not len(chosen):
            raise ValueError("Outside allowed area")
        t = t[chosen]
        xy = xy[chosen]
        z = uv[chosen, 0] * length
        result.update(
            n=len(t),
            feet=float(abs(z[-1] - z[0])),
            seconds=float(t[-1] - t[0]),
            outside=int(outside[chosen].sum()),
        )
        if len(t) < 12:
            raise ValueError("Fewer than 12 positions")
        if t[-1] - t[0] < 0.6:
            raise ValueError("Under 0.60 s")
        if result["feet"] < 12:
            raise ValueError("Under 12 ft")
        vel = slope(t, z)
        if not 2 <= abs(vel) * 15 / 22 <= 40:
            raise ValueError("Implausible speed")
        if np.percentile(abs(z - vel * t - np.median(z - vel * t)), 90) > min(
            1.2, 0.08 * result["feet"]
        ):
            raise ValueError("Unstable motion")
        m = len(t) // 2
        if (
            max(
                abs(slope(t[g], z[g]) / vel - 1)
                for g in (slice(None, m + 1), slice(m, None))
            )
            > 0.25
        ):
            raise ValueError("Changing motion")
        drift = 0
        for i in range(8):
            for step in (-2, 2):
                q = src.copy()
                q.flat[i] += step
                drift = max(
                    drift, abs(slope(t, project(q, xy)[:, 0] * length) / vel - 1)
                )
        if drift > 0.05:
            raise ValueError("Endpoint sensitivity above 5%")
        result.update(mph=abs(vel) * 15 / 22, drift=drift)
    except ValueError as e:
        result["reason"] = str(e)
    return result
