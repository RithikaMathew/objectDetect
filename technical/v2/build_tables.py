"""Rebuild report tables from archived outputs. No video decoding or inference."""

import csv, json, tarfile, math
from pathlib import Path
from statistics import mean

D = Path(__file__).resolve().parent
R = D.parents[1] / "reports"
E = D.parents[1] / "experiments"
T = R / "cyclescope_research/tire_contact"
H = T / "retrospective_holdout"
O = D / "tables"
O.mkdir(exist_ok=True)


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def load(p):
    return json.loads(p.read_text())


def write(name, rows):
    with (O / name).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


LAYOUTS = {
    "overall": "\\begin{tabular}{@{}lcS[table-format=1.3]S[table-format=-1.3]cS[table-format=2.3]@{}}\\toprule\nMethod & Speeds & {MAE} & {Bias} & Crossings & {Frame MAE}\\\\\\midrule\n",
    "classification": "\\begin{tabular}{@{}lrrrrS[table-format=2.1]@{}}\\toprule\n& \\multicolumn{2}{c}{Reviewed C} & \\multicolumn{2}{c}{Reviewed P}& {Accuracy}\\\\Method & C & P & C & P & {\\%}\\\\\\midrule\n",
    "anchors": "\\begin{tabular}{@{}lrrrrrrr@{}}\\toprule\nSite & Keys & Raw & Forward & Reverse & Either & Filtered & Supported\\\\\\midrule\n",
    "road": "\\begin{tabular}{@{}l*{5}{S[table-format=2.1]}@{}}\\toprule\nCamera & {Road} & {Grass} & {Sidewalk} & {Shared path} & {Bike lane}\\\\\\midrule\n",
    "homography": "\\begin{tabular}{@{}lrS[table-format=1.3]S[table-format=1.3]@{}}\\toprule\nVariant & Speeds / 162 & {MAE} & {Added riders MAE}\\\\\\midrule\n",
    "pleasant": "\\begin{tabular}{@{}lcS[table-format=1.3]S[table-format=-1.3]cS[table-format=2.3]@{}}\\toprule\nMethod & Speeds & {MAE} & {Bias} & Crossings & {Frame MAE}\\\\\\midrule\n",
    "rinehart": "\\begin{tabular}{@{}lcS[table-format=1.3]S[table-format=-1.3]cS[table-format=2.3]@{}}\\toprule\nMethod & Speeds & {MAE} & {Bias} & Crossings & {Frame MAE}\\\\\\midrule\n",
    "west": "\\begin{tabular}{@{}lcS[table-format=1.3]S[table-format=-1.3]cS[table-format=2.3]@{}}\\toprule\nMethod & Speeds & {MAE} & {Bias} & Crossings & {Frame MAE}\\\\\\midrule\n",
    "excelRinehart": "\\begin{tabular}{@{}lS[table-format=2.3]S[table-format=2.3]S[table-format=-2.3]@{}}\\toprule\nMethod & {Returned mean} & {Workbook mean} & {Gap}\\\\\\midrule\n",
    "excelWest": "\\begin{tabular}{@{}lS[table-format=2.3]S[table-format=2.3]S[table-format=-2.3]@{}}\\toprule\nMethod & {Returned mean} & {Workbook mean} & {Gap}\\\\\\midrule\n",
    "development": "\\begin{tabular}{@{}lcS[table-format=1.3]S[table-format=-1.3]cS[table-format=2.3]@{}}\\toprule\nMethod & Speeds & {MAE} & {Bias} & Crossings & {Frame MAE}\\\\\\midrule\n",
}


def table(name, rows):
    (O / (name + ".tex")).write_text(
        LAYOUTS[name]
        + "".join(" & ".join(map(str, row)) + r" \\" + "\n" for row in rows)
        + r"\bottomrule\end{tabular}"
        + "\n"
    )


freeze = load(H / "freeze.json")
vid = {r["id"]: r for r in freeze["videos"]}
methods = freeze["inference"]["methods"]
labels = [
    "Original Box",
    "Track-Based",
    "Direction Shift",
    "Ridge",
    "Crop logistic",
    "ResNet18",
    "Strip logistic",
    "Pose",
]
assert methods == [
    "original_box",
    "track_based",
    "direction_shift",
    "ridge",
    "logistic",
    "resnet18",
    "line_strip",
    "pose",
]
with tarfile.open(H / "blind_predictions_20261208.tar.gz") as arc:
    pred = {v: json.load(arc.extractfile("results/" + v + ".json")) for v in vid}
assert len(pred) == 31 and all(pred[v]["sha256"] == vid[v]["input_sha256"] for v in vid)
ids = {
    (r["video_id"], r["track_id"]): r["original_track_id"]
    for r in read(T / "track_matches.csv")
    if r["original_class"] == "cyclist" and r["original_track_id"]
}
marks = [
    r
    for r in load(T / "round2/physical_marks.json")
    if r["split"] == "test" and r["line"] is not None and not r["duplicate_line"]
]
refs = {(r["video"], str(r["track"])): r for r in marks}
pairs = read(T / "round2/final_rider_pairs.csv")
assert (
    len(marks) == 70
    and len({(r["video"], r["track"]) for r in pairs}) == len(pairs) == 34
)
details = []
for r in pairs:
    v, t = r["video"], r["track"]
    orig = ids.get((v, t), "")
    hits = pred[v]["tracks"].get(orig, {}).get("methods", {})
    meta = refs[v, t]
    ft = vid[v]["gate"]["distance_feet"]
    assert ft == meta["distance_ft"] and r["site"] == vid[v]["site"]
    for m in methods:
        a, b = [hits.get(m, {}).get(k) for k in ("1", "2")]
        speed = error = ""
        if a and b:
            fps = meta["fps"]
            dt = (
                abs(a["pts"] - b["pts"])
                if all(z.get("pts") is not None for z in (a, b))
                else abs(a["frame"] - b["frame"]) / fps
            )
            if dt > 1 / fps:
                speed = ft * 3600 / (5280 * dt)
                error = speed - float(r["human"])
        details.append(
            dict(
                site=r["site"],
                video=v,
                track=t,
                original=orig,
                method=m,
                manual=r["human"],
                prediction=speed,
                signed_error=error,
                absolute_error=abs(error) if error != "" else "",
            )
        )
# Independently verify the paired timing and coverage against the scoring receipt.
timing = {m: [] for m in methods}
for mark in marks:
    v = mark["video"]
    key = (v, str(mark["track"]))
    track = pred[v]["tracks"].get(ids.get(key, ""), {}).get("methods", {})
    for m in methods:
        hit = track.get(m, {}).get(str(mark["line"] + 1))
        if hit is not None:
            timing[m].append((mark["site"], abs(hit["frame"] - mark["human_frame"])))
complete = [
    {
        (r["video"], r["track"])
        for r in details
        if r["method"] == m and r["prediction"] != ""
    }
    for m in methods
]
assert (
    len(set.intersection(*complete))
    == load(H / "evaluation_20261208/audit.json")["common_speeds"]
    == 1
)


def archive(name, site):
    return [
        r
        for r in read(H / "evaluation_20261208" / (name + ".csv"))
        if r["scope"] == "all" and r["site"] == site
    ]


def fmt(x):
    return f"{float(x):.3f}" if x != "" else "{---}"


summary = []
for site in ["Overall", "Pleasant Hill Path", "Rinehart Path", "West Orange Path"]:
    rows = []
    for m, label, x, c in zip(
        methods,
        labels,
        archive("excel_speeds", site),
        archive("crossings", site),
        strict=True,
    ):
        sub = [
            r
            for r in details
            if r["method"] == m and (site == "Overall" or r["site"] == site)
        ]
        ok = [r for r in sub if r["prediction"] != ""]
        assert (
            len(ok) == int(x["returned"])
            and len(sub) == int(x["eligible"])
            and x["method"] == c["method"]
        )
        if ok:
            assert math.isclose(
                mean(r["prediction"] for r in ok), float(x["mean_predicted"])
            )
        errors = [
            e for location, e in timing[m] if site == "Overall" or site == location
        ]
        assert len(errors) == int(c["returned"])
        if errors:
            assert math.isclose(mean(errors), float(c["mae"]))
        mae = mean(r["absolute_error"] for r in ok) if ok else ""
        bias = mean(r["signed_error"] for r in ok) if ok else ""
        summary.append(
            dict(site=site, method=m, n=len(ok), eligible=len(sub), mae=mae, bias=bias)
        )
        rows.append(
            [
                label,
                f"{len(ok)}/{len(sub)}",
                fmt(mae),
                fmt(bias),
                f"{c['returned']}/{c['eligible']}",
                fmt(c["mae"]),
            ]
        )
    table(site.split()[0].lower(), rows)
assert len(summary) == 32
write("riders.csv", details)
write("speed_summary.csv", summary)
print(*summary[:8], sep="\n")
for site in ["Rinehart Path", "West Orange Path"]:
    table(
        "excel" + site.split()[0],
        [
            [
                label,
                fmt(r["mean_predicted"]),
                fmt(r["excel_mean"]),
                fmt(r["signed_difference"]),
            ]
            for label, r in zip(labels, archive("excel_speeds", site))
        ],
    )
# Each facility has one row per labeled camera, with primary frames already averaged.
road = read(R / "road_iou/location_summary.csv")
fields = ["road", "grass", "sidewalk", "path", "bike"]


def percent(items):
    return f"{100*mean(items):.1f}" if items else "{---}"


def facilities(rows, key):
    return [
        percent([float(r[key]) for r in rows if r["facility"] == k]) for k in fields
    ]


table(
    "road",
    [
        [
            s.replace(" Path", ""),
            *facilities([r for r in road if r["site"] == s], "latest"),
        ]
        for s in sorted({r["site"] for r in road})
    ]
    + [
        [name, *facilities(road, k)]
        for name, k in [
            ("Original rules", "legacy"),
            ("Current rules", "latest"),
            ("No timing lines", "no_gate"),
        ]
    ],
)
keys = read(R / "anchor_pilot/keys.csv")
rows = []
for site in sorted({r["site"] for r in keys}) + ["Total"]:
    sub = [r for r in keys if site == "Total" or site == r["site"]]
    rows.append(
        [
            site.replace(" Path", ""),
            len(sub),
            *[
                sum(int(r[k]) for r in sub)
                for k in [
                    "raw",
                    "raw_forward",
                    "raw_backward",
                    "union",
                    "deduplicated",
                    "raw_agreement",
                ]
            ],
        ]
    )
table("anchors", rows)
rows = []
for case, key, title in [
    ("frame_width", "config", {"h0": "Reference rectangle"}),
    (
        "trajectory_review",
        "variant",
        {
            "edge": "Frozen full width",
            "segments": "Strict windows",
            "tiered": "Strict then shorter windows",
        },
    ),
    (
        "interval_tracking",
        "scenario",
        {"corroborated": "Assisted, corroborated", "active": "Assisted, all active"},
    ),
]:
    for r in read(E / case / "summary.csv"):
        if (
            r["site"] == "Combined"
            and r[key] in title
            and r.get("method", "homography") == "homography"
            and r.get("baseline", "original") == "original"
        ):
            rows.append(
                [
                    title[r[key]],
                    r["n"],
                    fmt(r["mae"]),
                    fmt(r.get("new_mae", r.get("additional_mae", ""))),
                ]
            )
assert len(rows) == 6, rows
table("homography", rows)
cls = read(E / "correction_pilot/classification.csv")
mat = []
for m, label in [
    ("pipeline", "Pipeline"),
    ("detector", "Detector vote"),
    ("XCLIP", "X-CLIP"),
    ("embedding_head", "Embedding classifier"),
]:
    (r,) = [
        r
        for r in cls
        if r["method"] == m and r["sample"] == "matched" and r["site"] == "Combined"
    ]
    mat.append(
        [
            label,
            *[r[k] for k in ["tp", "fn", "fp", "tn"]],
            f"{100*float(r['accuracy']):.1f}",
        ]
    )
table("classification", mat)

folds = read(D / "fold_counts.csv")
assert len(folds) == 40
for r in folds:
    counts = [list(map(int, x.split("/"))) for x in list(r.values())[2:]]
    assert counts[0] == [sum(x) for x in zip(*counts[1:])], r
(O / "folds.tex").write_text(
    "".join(" & ".join(r.values()) + r" \\" + "\n" for r in folds)
    + r"\bottomrule"
    + "\n"
)
dev = read(D / "development_snapshot.csv")
table(
    "development",
    [
        [
            r["method"],
            r["speeds"],
            fmt(r["mae"]),
            fmt(r["bias"]),
            r["crossings"],
            fmt(r["frame_mae"]),
        ]
        for r in dev
    ],
)

# Keep timing and speed cohorts separate. Use archived timing intervals and
# resample videos within site for the new paired speed MAE intervals.
import numpy as np


def extra(name, columns, heading, rows):
    LAYOUTS[name] = (
        r"\begin{tabular}{@{}"
        + columns
        + r"@{}}\toprule"
        + "\n"
        + heading
        + r"\\\midrule"
        + "\n"
    )
    table(name, rows)


def num(value, factor=1):
    return f"{float(value)*factor:.2f}" if value != "" else "---"


def interval(lo, hi):
    return f"{float(lo):.2f} to {float(hi):.2f}" if lo != "" else "---"


evaluation = H / "evaluation_20261208"
ci_rows = []
matched = []
common = set.intersection(*complete)
sites = ["Pleasant Hill Path", "Rinehart Path", "West Orange Path"]
for site in ["Overall"] + sites:
    tag = site.split()[0].lower()
    subset = [r for r in details if site == "Overall" or r["site"] == site]
    videos = sorted(set((r["site"], r["video"]) for r in subset))
    rng = np.random.default_rng(20261208)
    weights = np.zeros((10000, len(videos)))
    for location in sites:
        idx = [i for i, key in enumerate(videos) if key[0] == location]
        if idx:
            weights[:, idx] = rng.multinomial(
                len(idx), np.full(len(idx), 1 / len(idx)), 10000
            )
    speedrows = []
    for m, label in zip(methods, labels):
        obs = [r for r in subset if r["method"] == m and r["prediction"] != ""]
        if not obs:
            continue
        groups = [
            [r["absolute_error"] for r in obs if r["video"] == v] for _, v in videos
        ]
        counts = weights @ np.array(list(map(len, groups)))
        totals = weights @ np.array(list(map(sum, groups)))
        valid = counts > 0
        sample = totals[valid] / counts[valid]
        low, high = ("", "")
        if sum(bool(g) for g in groups) > 1 and np.ptp(sample) > 0:
            low, high = np.quantile(sample, [0.025, 0.975])
        mae = mean(r["absolute_error"] for r in obs)
        rmse = math.sqrt(mean(r["absolute_error"] ** 2 for r in obs))
        ci_rows.append(
            dict(
                site=site,
                method=m,
                n=len(obs),
                mae=mae,
                low=low,
                high=high,
                rmse=rmse,
                valid=int(valid.sum()),
            )
        )
        speedrows.append([label, len(obs), fmt(mae), interval(low, high), fmt(rmse)])
    if speedrows:
        extra(
            "paired" + tag,
            "lrrrr",
            r"Method & Riders & MAE & 95\% interval & RMSE",
            speedrows,
        )
    for scope in ("all", "common_eight"):
        data = [
            r
            for r in read(evaluation / "crossings.csv")
            if r["site"] == site and r["scope"] == scope
        ]
        assert len(data) == 8
        if int(data[0]["eligible"]):
            extra(
                "times" + tag + scope.replace("_", ""),
                "lrrrrrr",
                r"Method & Returned & MAE & 95\% interval & RMSE & Bias & $\pm2$ (\%)",
                [
                    [
                        label,
                        r["returned"] + "/" + r["eligible"],
                        num(r["mae"]),
                        interval(r["mae_ci_low"], r["mae_ci_high"]),
                        num(r["rmse"]),
                        num(r["bias"]),
                        num(r["within_2"], 100),
                    ]
                    for label, r in zip(labels, data)
                ],
            )
    if site == "Overall":
        for label, c, x in zip(
            labels, archive("crossings", site), archive("excel_speeds", site)
        ):
            matched.append(
                [
                    label,
                    c["returned"] + "/70",
                    c["returned"] + "/53",
                    x["returned"] + "/34",
                    x["returned"] + "/26",
                ]
            )
write("paired_intervals.csv", ci_rows)
extra(
    "matched",
    "lrrrr",
    r"Method & All marks & Linked marks & All pairs & Linked pairs",
    matched,
)
extra(
    "commonrider",
    "lrrr",
    r"Method & Manual & Prediction & Absolute error",
    [
        [label, fmt(r["manual"]), fmt(r["prediction"]), fmt(r["absolute_error"])]
        for m, label in zip(methods, labels)
        for r in details
        if r["method"] == m and (r["video"], r["track"]) in common
    ],
)
extra(
    "sweep",
    "lrrrrrr",
    r"Cutoff & Returned & MAE & RMSE & Bias & $\pm2$ (\%) & Loss",
    [
        [
            r["threshold"],
            r["returned"] + "/" + r["eligible"],
            fmt(r["mae"]),
            fmt(r["rmse"]),
            fmt(r["bias"]),
            num(r["within_2"], 100),
            fmt(r["penalized_loss"]),
        ]
        for r in read(H / "development_threshold_sweep.csv")
    ],
)
runtime = [r for r in read(evaluation / "inference_time.csv") if r["site"] == "Overall"]
extra(
    "runtime",
    "lrrrrr",
    r"Stage & Calls & Median & Q1 & Q3 & Total",
    [
        [
            r["stage"].replace("_", " ").replace(":", " / "),
            r["n"],
            *[f"{float(r[k]):.4f}" for k in ("median_s", "q1_s", "q3_s", "total_s")],
        ]
        for r in runtime
    ],
)
for name, unit, last in [
    ("speeds", "speeds", "MAE (mph)"),
    ("crossings", "crossings", r"Within 2 mph (\%)"),
]:
    extra(
        "guided" + name,
        "lrrrrrr",
        r"& \multicolumn{2}{c}{Queue "
        + unit
        + r"} & \multicolumn{2}{c}{Replay "
        + unit
        + r"} & \multicolumn{2}{c}{"
        + last
        + r"}\\Method & Before & After & Before & After & Before & After",
        [list(r.values()) for r in read(D / ("guided_" + name + ".csv"))],
    )
