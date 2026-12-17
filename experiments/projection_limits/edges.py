"""Spatial limits only. Preserve the four points and all previous predictions."""
from geometry import fit
from pathlib import Path
import csv,json,statistics
D=Path(__file__).resolve().parent
cases={(r['video'],r['track']):r for name in ('dev','baxter') for r in json.loads((D.parent/'projective_audit'/(name+'.json')).read_bytes())}
rows=json.loads((D/'lateral.json').read_bytes())['rows']
for r in rows:
    for mode in ['edge_strip','full_frame']:
        r[mode]=fit(cases[r['video'],r['track']],mode).get('mph')
    r['edge_fill']=r['lateral_recovery'] or r['edge_strip'] or r['full_frame']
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
with (D / "edges.json").open("x") as f:
    json.dump(dict(summary=summary, rows=rows), f, allow_nan=False)
with (D / "edges.csv").open("x", newline="") as f:
    w = csv.DictWriter(f, fieldnames=summary[0])
    w.writeheader()
    w.writerows(summary)
