from geometry import *
from pathlib import Path
import csv, json, statistics

D = Path(__file__).resolve().parent
rows = list(csv.DictReader((D / "predictions.csv").open()))
pose = json.loads((D / "pose.json").read_bytes())
cases = {
    r["video"] + "-" + r["track"]: r
    for r in json.loads((D.parent / "projective_audit/dev.json").read_bytes())
}
for r in rows:
    k = r["video"] + "-" + r["track"]
    for field in list(r)[3:]:
        r[field] = float(r[field]) if r[field] else None
    if k in cases:
        r["pose_across50"] = fit(
            cases[k], "pose_across50", {f: [x, y, c] for f, x, y, c in pose.get(k, [])}
        ).get("mph")
    r["lateral_recovery"] = (
        r["homography"] or r["audit"] or r["across25"] or r["across50"]
    )
summary = []
for site in [
    "Development",
    "Pleasant Hill Path",
    "Rinehart Path",
    "West Orange Path",
    "Baxter",
]:
    group = [
        r
        for r in rows
        if (r["site"] != "Baxter" if site == "Development" else r["site"] == site)
    ]
    for method in list(rows[0])[3:]:
        if method == "reference" or site == "Baxter" and method.startswith("pose_"):
            continue
        sample = [r for r in group if r[method] != None]
        err = [r[method] - r["reference"] for r in sample]
        paired = [r for r in sample if r["across50"] != None]

        def mae(rows, key):
            return (
                statistics.mean(abs(r[key] - r["reference"]) for r in rows)
                if rows
                else None
            )

        summary.append(
            dict(
                site=site,
                method=method,
                n=len(err),
                total=len(group),
                mae=mae(sample, method),
                bias=statistics.mean(err) if err else None,
                paired=len(paired),
                pairedMAE=mae(paired, method),
                pairedH=mae(paired, "across50"),
            )
        )
with (D / "lateral.json").open("x") as f:
    json.dump(dict(summary=summary, rows=rows), f, allow_nan=False)
with (D / "matched.csv").open("x", newline="") as f:
    w = csv.DictWriter(f, fieldnames=summary[0])
    w.writeheader()
    w.writerows(summary)
