"""Frozen-model comparison. Fit disposable regularized probes on other sites only."""

from pathlib import Path
import json, csv
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize

D = Path(__file__).resolve().parent


def write(name, rows):
    with (D / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def probe(rows, X, scale=True):
    X = np.array(X, float)
    y = np.array([r["cls"] == "cyclist" for r in rows], int)
    sites = np.array([r["site"] for r in rows])
    prob = np.zeros(len(y))
    for site in sorted(set(sites)):
        test = sites == site
        assert not (
            {r["source"] for r in rows if r["site"] == site}
            & {r["source"] for r in rows if r["site"] != site}
        )
        Z = X.copy()
        if scale:
            Z = (X - X[~test].mean(0)) / np.maximum(X[~test].std(0), 0.001)
        Z = np.c_[Z, np.ones(len(y))]
        x, t = Z[~test], y[~test]
        weights = len(t) / (2 * np.bincount(t)[t])

        def obj(w):
            a = x @ w
            return (
                weights @ (np.logaddexp(0, a) - a * t) + 0.5 * w[:-1] @ w[:-1],
                x.T @ ((expit(a) - t) * weights) + np.r_[w[:-1], 0],
            )

        result = minimize(obj, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
        assert result.success
        prob[test] = expit(Z[test] @ result.x)
    return prob


results = []
tracks = []
for sample in ["archived", "matched"]:
    rows = []
    for r in json.loads((D / "inventory.json").read_text()):
        if (
            r["deleted"]
            or r["cls"] not in ("person", "cyclist")
            or r["xclip_bicyclist"] is None
        ):
            continue
        p = D / "scores" / f"{r['video']}-{r['track']}.json"
        if sample == "matched":
            if not p.exists():
                continue
            r.update(json.loads(p.read_text()))
        rows.append(r)
    y = np.array([r["cls"] == "cyclist" for r in rows])
    d = np.array([r["detector_label"] == "cyclist" for r in rows])
    c = np.array([r["detector_mean_confidence"] for r in rows])
    x = np.array([r["xclip_bicyclist"] for r in rows])
    pred = {
        "pipeline": [r["orig"] == "cyclist" for r in rows],
        "detector": d,
        "XCLIP": x,
        "both_vote": d & (x >= 0.5),
        "confidence_fusion": 0.5 * x + 0.5 * (0.5 + (d - 0.5) * c),
        "score_head": probe(rows, np.c_[d, c, x]),
    }
    if sample == "matched":
        for i, k in enumerate(["default_window", "action", "camera"]):
            pred[k] = np.array([r["prob"][i] for r in rows])
        pred["embedding_head"] = probe(rows, [r["embedding"] for r in rows], False)
        pred["scores_and_prompts"] = probe(
            rows, np.c_[d, c, x, [r["prob"] for r in rows]]
        )
        pred["conservative"] = (
            np.maximum(pred["embedding_head"], pred["score_head"]) >= 0.20
        )
    for i, r in enumerate(rows):
        tracks.append(
            dict(
                sample=sample,
                video=r["video"],
                track=r["track"],
                site=r["site"],
                label=r["cls"],
                **{k: float(z[i]) for k, z in pred.items()},
            )
        )
    for site in ["Combined", *sorted({r["site"] for r in rows})]:
        mask = np.array([site == "Combined" or r["site"] == site for r in rows])
        for k, z in pred.items():
            p = np.array(z) >= 0.5
            tp, fp, tn, fn = [
                int(sum(mask & b)) for b in (p & y, p & ~y, ~p & ~y, ~p & y)
            ]
            results.append(
                dict(
                    sample=sample,
                    site=site,
                    method=k,
                    n=sum(mask),
                    tp=tp,
                    fp=fp,
                    tn=tn,
                    fn=fn,
                    accuracy=(tp + tn) / sum(mask),
                    cyclist_recall=tp / (tp + fn) if tp + fn else None,
                    pedestrian_recall=tn / (tn + fp) if tn + fp else None,
                )
            )
write("classification.csv", results)
with (D / "predictions.json").open("w") as f:
    json.dump(tracks, f)
lookup = {
    (r["video"], r["track"]): r for r in json.loads((D / "inventory.json").read_text())
}
bylight = []
for sample in ("archived", "matched"):
    cohort = [t for t in tracks if t["sample"] == sample]
    for light in ["day", "night"]:
        group = [
            t
            for t in cohort
            if (8 <= int(lookup[t["video"], t["track"]]["time"][11:13]) < 18)
            == (light == "day")
        ]
        for k in list(cohort[0])[5:]:
            tp, fp, tn, fn = [
                sum(
                    (t[k] >= 0.5) == predicted and (t["label"] == "cyclist") == truth
                    for t in group
                )
                for predicted, truth in [
                    (True, True),
                    (True, False),
                    (False, False),
                    (False, True),
                ]
            ]
            bylight.append(
                dict(
                    sample=sample,
                    light=light,
                    method=k,
                    n=len(group),
                    tp=tp,
                    fp=fp,
                    tn=tn,
                    fn=fn,
                )
            )
write("lighting.csv", bylight)
