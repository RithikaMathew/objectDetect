"""Replay precomputed model evidence through the runtime recovery rules."""

from pathlib import Path
import csv, json, sys, statistics
from collections import defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from cyclescope.service import speed_recovery as sr, gate_speed, speed_methods
from cyclescope.service.recovery_motion import speed

SRC = HERE.parent / "shared_motion/results"
DEST = HERE / "results"
DEST.mkdir(exist_ok=True)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def write(name, rows):
    with (DEST / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def replay(stage):
    if stage == "baxter":
        pairs = {
            (r["video"], r["track"]): int(r["pair"]) // 2
            for r in read(
                HERE.parent / "boundary_speed/results/coverage_baxter_detail.csv"
            )
        }
    records = defaultdict(lambda: defaultdict(list))
    for r in read(SRC / (stage + "_detail.csv")):
        records[r["video"]][r["track"]].append(r)
    output = []
    for v, riders in records.items():
        folder = ROOT / "cyclescope/data/jobs" / v
        state = json.loads((folder / "state.json").read_bytes())
        m = state["meta"]
        pts = speed_methods.playback_pts(m, folder)
        path = folder / "interaction_frame_times.json"
        if path.exists():
            times = json.loads(path.read_bytes()).get("times")
            if times and np.all(np.diff(times) > 0):
                pts = times
        signals = (
            json.loads((SRC / "signals" / (v + ".json")).read_bytes())
            if stage == "dev"
            else {}
        )
        gates = gate_speed.pairs(gate_speed.config(ROOT, state))
        for tid, rows in riders.items():
            track = next(t for t in state["tracks"] if str(t["id"]) == tid)
            clean, aug = sr.augmented(state, track)
            g = gates[0 if stage == "dev" else pairs[v, tid]]
            ctx, n = sr.context(clean, aug, m, g, pts)
            old = sr.context(clean, aug, m, g, pts, False)[0] if n else ctx

            def hits(field):
                return {
                    name: {
                        r["line"]: dict(
                            frame=float(r[field]),
                            pts=float(
                                np.interp(float(r[field]), np.arange(len(pts)), pts)
                            )
                            if pts
                            else None,
                        )
                        for r in rows
                        if r["method"] == name and r["unit"] == "frames" and r[field]
                    }
                    for name in dict.fromkeys(r["method"] for r in rows)
                }

            before = hits("before")
            shared = hits("shared")
            sig = signals.get(tid, {})
            result = sr.apply(before, shared, sig, ctx, n, pts)
            raw = sr.apply(before, shared, sig, old, 0, pts) if n else result
            for r in rows:
                name = r["method"]

                def value(pred):
                    h = pred[name]
                    if r["unit"] == "frames":
                        return h.get(r["line"], {}).get("frame")
                    return (
                        speed([q["frame"] for q in h.values()], m, g, pts)
                        if len(h) == 2
                        else None
                    )

                new = value(result)
                orig = float(r["before"]) if r["before"] else None
                if orig is not None:
                    assert new is not None and abs(orig - new) < 1e-4, (
                        v,
                        tid,
                        name,
                        orig,
                        new,
                    )
                hs = result[name]
                fields = (
                    [hs[r["line"]]]
                    if r["unit"] == "frames" and new != None
                    else list(hs.values())
                    if new != None
                    else []
                )
                output.append(
                    dict(
                        site=r["site"],
                        video=v,
                        track=tid,
                        method=name,
                        unit=r["unit"],
                        line=r["line"],
                        reference=float(r["reference"]),
                        original=orig,
                        full=float(r["after"]) if r["after"] else None,
                        unguarded=value(raw),
                        recovery=new,
                        trimmed=n,
                        basis=" / ".join(q["basis"] for q in fields),
                        confidence=" / ".join(q["confidence"] for q in fields),
                    )
                )
    write(stage + "_detail.csv", output)
    return output


def summary(rows, filename="summary.csv"):
    result = []
    for site in [
        "Development",
        "Pleasant Hill Path",
        "Rinehart Path",
        "West Orange Path",
        "Baxter",
    ]:
        for name in dict.fromkeys(r["method"] for r in rows):
            for unit in ["mph", "frames"]:
                group = [
                    r
                    for r in rows
                    if (
                        r["site"] == site
                        or site == "Development"
                        and r["site"] != "Baxter"
                    )
                    and r["method"] == name
                    and r["unit"] == unit
                ]
                if not group:
                    continue
                for cohort, subset in [
                    ("available", group),
                    (
                        "same riders",
                        [
                            r
                            for r in group
                            if all(
                                r[k] != None for k in ["original", "full", "recovery"]
                            )
                        ],
                    ),
                    ("new", [r for r in group if r["original"] == None]),
                ]:
                    for stage in ["original", "full", "unguarded", "recovery"]:
                        e = [
                            abs(r[stage] - r["reference"])
                            for r in subset
                            if r[stage] != None
                        ]
                        result.append(
                            dict(
                                site=site,
                                method=name,
                                unit=unit,
                                cohort=cohort,
                                stage=stage,
                                total=len(subset),
                                n=len(e),
                                mae=statistics.mean(e) if e else "",
                                median=statistics.median(e) if e else "",
                                p95=np.percentile(e, 95) if e else "",
                                **{
                                    "within" + str(i): 100
                                    * sum(x <= i for x in e)
                                    / len(e)
                                    if e
                                    else ""
                                    for i in (1, 2, 3)
                                },
                            )
                        )
    write(filename, result)


if __name__ == "__main__":
    rows = replay("dev")
    if "--baxter" in sys.argv:
        rows += replay("baxter")
    summary(rows)
