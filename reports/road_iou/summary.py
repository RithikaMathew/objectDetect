import csv, statistics
from pathlib import Path

base = Path(__file__).parent
rows = list(csv.DictReader((base / "scores.csv").open()))
methods = ["legacy", "previous", "latest", "no_gate", "no_hints"]


def avg(a):
    return statistics.mean(float(x["iou"]) for x in a)


def pct(n):
    return f"{n * 100:.1f}%"


pairs = sorted(set((x["site"], x["facility"]) for x in rows))
scores = []
for site, k in pairs:
    r = [
        x
        for x in rows
        if x["site"] == site and x["facility"] == k and x["primary"] == "True"
    ]
    scores.append(
        dict(
            site=site,
            facility=k,
            **{m: avg([x for x in r if x["method"] == m]) for m in methods},
        )
    )
for k in ["road", "grass", "sidewalk", "path", "bike", "all"]:
    a = [x for x in scores if k in (x["facility"], "all")]
    print(k, len(a), *[pct(statistics.mean(r[m] for r in a)) for m in methods])
print("colonial", scores[4])
for site in sorted(set(x["site"] for x in scores)):
    print(site, [pct(x["latest"]) for x in scores if x["site"] == site])
print(
    "changed",
    sum(
        x["iou"] != y["iou"]
        for x, y in zip(
            [x for x in rows if x["method"] == "previous"],
            [x for x in rows if x["method"] == "latest"],
        )
    ),
)
with (base / "location_summary.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=scores[0])
    w.writeheader()
    w.writerows(scores)
