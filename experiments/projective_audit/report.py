"""Score only after fitting and inspect archived detection rows separately."""

from audit import *
from statistics import mean

fields = []
summaries = []
raw_archive = {}
for stage in ["dev", "baxter"]:
    data = json.loads((D / (stage + ".json")).read_bytes())
    frozen = json.loads((old.HERE / (stage + ".json")).read_bytes())
    assert all(r["consistent"] for r in data)
    for site in dict.fromkeys(r["site"] for r in data):
        sample = [(r, a) for r, a in zip(data, frozen) if r["site"] == site]
        for r, a in sample:
            assert (r["track"], r["video"]) == (a["track"], a["video"])
            if stage == "baxter" and not r["frozen"]:
                c = collections.Counter(p["source"] for p in r["points"])
                d = collections.Counter(p["status"] for p in r["points"])
                used = collections.Counter(
                    p["source"] for p in r["points"] if p["status"] == "selected"
                )
                info = r["expanded"]
                s = json.loads(
                    (
                        old.ROOT / "cyclescope/data/jobs" / r["video"] / "state.json"
                    ).read_bytes()
                )
                t = next(t for t in s["tracks"] if str(t["id"]) == r["track"])
                samples = {}
                for o in t.get("observations", []):
                    if (
                        o.get("point_source")
                        or "track_id" not in o
                        or any(
                            str(o.get(k, 0)).lower() in ("true", "1")
                            for k in ("predicted", "interpolated", "coasted")
                        )
                    ):
                        continue
                    x, y, w, h = [
                        float(o[k]) for k in ("foot_x", "foot_y", "box_w", "box_h")
                    ]
                    samples[int(o["frame"]) - 1] = [x - w / 2, y - h, x + w / 2, y]
                src = np.float32(r["src"])
                dst = np.float32([[0, 0], [0, 1], [1, 0], [1, 1]])
                times = s["meta"]["frame_timestamps_s"]
                _, detector = inspect_path(samples, src, dst, times, r["distance"])
                if c["detector"] < len(samples):
                    extra = []
                    for f, (x1, y1, x2, y) in samples.items():
                        x = (x1 + x2) / 2
                        u, v = old.project(src, dst, np.array([[x, y]]))[0]
                        extra.append(dict(f=f, x=x, y=y, u=float(u), v=float(v)))
                    raw_archive[r["video"] + "-" + r["track"]] = extra
                fields.append(
                    dict(
                        video=r["video"],
                        cyclist=r["track"],
                        gate_ft=r["distance"],
                        raw_detector=len(samples),
                        detector_only=detector.get("reason", detector.get("mph")),
                        active_detector=c["detector"],
                        manual=c["manual"],
                        tracker=c["tracker"],
                        display_rows=r["displayRows"],
                        interpolation=c["interpolated"] + c["estimated_gap"],
                        continuation=c["predicted_continuation"],
                        unverified=c["unsupported"],
                        outside=d["outside"],
                        clipped=d["clipped"],
                        stalled=d["stalled"],
                        original_n=r["original"]["n"],
                        selected=info["n"],
                        selected_tracker=used["tracker"],
                        feet=round(info["feet"], 2),
                        seconds=round(info["seconds"], 3),
                        decision=info.get("reason", "tracker-supported candidate"),
                        new_mph=info.get("mph"),
                        manual_mph=a["reference"],
                    )
                )
        for k in [*sample[0][1]["predictions"], "expanded_only", "recovery_addendum"]:

            def val(r, a):
                if k == "expanded_only":
                    return r["expanded"].get("mph")
                if k == "recovery_addendum":
                    return r["frozen"] or r["expanded"].get("mph")
                return a["predictions"][k]

            errors = [
                val(r, a) - a["reference"] for r, a in sample if val(r, a) != None
            ]
            summaries.append(
                dict(
                    location=site,
                    method=k,
                    n=len(errors),
                    total=len(sample),
                    coverage=len(errors) / len(sample),
                    mae=mean(map(abs, errors)) if errors else None,
                    bias=mean(errors) if errors else None,
                )
            )
            if k in ("homography", "expanded_only", "recovery_addendum"):
                print(summaries[-1])
for filename, rows in [("baxter_rejections.csv", fields), ("locations.csv", summaries)]:
    with (D / filename).open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
with (D / "archive.json").open("x") as f:
    json.dump(raw_archive, f)
