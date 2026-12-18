from raw import *
import time, scipy, collections

old = D.parent / "correction_pilot"
scope = {"__file__": str(old / "classify.py")}
exec((old / "classify.py").read_text().split("results = []")[0], scope)
import numpy as np

rows = []
for r in json.load(open(old / "inventory.json")):
    p = old / "scores" / f"{r['video']}-{r['track']}.json"
    if (
        not r["deleted"]
        and r["cls"] in ("cyclist", "person")
        and r["xclip_bicyclist"] is not None
        and p.exists()
    ):
        r.update(json.load(open(p)))
        rows.append(r)
ref = [r for r in json.load(open(old / "predictions.json")) if r["sample"] == "matched"]
assert [(r["video"], r["track"]) for r in rows] == [
    (r["video"], r["track"]) for r in ref
]
X = np.asarray([r["embedding"] for r in rows])
print(
    scipy.__version__,
    np.__version__,
    X.shape,
    np.linalg.norm(X, axis=1).min(),
    np.linalg.norm(X, axis=1).max(),
)
print(
    collections.Counter(
        (r["cls"], r["changed"], r["positive"], bool(r["keys"])) for r in rows
    )
)
for site in sorted({r["site"] for r in rows}):
    sub = [r for r in rows if r["site"] == site]
    print(
        site,
        len({r["video"] for r in sub}),
        len({r["source"] for r in sub}),
        collections.Counter(
            (r["label"], r["embedding_head"] >= 0.5) for r in ref if r["site"] == site
        ),
    )
times = []
for i in range(21):
    start = time.perf_counter()
    pred = scope["probe"](rows, X, False)
    times.append(time.perf_counter() - start)
err = max(abs(pred - np.array([r["embedding_head"] for r in ref])))
print("seconds median", np.median(times[1:]), "max diff", err)
assert err < 1e-7
