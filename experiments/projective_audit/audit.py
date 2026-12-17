"""Separate evidence audit. Reuse frozen projection, eligibility and velocity checks."""

from pathlib import Path
import json, sys, csv, collections
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "projective"))
import study as old


def inspect_path(path, src, dst, times, L):
    status = {}
    if not path:
        return {}, dict(reason="too few positions", n=0, feet=0, seconds=0)
    fs = np.array(sorted(path))
    b = np.array([path[f] for f in fs])
    x, y, u, v = b.T
    xy = np.c_[(x + u) / 2, v]
    uv = old.project(src, dst, xy)
    valid = (x > 1) & (u < 719) & (y > 1) & (v < 479) & (u > x) & (v > y)
    inside = np.all((uv >= 0) & (uv <= 1), axis=1)
    for f, ok, within in zip(fs, valid, inside):
        status[int(f)] = "clipped" if not ok else "outside" if not within else "gap"
    ids = np.where(valid & inside)[0]
    if len(ids):
        tt = np.asarray(times)[fs[ids]]
        groups = np.split(
            ids, np.where((np.diff(tt) > 0.25) | (np.diff(tt) <= 0))[0] + 1
        )
        ids = max(groups, key=lambda g: times[fs[g[-1]]] - times[fs[g[0]]])
        ids = ids[
            np.unique(np.linspace(0, len(ids) - 1, min(90, len(ids))).astype(int))
        ]
        for i in ids:
            status[int(fs[i])] = "selected"
    info = dict(n=len(ids), seconds=0.0, feet=0.0)
    if len(ids):
        info.update(
            seconds=float(times[fs[ids[-1]]] - times[fs[ids[0]]]),
            feet=float(abs(uv[ids[-1], 0] - uv[ids[0], 0]) * L),
        )
    try:
        fit = old.fit(src, dst, path, times, L, old.THRESHOLDS["standard"])
        info.update(fit, mph=abs(fit["velocity"]) * 15 / 22)
    except ValueError as exc:
        info["reason"] = str(exc)
    return status, info


def trace(s, t, r, g, pts):
    clean, aug = old.sr.augmented(s, t)
    ctx, _ = old.sr.context(clean, aug, s["meta"], g, pts)
    measured, support, visible, lines, times = ctx[:5]
    src, dst = old.calibration(lines)
    L = g["distance_feet"]
    assert L == r["distance"]
    display = aug["_display_speed"]
    raw = {int(f): b for f, *b in t["boxes"]}
    keys = {int(f): b for f, b in t.get("keys", {}).items()}
    trackers = {int(f): b for f, *b in t.get("tracking_boxes", [])}
    frozen = {
        **{f: b for f, b in trackers.items() if f in support and f not in display},
        **measured,
    }
    before, initial = inspect_path(frozen, src, dst, times, L)
    prior = r["configs"]["standard"]
    consistent = (
        initial.get("reason") == prior.get("reason")
        and abs((initial.get("mph") or 0) - (r["predictions"]["homography"] or 0))
        < 1e-6
    )
    # Match true detector samples to the active geometry, never counting a coast as a detection.
    safe = dict(
        clean,
        observations=[
            o
            for o in clean.get("observations", [])
            if not any(
                str(o.get(k, 0)).lower() in ("1", "true")
                for k in ("predicted", "interpolated")
            )
        ],
    )
    observed = old.motion.reliable(safe, {"_display_speed": {}})
    path = {}
    sources = {}
    excluded = {}

    def add(f, b, kind):
        if 0 <= f < len(times) and len(b) == 4 and np.isfinite(b).all():
            path[f] = b
            sources[f] = kind

    for f, b in raw.items():
        add(f, b, "unsupported")
    expanded_boxes = {int(f): b for f, *b in aug["boxes"]}
    for f, (_, _, _, kind) in display.items():
        if f in expanded_boxes:
            add(f, expanded_boxes[f], kind)
    for f, b in trackers.items():
        if f in raw and np.allclose(raw[f], b, atol=0.01):
            add(f, b, "tracker")
    for f, b in observed.items():
        add(f, b, "detector")
    for f, b in keys.items():
        add(f, b, "manual")
    for f, b in frozen.items():
        if f not in path:
            add(f, b, "unsupported")
    for f, kind in sources.items():
        if kind == "unsupported":
            excluded[f] = "unverified / coast"
        if kind == "predicted_continuation":
            excluded[f] = "extrapolated"
    evidence = {f: b for f, b in path.items() if f not in excluded}
    for f in old.sr.stagnant(evidence, s["meta"], times, set(keys)):
        excluded[f] = "stalled"
    # Display interpolation cannot independently establish velocity. Test only
    # bracketed gaps with consistent tracker/detector motion on both sides.
    anchors = sorted(
        f
        for f in path
        if f not in excluded and sources[f] in ("detector", "manual", "tracker")
    )
    for f in path:
        if f in excluded or f in anchors:
            continue
        i = np.searchsorted(anchors, f)
        if (
            not i
            or i == len(anchors)
            or times[anchors[i]] - times[anchors[i - 1]] > 0.25
        ):
            excluded[f] = "unsupported gap"
    candidate = {f: b for f, b in path.items() if f not in excluded}
    after, info = inspect_path(candidate, src, dst, times, L)
    # Interpolated frames may refine the fit, never manufacture support.
    actual = {f: path[f] for f in anchors}
    _, check = inspect_path(actual, src, dst, times, L)
    if "mph" in info and (
        "mph" not in check or abs(info["mph"] / check["mph"] - 1) > 0.05
    ):
        info.pop("mph")
        info["reason"] = "interpolation lacks stable support"
    points = []
    for f, b in sorted(path.items()):
        x, y = (b[0] + b[2]) / 2, b[3]
        a, c = old.project(src, dst, np.array([[x, y]]))[0]
        oldbox = frozen.get(f)
        originalXY = None
        if oldbox is not None:
            ox, oy = (oldbox[0] + oldbox[2]) / 2, oldbox[3]
            ou, ov = old.project(src, dst, np.array([[ox, oy]]))[0]
            originalXY = [
                ox,
                oy,
                float(ou),
                float(ov),
                "manual" if f in keys else "detector" if f in measured else "tracker",
            ]
        points.append(
            dict(
                originalXY=originalXY,
                f=f,
                x=round(x, 3),
                y=round(y, 3),
                u=round(a, 6),
                v=round(c, 6),
                t=round(times[f], 6),
                source=sources[f],
                status=excluded.get(f, after.get(f)),
                original=before.get(f, "excluded"),
            )
        )
    return dict(
        video=r["video"],
        track=r["track"],
        site=r["site"],
        pair=r["pair"],
        distance=L,
        src=src.tolist(),
        points=points,
        original=initial,
        expanded=info,
        consistent=consistent,
        rawDetectorRows=sum(
            not o.get("point_source") and str(o.get("coasted", 0)) == "0"
            for o in t.get("observations", [])
        ),
        trackerRows=len(trackers),
        displayRows=len(display),
        frozen=r["predictions"]["homography"],
    )


def generate(stage):
    grouped = collections.defaultdict(list)
    for r in json.loads((old.HERE / (stage + ".json")).read_bytes()):
        grouped[r["video"]].append(r)
    for v, rs in grouped.items():
        assert old.speed_methods.partition(v) != "test"
        folder = old.ROOT / "cyclescope/data/jobs" / v
        s = json.loads((folder / "state.json").read_bytes())
        pts = old.speed_methods.playback_pts(s["meta"], folder)
        file = folder / "interaction_frame_times.json"
        if file.exists():
            tt = json.loads(file.read_bytes()).get("times")
            if tt and len(tt) == s["meta"]["frames"] and np.all(np.diff(tt) > 0):
                pts = tt
        gates = old.gate_speed.pairs(old.gate_speed.config(old.ROOT, s))
        for r in rs:
            t = next(t for t in s["tracks"] if str(t["id"]) == r["track"])
            yield trace(s, t, r, gates[r["pair"]], pts)


if __name__ == "__main__":
    for stage in sys.argv[1:]:
        data = list(generate(stage))
        print(stage, len(data), sum(not t["consistent"] for t in data))
        for t in data:
            a = t["expanded"]
            if t["frozen"] is None:
                print(
                    t["video"],
                    t["track"],
                    t["original"]["n"],
                    a["n"],
                    round(a["feet"], 1),
                    round(a["seconds"], 2),
                    a.get("reason", a.get("mph")),
                    dict(collections.Counter(p["source"] for p in t["points"])),
                )
        if __import__("os").getenv("SAVE_AUDIT") == "1":
            with (D / (stage + ".json")).open("x") as f:
                json.dump(data, f, allow_nan=False, separators=(",", ":"))
