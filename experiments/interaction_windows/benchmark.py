"""Compare the previous Git revision with the local calculation without editing jobs."""

import json, time, sys, statistics, subprocess, types
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cyclescope.service import (
    pixel_interactions as p,
    estimated_interactions as est,
    speed_methods,
)


def old(module):
    rev = "125ff5040dfd5fa81c6cb5809e4b451e8c0383af"
    path = f"cyclescope/service/{module}.py"
    code = subprocess.check_output(["git", "show", rev + ":" + path], cwd=root)
    mod = types.ModuleType(module)
    mod.__package__ = "cyclescope.service"
    exec(compile(code, path, "exec"), mod.__dict__)
    return mod


op = old("pixel_interactions")
oe = old("estimated_interactions")
oe.p = op


def run(a, b):
    start = time.perf_counter()
    rows, info = a.analyze(root, s)
    more, details = b.analyze(root, s)
    elapsed = time.perf_counter() - start

    def vals(es):
        return {
            r["key"]: (
                r["frame"],
                r["metrics"]["ttc"]["value_s"],
                r["metrics"]["pet"]["value_s"],
                r["metrics"]["ttc"]["status"],
                r["metrics"]["pet"]["status"],
            )
            for r in es
        }

    return elapsed, vals(rows), vals(more), info, details


for v in "0057923696 3e07e8f6e3 0366a8a1e5 2769948800 14d0230408 16f2efafd3".split():
    assert speed_methods.partition(v) != "test"
    folder = root / "cyclescope/data/jobs" / v
    s = json.loads((folder / "state.json").read_bytes())
    if not s["meta"].get("frame_timestamps_s"):
        s["meta"]["frame_timestamps_s"] = json.loads(
            (folder / "interaction_frame_times.json").read_bytes()
        )["times"]
    s["interaction_settings"] = {"pair_types": ["cyclist_vehicle"]}
    base = []
    new = []
    for i in range(3):
        for a, b, d in (
            [(op, oe, base), (p, est, new)]
            if i % 2 == 0
            else [(p, est, new), (op, oe, base)]
        ):
            d.append(run(a, b))
    _, o, e, info, extra = new[-1]
    assert base[-1][1] == o and base[-1][2].items() <= e.items()
    print(
        v,
        *[round(statistics.median(z[0] for z in a), 3) for a in (base, new)],
        len(o),
        len(base[-1][2]),
        len(e),
        len(o.keys() | base[-1][2].keys()),
        len(o.keys() | e.keys()),
        info["screening"]["counts"],
        info["pairs_evaluated"],
        info["excluded_pair_reasons"],
        sorted(e.keys() - base[-1][2].keys())[:5],
        flush=True,
    )
