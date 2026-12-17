from geometry import *
from pathlib import Path
import json, csv, collections, statistics

D = Path(__file__).resolve().parent
root = D.parents[1]
load = lambda f: json.loads(f.read_bytes())
pose = load(D / "pose.json")
road = np.float32(
    next(
        r
        for r in load(root / "cyclescope/config/camera_regions.json")
        if r["camera"]["location"] == "Baxter"
    )["regions"][0]["points"]
)
rows = []
calibrated = set()
details = {}
for stage in ["dev", "baxter"]:
    data = load(D.parent / "projective_audit" / (stage + ".json"))
    for r in data:
        k = r["video"] + "-" + r["track"]
        if k not in details:
            s = load(root / "cyclescope/data/jobs" / r["video"] / "state.json")
            if (s.get("calibration") or {}).get("world_points_metres"):
                calibrated.add(r["video"])
        pts = {f: [x, y, c] for f, x, y, c in pose.get(k, [])}
        results = {
            m: fit(r, m, pts)
            for m in MODES
            if stage == "dev" or not m.startswith("pose")
        }
        details[k] = results
        pred = {m: a.get("mph") for m, a in results.items()}
        pred["audit"] = r["expanded"].get("mph")
        pred["recover25"] = r["frozen"] or pred["audit"] or pred["both25"]
        pred["recover50"] = pred["recover25"] or pred["both50"]
        if stage == "baxter":
            for p in r["points"]:
                p["road"] = cv2.pointPolygonTest(road, (p["x"], p["y"]), False) >= 0
            outside = [p for p in r["points"] if p["status"] == "outside"]
            results["road"] = dict(
                all=sum(p["road"] for p in r["points"]),
                total=len(r["points"]),
                outside=len(outside),
                outsideOnRoad=sum(p["road"] for p in outside),
            )
        rows.append(dict(site=r["site"], video=r["video"], track=r["track"], **pred))
    # Reference labels enter only after fitting.
    for r, a in zip(
        rows[-len(data) :], load(D.parent / "projective" / (stage + ".json"))
    ):
        assert (r["video"], r["track"]) == (a["video"], a["track"])
        r.update(
            reference=a["reference"],
            **{k: v for k, v in a["predictions"].items() if not k.endswith("_H")},
        )
print("calibrated", calibrated)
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
        if method == "reference" or method not in group[0]:
            continue
        sample = [r for r in group if r[method] != None]
        err = [r[method] - r["reference"] for r in sample]
        paired = [r for r in sample if r["recover25"] != None]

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
                pairedH=mae(paired, "recover25"),
            )
        )
        if site in ["Development", "Baxter"]:
            print(
                site,
                method,
                len(err),
                *[
                    round(x or 0, 3)
                    for x in [
                        mae(sample, method),
                        mae(paired, method),
                        mae(paired, "recover25"),
                    ]
                ],
            )
for name, data in [("predictions", rows), ("summary", summary)]:
    with (D / (name + ".csv")).open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
with (D / "comparison.json").open("x") as f:
    json.dump(
        dict(summary=summary, details=details, road=road.tolist()), f, allow_nan=False
    )
