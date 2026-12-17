"""Keep the longitudinal gate and all frozen reliability checks, remove lateral cutoffs."""

import json, sys
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1]))
from experiments.assisted_width import replay as r

manifest = json.loads((r.HERE / "freeze.json").read_bytes())
assert (
    r.digest(r.HERE / "study.py") == manifest["code"]
    and r.digest(r.SRC / "dev_detail.csv") == manifest["development"]
)
for stage in ("dev", "baxter"):
    original = json.loads((r.OUT / f"{stage}0.json").read_bytes())
    assert r.run(stage, 0) == original
    data = r.run(stage, float("inf"))
    assert len(data) == len(original)
    for a, b in zip(original, data):
        assert (a["video"], a["track"]) == (b["video"], b["track"])
        assert all(a["predictions"][k] == b["predictions"][k] for k in r.ORDER)
    with (D / f"{stage}edge.json").open("x") as f:
        json.dump(data, f, allow_nan=False)
