from pathlib import Path
from statistics import mean
from collections import defaultdict, Counter
import csv, json

D = Path(__file__).resolve().parent


def read(path):
    return json.loads((D / path).read_bytes())


def key(r):
    return r["video"], r["track"]


saved = defaultdict(dict)
for row in csv.DictReader((D.parent / "frame_width/riders.csv").open()):
    if row["config"] == "hedge":
        saved[key(row)][row["method"]] = row
prior = {
    key(r): r["edge_strip"] for r in read("../projection_limits/edges.json")["rows"]
}
data = read("dev_results.json") + read("baxter_results.json")
for r in data:
    old = saved[key(r)]["homography"]
    r["manual"] = float(old["manual"])
    r["audit"] = dict(mph=prior[key(r)])
    r["status"] = old["status"]
    assert abs(float(old["mph"] or 0) - (r["edge"]["mph"] or 0)) < 1e-7, key(r)
    r["recovery"] = dict(
        mph=next(
            (
                r[k]["mph"]
                for k in ["edge", "complete", "segments", "smooth", "short"]
                if r[k]["mph"]
            ),
            None,
        )
    )
    r["review"] = dict(mph=r["recovery"]["mph"] or r["loose"]["mph"])


def mae(rows, k):
    errs = [abs(r[k]["mph"] - r["manual"]) for r in rows if r[k]["mph"]]
    return round(mean(errs), 4) if errs else None


def metrics(rows, k):
    a = [r for r in rows if r["edge"]["mph"] and r[k]["mph"]]
    b = [r for r in rows if not r["edge"]["mph"] and r[k]["mph"]]
    return dict(
        n=len(a) + len(b),
        mae=mae(rows, k),
        matched=len(a),
        before=mae(a, "edge"),
        after=mae(a, k),
        gain=len(b),
        new_mae=mae(b, k),
    )


variants = [
    "edge",
    "audit",
    "window_only",
    "threshold_only",
    "anchors",
    "complete",
    "segments",
    "smooth",
    "short",
    "loose",
    "tiered",
    "recovery",
    "review",
]
for r in data:
    tier = next((k for k in ("segments", "short", "loose") if r[k]["mph"]), None)
    r["tiered"] = dict(mph=r[tier]["mph"] if tier else None, tier=tier)
for row in csv.DictReader((D.parent / "frame_width/riders.csv").open()):
    if row["config"] == "recovery":
        saved[key(row)][row["method"]] = row


def write(name, rows):
    with (D / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


sites = [
    "Combined",
    "Development",
    "Pleasant Hill Path",
    "Rinehart Path",
    "West Orange Path",
    "Baxter",
]
summary = []
for site in sites:
    rows = [
        r
        for r in data
        if site == "Combined"
        or site == r["site"]
        or (site == "Development" and r["site"] != "Baxter")
    ]
    for k in variants:
        summary.append(dict(site=site, variant=k, total=len(rows), **metrics(rows, k)))
write("summary.csv", summary)


def fmt(v):
    return "—" if v is None else f"{v:.3f}"


methods = [
    "direction_shift",
    "track_based",
    "pose",
    "original_box",
    "ridge",
    "logistic",
    "resnet18",
    "line_strip",
]


def record(r):
    out = {
        k: r[k]
        for k in (
            "site",
            "video",
            "track",
            "manual",
            "status",
            "stalls",
            "continuations",
        )
    }
    for k in ["counts", "base_counts"]:
        for label in ["detector", "manual", "tracker"]:
            out[k + "_" + label] = r[k].get(label, 0)
    for k in ["saved", "linear"]:
        out[k] = r["interpolation"].get(k, 0)
    for k in methods:
        out[k] = saved[key(r)][k]["mph"]
    for k in variants:
        for f, v in r[k].items():
            out[k + "_" + f] = v
    return out


data.sort(key=lambda r: (sites.index(r["site"]), r["video"], int(r["track"])))
missing = [r for r in data if not r["edge"]["mph"]]
assert len(data) == 162 and len(missing) == 39
write("all.csv", list(map(record, data)))
write("missing.csv", list(map(record, missing)))
if __name__ == "__main__":
    for r in summary:
        if r["variant"] in ("segments", "tiered", "short"):
            print(*r.values())
    print(Counter(k for r in missing for k in methods if saved[key(r)][k]["mph"]))
    print([(key(r), r["tiered"]) for r in missing if r["tiered"]["tier"] == "loose"])
    print(
        [
            (r["site"], key(r), r["tiered"], r["manual"])
            for r in missing
            if r["tiered"]["mph"] and abs(r["tiered"]["mph"] - r["manual"]) > 2
        ]
    )
