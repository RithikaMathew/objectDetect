import csv, sys, statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import fingerprint, DEST, HERE, METHODS

assert fingerprint() == (DEST / "frozen.sha256").read_text()
names = dict(
    zip(
        METHODS,
        [
            "Original Box",
            "Track-Based",
            "Direction Shift",
            "Ridge",
            "Logistic",
            "ResNet18",
            "Line Strip",
            "Pose",
        ],
    )
)


def read(name):
    with (DEST / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def fmt(x, n=2):
    return f"{float(x):.{n}f}" if x != "" else "—"


def pair(row, k, d=2):
    return " → ".join(fmt(row[s + k], d) for s in ["before", "after"])


summary = read("dev_summary") + read("baxter_summary")
detail = read("dev_detail") + read("baxter_detail")
control = read("no_pixels_summary")
lines = [
    "# Shared trajectory evidence across eight CycleScope methods",
    "",
    "**Development** · 82 clips, 250 reviewed crossings, 124 complete speeds. Pose returned 123 speeds at 0.75 mph MAE. On the 70 riders newly covered by Pose, MAE was 0.89 mph. The new results increase coverage. Mean error over returned speeds also rose for all eight methods.",
    "",
    "**Baxter diagnostic** · 16 clips, 76 crossings, 38 complete speeds. Direction Shift returned 38 speeds at 1.00 mph MAE. ResNet18 also returned 38, at 2.47 mph MAE. Full videos were unavailable. The image-dependent methods use verified cached outputs and geometric transfer only. Do not interpret their Baxter counts as full image replay results.",
    "",
    "## How to read the tables",
    "",
    "Each arrow compares the original output with the experimental output. Coverage counts require both crossings for the same rider. MAE is mean absolute error. Percentages are over returned speeds, inclusive of the threshold. Dashes mean no predictions. New MAE uses only riders with a missing baseline speed and a new complete speed. Total refers to the three development sites only. A short clip with one reviewed line contributes to crossing metrics only.",
    "",
]
for site in (
    "Total",
    "Pleasant Hill Path",
    "Rinehart Path",
    "West Orange Path",
    "Baxter",
):
    lines += ["## " + ("Development combined" if site == "Total" else site), ""]
    for unit in ("mph", "frames"):
        subset = [r for r in summary if r["site"] == site and r["unit"] == unit]
        assert len(subset) == 8
        n = subset[0]["total"]
        if unit == "mph":
            lines += [
                f"| Method | Complete / {n} | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |",
                "|---|---:|---:|---:|---:|---:|---:|",
            ]
        else:
            lines += [
                f"| Method | Crossings / {n} | MAE (frames) | Worst error (frames) |",
                "|---|---:|---:|---:|",
            ]
        for r in subset:
            entries = [
                q
                for q in detail
                if (q["site"] == site or site == "Total" and q["site"] != "Baxter")
                and q["method"] == r["method"]
                and q["unit"] == unit
            ]
            assert len(entries) == int(n)
            added = [
                abs(float(q["after"]) - float(q["reference"]))
                for q in entries
                if q["after"] and not q["before"]
            ]
            for stage in ("before", "shared", "after"):
                errors = [
                    abs(float(q[stage]) - float(q["reference"]))
                    for q in entries
                    if q[stage]
                ]
                assert len(errors) == int(r[stage])
                if errors:
                    assert (
                        abs(statistics.mean(errors) - float(r[stage + "_mae"]))
                        < 0.00006
                    )
                    for i in (1, 2, 3):
                        assert (
                            abs(
                                100 * sum(x <= i for x in errors) / len(errors)
                                - float(r[stage + "_within" + str(i)])
                            )
                            < 0.00006
                        )
            fields = [names[r["method"]], pair(r, "", 0), pair(r, "_mae")]
            if unit == "mph":
                fields += [pair(r, "_within" + str(i), 1) for i in (1, 2, 3)] + [
                    fmt(statistics.mean(added)) if added else "—"
                ]
            else:
                fields += [pair(r, "_max")]
            lines.append("| " + " | ".join(fields) + " |")
        lines += [""]
lines += [
    "## What new image evidence contributes",
    "",
    "The restricted control starts with each development model’s original hits. It can project a model-specific contact offset from the other gate, without reading new pixels. The full experiment adds the display trajectory replay, independent sampling and fresh image scores. This control was calculated after the diagnostic run using the frozen estimator. Historical Baxter inference may include supplemental detector support that was disabled in the development replay.",
    "",
    "| Development method | Original speeds | No new pixels | Full replay | No new pixels MAE | Full MAE |",
    "|---|---:|---:|---:|---:|---:|",
]
for name in METHODS[3:]:
    a, b = [
        next(
            r
            for r in group
            if r["site"] == "Total" and r["unit"] == "mph" and r["method"] == name
        )
        for group in (control, summary)
    ]
    lines.append(
        f"| {names[name]} | {a['before']} | {a['after']} | {b['after']} | {fmt(a['after_mae'])} | {fmt(b['after_mae'])} |"
    )
lines += [
    "",
    "## What each method estimates",
    "",
    "| Method | Independent recovery | Remaining limits |",
    "|---|---|---|",
    "| Original Box | Bottom center of adjacent measured boxes, with reviewed box corrections and supported fallback positions. | Requires an actual detector anchor. Purely manual tracks cannot establish this detector control. Adjacent speeds are sensitive to box jitter. |",
    "| Track-Based | Intersect the displayed bottom-center trajectory with the line and fit local velocity at its ends. | Clipped or lingering boxes can move the bottom center away from the physical tire. |",
    "| Direction Shift | Its own front proxy shifts 40% of box width along the heading. Fit from reliable interior positions in either time direction. | Requires movement. An incorrect endpoint or heading can bias an entire projection. |",
    "| Ridge | For missing hits only, evaluate the frozen image residual model around an unshifted bottom-center prior without a speed input. | The deployed model learned residuals around the original Direction Shift prior. The new prior and manual tracks are a distribution change. With no fresh pixels and no prior Ridge hit, there is no evidence for a Ridge correction. |",
    "| Logistic | Find an upward 0.5 transition in its crop probabilities or extrapolate a rising local trend. | Flat or reversed scores cannot establish a transition. |",
    "| ResNet18 | Same time-series procedure using only its own neural crop probabilities. | Occlusion, edge crops and nearly flat scores can shift or erase the crossing. |",
    "| Line Strip | Score the fixed strip around the original timing line in a rider-specific time window. | The classifier sees the line region. Other traffic can generate spurious transitions. Absent scores and no independent gate hit leave no rider-specific prediction. |",
    "| Pose | Intersect its own predicted tire points with the gate using signed distance. | A missing or ambiguous tire prevents a point observation. Single low-score points can be noisy. |",
    "",
    "### Evidence and safeguards",
    "",
    "The unmodified baselines come from the paired live-model replay on development clips. Existing published results remain separate. The intermediate shared arm merges eligible inferred, interpolated and manually corrected boxes. Original Box remains the raw control at that stage. The final arm fills missing shared-arm hits. Some shared hits differ from the original baseline. No enhanced Direction Shift times or speeds enter any other method. The deployed baselines retain their historical dependencies, including Direction Shift sampling windows and the Ridge prior.",
    "",
    "For new image windows, projected unshifted box positions select up to 49 real frames per line. Boxes can extend beyond the image. Only crops are clipped to real pixels. Missing image predictions may use that same model’s own opposite-gate crossing to infer a contact offset in box widths and project it on the motion path. This is model-specific trajectory transfer. It does not establish an independent visual observation at the second gate.",
    "",
    "The experimental code checks recording bounds, forward travel order, elapsed time and a 60 mph ceiling on new pairs. The new non-Direction-Shift fits also require the projected bottom center to be within 1.5 median box widths of the line in its normal direction. This removed physically implausible flat-score projections found during development. The earlier Direction Shift comparator retains its own rules. New estimates default to low confidence outside Direction Shift. Existing predictions are labeled separately. Unrated means a changed shared input without a calibrated confidence score. These labels are for review.",
    "",
    "Reference frames and derived reference speeds are used for scoring only. No manual point coordinates enter the motion fit. Human-edited boxes may reflect knowledge of the same clips. Some frozen weights saw development clips during training. These are descriptive results. The Baxter diagnostic uses the recorded pair for each rider. All 38 cache identities matched an earlier schema including track boxes, keys, observations, peer evidence, video hash, clock and gate. The older schema omitted the manual display frame list. The image model artifacts matched. No screenshot selected around a human crossing was used as input.",
    "",
    "### Website status",
    "",
    "The website already handles box edits and recalculates Track-Based geometry using displayed positions. The deployed inference worker passes saved boxes and keys to eligible models and can reuse archived predictions for eligible uncorrected tracks. Its original Ridge guard still excludes manual or keyed tracks. The uniform display merge across the other methods, new projected windows, model-specific recovery and confidence labels are experimental only. See [atomic_speed.py](../../cyclescope/service/atomic_speed.py), [worker](../../cyclescope/service/speed_method_jobs.py) and [inference](../../reports/cyclescope_research/tire_contact/live_deployment/infer.py).",
    "",
    "### Reproduction",
    "",
    "From experiments/shared_motion with the CycleScope interpreter, run signals.py, run.py dev, run.py baxter, checks/control.py and checks/report.py. The signal extractor reuses existing per-video files. Use an empty signals directory for new extraction. The development script fingerprints the experiment code and the Baxter runner verifies it. The fingerprint covers code, not all data artifacts. Input videos are checked against their stored SHA-256 before fresh extraction. The two detail CSVs include per-rider sources, tiers, input counts and cache filenames. The two summary CSVs include the intermediate shared-only arm.",
    "",
]
(HERE / "README.md").write_text("\n".join(lines))
paired = []
lines += [
    "## Same-rider speed comparison",
    "",
    "Only cyclists with a complete speed in both arms enter the paired MAE. New estimates are scored separately. No complete baseline speed was lost in this study.",
    "",
    "| Location | Method | Paired riders | Paired MAE before → after (mph) | Newly covered | New MAE (mph) |",
    "|---|---|---:|---:|---:|---:|",
]
for site in (
    "Total",
    "Pleasant Hill Path",
    "Rinehart Path",
    "West Orange Path",
    "Baxter",
):
    for name in METHODS:
        records = [
            r
            for r in detail
            if r["unit"] == "mph"
            and r["method"] == name
            and (r["site"] == site or site == "Total" and r["site"] != "Baxter")
        ]
        assert all(r["after"] for r in records if r["before"])
        common = [r for r in records if r["before"] and r["after"]]
        new = [r for r in records if not r["before"] and r["after"]]

        def mae(rows, k):
            if not rows:
                return ""
            return statistics.mean(
                abs(float(r[k]) - float(r["reference"])) for r in rows
            )

        a, b, c = mae(common, "before"), mae(common, "after"), mae(new, "after")
        lines.append(
            f"| {site} | {names[name]} | {len(common)} | {fmt(a)} → {fmt(b)} | {len(new)} | {fmt(c)} |"
        )
        paired.append(
            dict(
                site=site,
                method=name,
                paired=len(common),
                before=a,
                after=b,
                added=len(new),
                new_mae=c,
            )
        )
with (DEST / "matched.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(paired[0]))
    w.writeheader()
    w.writerows(paired)
(HERE / "README.md").write_text("\n".join(lines) + "\n")
