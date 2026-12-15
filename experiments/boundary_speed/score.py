"""Score only after prediction. One row per reference and method."""

import csv, json, sys
from statistics import mean
import numpy as np
from phase1 import BASE, ROOT, OUT, METHODS, roster, inputs


def write(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def references(name):
    with (BASE / (name + ".csv")).open() as stream:
        return [
            row for row in csv.DictReader(stream) if row["method"] == "original_box"
        ]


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


def score(phase):
    ids, allowed = roster()
    lines = {}
    for r in references("crossings"):
        lines.setdefault((r["video"], r["track"]), {})[r["line"]] = float(
            r["reference"]
        )
    pairs = {(r["video"], r["track"]): r for r in references("speeds")}
    assert sum(map(len, lines.values())) == 250 and len(pairs) == 124
    rows = []
    for v in ids:
        _, _, m, g = next(inputs(v, ids[v]))
        path = ROOT / "cyclescope/data/jobs" / v / "interaction_frame_times.json"
        times = json.loads(path.read_bytes()).get("times") if path.exists() else []
        if not times or not np.all(np.diff(times) > 0):
            times = m.get("frame_timestamps_s")
        riders = json.loads((OUT / "phase1" / (v + ".json")).read_bytes())["riders"]
        for tid, data in riders.items():
            key = v, tid
            ref = lines[key]
            if phase == "phase1":
                arms = {
                    name: (data["before"][name], data["after"][name])
                    for name in METHODS
                }
            else:
                estimates = json.loads((OUT / "variants.json").read_bytes())[v][tid]
                arms = {
                    name: (
                        data["after"]["direction_shift"],
                        {l: p[0] for l, p in hits.items()},
                    )
                    for name, hits in estimates.items()
                }
            for name, (before, after) in arms.items():

                def add(kind, line, target, a, b, label):
                    rows.append(
                        dict(
                            site=allowed[v]["site"],
                            fold=allowed[v]["fold"],
                            video=v,
                            track=tid,
                            method=name,
                            unit=kind,
                            line=line,
                            reference=target,
                            before=a,
                            after=b,
                            label=label,
                            error_before=None if a is None else abs(a - target),
                            error_after=None if b is None else abs(b - target),
                        )
                    )

                for l, f in ref.items():
                    add(
                        "frames",
                        l,
                        f,
                        before.get(l),
                        after.get(l),
                        "" if phase == "phase1" else estimates[name][l][1],
                    )
                if key in pairs:
                    p = pairs[key]
                    pts = times if p["clock"] == "PTS" else []

                    def mph(hits):
                        return speed([hits.get(l) for l in ("1", "2")], m, g, pts)

                    target = float(p["reference"])
                    assert abs(mph(ref) - target) < 0.001, (key, mph(ref), target)
                    add(
                        "mph",
                        "",
                        target,
                        mph(before),
                        mph(after),
                        ""
                        if phase == "phase1"
                        else "+".join(estimates[name][l][1] for l in ("1", "2")),
                    )
    write(phase + "_detail", rows)
    summary = []
    for group in ["all", "site", "fold"]:
        for value in sorted(set(r.get(group, "all") for r in rows)):
            for name in arms:
                for unit in ["frames", "mph"]:
                    subset = [
                        r
                        for r in rows
                        if r.get(group, "all") == value
                        and r["method"] == name
                        and r["unit"] == unit
                    ]
                    stats = dict(
                        group=group,
                        value=value,
                        method=name,
                        unit=unit,
                        total=len(subset),
                    )
                    for stage in ["before", "after"]:
                        errors = [
                            r["error_" + stage] for r in subset if r[stage] != None
                        ]
                        common = [
                            r["error_" + stage]
                            for r in subset
                            if None not in (r["before"], r["after"])
                        ]
                        stats[stage] = len(errors)
                        stats[stage + "_mae"] = (
                            round(mean(errors), 4) if errors else None
                        )
                        stats[stage + "_paired_mae"] = (
                            round(mean(common), 4) if common else None
                        )
                        stats[stage + "_within2"] = sum(x <= 2 for x in errors)
                    stats["gained"] = sum(
                        r["before"] == None and r["after"] != None for r in subset
                    )
                    stats["lost"] = sum(
                        r["before"] != None and r["after"] == None for r in subset
                    )
                    summary.append(stats)
    write(phase + "_summary", summary)


if __name__ == "__main__":
    score(sys.argv[1])
