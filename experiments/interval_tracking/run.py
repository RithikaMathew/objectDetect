import sys, json
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1]))
from cyclescope.service import interval_tracking as exp

rows = []
for c in exp.cases():
    v = c["video"]
    assert exp.speed_methods.partition(v) != "test"
    folder = D.parents[1] / "cyclescope/data/jobs" / v
    a = exp.recover(json.loads((folder / "state.json").read_bytes()), folder, c)
    print(
        v,
        c["track"],
        a["counts"],
        [(k, round(b["mph"] or 0, 2), b["level"]) for k, b in a["results"].items()],
        flush=True,
    )
    rows.append(a)
(D / "proposals.json").write_text(json.dumps(rows, allow_nan=False))
