"""Complete missing predictions only. Never save estimates into the annotation state."""

import numpy as np
from . import live_speed, speed_methods
from .recovery_motion import center, evidence, enhance, merge_display, acceptable


def augmented(state, track):
    clean = {
        k: track[k]
        for k in (
            "id",
            "source",
            "boxes",
            "keys",
            "manual_display_frames",
            "tracking_boxes",
            "observations",
        )
        if k in track
    }
    clean.setdefault("boxes", [])
    return clean, merge_display(
        state, track, clean, live_speed.display_path(state, track)
    )


def stagnant(boxes, meta, times, keys):
    """Detect terminal stalls in either direction, not a pause followed by movement."""
    if len(boxes) < 8:
        return set()
    fs = np.array(sorted(boxes))
    b = np.array([boxes[f] for f in fs])
    xy = np.array([center(v) for v in b])
    scale = np.median(b[:, 2:] - b[:, :2], axis=0)
    remove = set()
    for order in (np.arange(len(fs)), np.arange(len(fs))[::-1]):
        for edge, limit in enumerate((0, 0, meta["width"], meta["height"])):
            dim = edge % 2
            width = max(8, scale[dim])
            gap = np.abs(b[order, edge] - limit)
            away = np.flatnonzero(gap > max(5, 0.08 * width))
            if not len(away):
                continue
            i = away[-1] + 1
            run = order[i:]
            if (
                len(run) < 6
                or i < 2
                or abs(times[fs[run[-1]]] - times[fs[run[0]]]) < 0.4
            ):
                continue
            if gap[:i].max() < width:
                continue
            # A stuck tracker can jump to another fragment at the very end.
            # Search for the first sustained plateau instead of trusting the final box.
            # Estimate size before clipping, never from the repeated fragments.
            size = np.maximum(8, np.median(b[order[:i], 2:] - b[order[:i], :2], axis=0))
            loc = xy[run]
            near = (
                np.linalg.norm(loc - np.median(loc[-5:], axis=0), axis=1)
                <= 0.30 * width
            )
            moving = np.flatnonzero(~near)
            end_start = moving[-1] + 1 if len(moving) else 0
            stamps = np.asarray(times)[fs[run]]
            for pos, idx in enumerate(run):
                elapsed = np.abs(stamps[pos:] - stamps[pos])
                window = run[pos : pos + max(6, int(np.searchsorted(elapsed, 0.4)) + 1)]
                if len(window) < 6 or abs(times[fs[window[-1]]] - times[fs[idx]]) < 0.4:
                    break
                if (
                    pos != end_start
                    and np.max(np.ptp(xy[window], axis=0) / size) > 0.20
                ):
                    continue
                tail = run[pos:]
                if any(int(fs[j]) in keys for j in tail):
                    break
                if len(fs) - len(tail) >= 2:
                    remove.update(map(int, fs[tail]))
                break
    return remove


def context(track, aug, meta, gate, pts, guard=True):
    times = pts if pts else (np.arange(meta["frames"]) / meta["fps"]).tolist()
    measured, support, visible = evidence(track, aug)
    removed = (
        stagnant(support, meta, times, set(map(int, track.get("keys", {}))))
        if guard
        else set()
    )
    if removed:
        kept = sorted(set(support) - removed)
        if len(kept) >= 2:

            def keep(path):
                return {
                    f: b
                    for f, b in path.items()
                    if kept[0] <= f <= kept[-1] and f not in removed
                }

            measured, support, visible = map(keep, (measured, support, visible))
        else:
            removed = set()
    lines = {
        str(i + 1): gate["lines"][j]
        for i, j in enumerate(speed_methods.physical_order(gate["lines"]))
    }
    order = 0
    if len(support) >= 2:
        xs = np.array([center(support[f])[0] for f in sorted(support)])
        n = max(1, min(8, len(xs) // 3))
        order = np.sign(np.median(xs[-n:]) - np.median(xs[:n]))
    return (measured, support, visible, lines, times, meta, gate, order, aug), len(
        removed
    )


def complete(name, baseline, shared, signals, ctx, removed):
    measured, support, visible, lines, times, m, g, order, aug = ctx
    initial = dict(baseline)
    added = set()
    if len(initial) < 2 and len(support) >= 2:
        for k, f in shared.items():
            if k not in initial and acceptable(f, k, initial, order, m, g, times):
                initial[k] = f
                added.add(k)
    hits, labels = enhance(name, initial, ctx, signals)
    for k in added:
        labels[k] = ("shared trajectory", "low")
    return hits, labels


def describe(frame, kind, tier, ctx, removed, hit):
    measured, support, visible, lines, times, m, g, order, aug = ctx
    manual = live_speed.corrected(aug)
    if kind == "existing" and hit.get("detector_only"):
        manual = False
    if kind.endswith("forward") or kind.endswith("reverse"):
        origin = "extrapolated"
    elif support and (frame < min(support) or frame > max(support)):
        origin = "extrapolated"
    elif "interpolation" in kind or frame != round(frame) or int(frame) not in measured:
        origin = "interpolated" if support else "unverified"
    else:
        origin = "observed"
    if tier == "existing":
        tier = (
            "low"
            if hit.get("review_reason") or origin in ("extrapolated", "unverified")
            else ("high" if origin == "observed" else "medium")
        )
    if removed and kind != "existing":
        tier = "low"
    return dict(
        origin=origin,
        confidence=tier,
        assistance="human-assisted" if manual else "automatic",
        recovery=kind != "existing",
        basis=kind,
        stagnant_boxes=removed,
    )


def apply(methods, shared, signals, ctx, removed, pts):
    output = {}
    for name, original in methods.items():
        original = {str(i): dict(p) for i, p in original.items()}
        frames = {k: h["frame"] for k, h in original.items()}
        extra = {str(k): p["frame"] for k, p in shared.get(name, {}).items()}
        hits, labels = complete(name, frames, extra, signals, ctx, removed)
        result = {}
        for k, f in hits.items():
            h = original.get(
                k,
                dict(
                    frame=f,
                    pts=float(np.interp(f, np.arange(len(pts)), pts)) if pts else None,
                ),
            )
            if name == "original_box" and k in original:
                h["detector_only"] = True
            h.update(describe(f, *labels[k], ctx, removed, h))
            if h["recovery"]:
                h["review_reason"] = "Recovered crossing · verify before use"
            result[k] = h
        output[name] = result
    return output


def fresh_evidence(infer, task, state, track, baseline):
    """Cache only model evidence, never a copy of user reference marks."""
    missing = [name for name, hits in baseline.items() if len(hits) < 2]
    if not missing:
        return {}
    clean, aug = augmented(state, track)
    times = (
        task["times"]
        or (np.arange(task["meta"]["frames"]) / task["meta"]["fps"]).tolist()
    )
    shared = {}
    if aug["_display_speed"]:
        # Ask live inference to reuse the original methods only as independent
        # baselines. No supplemental detector pass on the generated trajectory.
        from candidate_model import predict_track

        direct = predict_track(
            aug,
            task["gate"]["lines"],
            task["meta"],
            task["times"],
            infer.load(infer.DESIGN)["settings"],
        )
        replay = dict(task, track=aug, saved={"direction_shift": direct})
        shared = infer.evaluate(replay)["methods"]
    signals = {}
    if any(
        name in missing
        for name in ("logistic", "line_strip", "resnet18", "pose", "ridge")
    ):
        from .recovery_images import extract

        signals = extract(
            infer,
            task["video"],
            clean,
            aug,
            task["meta"],
            task["gate"],
            task["site"],
            times,
        )
    return dict(shared=shared, signals={str(k): v for k, v in signals.items()})


def proposals(state, track, gate, folder, baseline, live):
    clean, aug = augmented(state, track)
    meta = state["meta"]
    pts = speed_methods.playback_pts(meta, folder)
    ctx, n = context(clean, aug, meta, gate, pts)
    data = (live or {}).get("recovery_evidence", {})
    shared = dict(data.get("shared", {}))
    if not (live or {}).get("recovery_evidence") and "direction_shift" not in (
        live or {}
    ).get("methods", {}):
        # This geometric estimator can run even when the original pixels are offline.
        import sys

        for folder_name in map(
            str, (speed_methods.RESEARCH, speed_methods.RESEARCH / "round3/gate_c")
        ):
            if folder_name not in sys.path:
                sys.path.insert(0, folder_name)
        from candidate_model import predict_track

        config = speed_methods.read(
            speed_methods.RESEARCH / "round3/b2/final_evaluation_design.json"
        )["settings"]

        def geometric(subject):
            return {
                str(k): hit
                for k, hit in predict_track(
                    subject, gate["lines"], meta, pts, config
                ).items()
            }

        baseline["direction_shift"] = geometric(clean)
        if aug["_display_speed"]:
            shared["direction_shift"] = geometric(aug)
    if aug["_display_speed"] and "track_based" not in shared:
        found = live_speed.estimate(
            aug, meta, gate, pts, allow_gap=True, corrections=True
        )[0]
        order = speed_methods.physical_order(gate["lines"])
        shared["track_based"] = {
            str(order.index(slot) + 1): p for slot, p in found.items()
        }
    return apply(baseline, shared, data.get("signals", {}), ctx, n, pts)


def infer_current(infer, state, track, gate, media, pts, progress=None):
    """Evaluate the original eight live estimators and retain their raw hits.
    Supplying the unmodified geometric prior skips optional detector supplementation.
    """
    clean, _ = augmented(state, track)
    meta = {k: state["meta"][k] for k in ("fps", "frames", "width", "height")}
    direct = infer.predict_track(
        clean, gate["lines"], meta, pts, infer.load(infer.DESIGN)["settings"]
    )
    task = dict(
        id=state["id"],
        protected=False,
        track=clean,
        gate=gate,
        meta=meta,
        video=str(media),
        times=pts,
        site=gate.get("name") or state.get("camera_view_name") or state.get("name", ""),
        saved={"direction_shift": direct},
    )
    inference = infer.evaluate(task, progress=progress)
    inference["recovery_evidence"] = fresh_evidence(
        infer, task, state, track, inference["methods"]
    )
    return inference
