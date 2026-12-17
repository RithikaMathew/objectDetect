"""Conservative time index. Preserve boundary context for entry/exit and velocity fits."""

from bisect import bisect_right
from . import gate_speed, interaction_settings as settings


def visible(t):
    return not t.get("deleted") and not t.get("suppressed")


def timestamps(track, times):
    frames = set()
    for row in gate_speed.observed(track):
        if any(
            str(row.get(k, 0)).lower() in ("1", "true", "yes")
            for k in ("coasted", "predicted", "interpolated")
        ):
            continue
        try:
            frames.add(int(row["frame"]) - 1)
        except (KeyError, ValueError, TypeError, OverflowError):
            continue
    for key in track.get("keys", {}):
        try:
            frames.add(int(key))
        except (ValueError, TypeError, OverflowError):
            continue
    return sorted(times[f] for f in frames if 0 <= f < len(times))


def near(rows, other, context):
    # Exact pair check after validating dimensions and timestamps.
    i = j = 0
    while i < len(rows) and j < len(other):
        delta = rows[i]["t"] - other[j]["t"]
        if abs(delta) <= context + 1e-6:
            return True
        if delta < 0:
            i += 1
        else:
            j += 1
    return False


def intervals(rows):
    runs = []
    for point in rows:
        if not runs or runs[-1]["run"] != point["run"]:
            runs.append(dict(run=point["run"], first=point["frame"], start=point["t"]))
        runs[-1].update(last=point["frame"], end=point["t"])
    return runs


def select(state, times, context, *, continuation=0, diagnostics=None):
    types = (state.get("interaction_settings") or {}).get(
        "pair_types", settings.DEFAULT_TYPES
    )
    tracks = [t for t in state["tracks"] if visible(t)]
    subjects = sorted(
        stamp
        for t in tracks
        if t["cls"] in ("cyclist", "person") and t["cls"] + "_vehicle" in types
        for stamp in timestamps(t, times)
    )
    # Preliminary reconstruction screen must also allow interpolation across
    # gaps of up to two seconds. The derived samples are screened again exactly.
    margin = context + (2 + 2 * continuation if continuation else 0)
    kept, skipped = [], 0
    closest = None
    for t in tracks:
        if t["cls"] in settings.VEHICLES:
            stamps = timestamps(t, times)
            if stamps and subjects:
                gap = float("inf")
                for stamp in stamps:
                    i = bisect_right(subjects, stamp)
                    if i:
                        gap = min(gap, stamp - subjects[i - 1])
                    if i < len(subjects):
                        gap = min(gap, subjects[i] - stamp)
                    if gap <= margin + 1e-6:
                        break
                if gap > margin + 1e-6:
                    skipped += 1
                    closest = gap if closest is None else min(closest, gap)
                    continue
            elif not subjects:
                skipped += 1
                continue
        kept.append(t)
    if diagnostics is not None:
        diagnostics.update(context_s=context, closest_skipped_s=closest)
    return kept, skipped


def restrict_vehicles(subjects, vehicles, pair_types, context):
    """Limit metric work to the union of eligible subject windows."""
    stamps = sorted(
        row["t"]
        for track, rows in subjects
        if track["cls"] + "_vehicle" in pair_types
        for row in rows
    )
    if not stamps:
        return []

    def inside(t, radius=context):
        i = bisect_right(stamps, t + radius + 1e-6)
        return i > 0 and stamps[i - 1] >= t - radius - 1e-6

    result = []
    for track, rows in vehicles:
        if not any(inside(r["t"]) for r in rows):
            continue
        # The velocity fit needs 0.5 s history. PET checks adjacent frames
        # on both sides, including a sample just outside the time window.
        trimmed = []
        run = -1
        previous = None
        for row in rows:
            t = row["t"]
            if not inside(t, context + 0.5):
                continue
            if (
                not trimmed
                or row["frame"] != trimmed[-1]["frame"] + 1
                or row["run"] != previous
            ):
                run += 1
            previous = row["run"]
            trimmed.append(dict(row, run=run))
        result.append((track, trimmed))
    return result
