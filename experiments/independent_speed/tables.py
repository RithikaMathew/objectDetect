"""Build the readable tables from the scored replay."""

from pathlib import Path
from collections import Counter
import csv
import json

OUT = Path(__file__).resolve().parent / "results"


def load(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def render():
    summary = load("summary.csv")
    facility = load("facility.csv")
    speeds = load("speeds.csv")
    run = json.loads((OUT / "run.json").read_text())
    lines = [
        "# Development replay results",
        "",
        "Each arrow compares the experimental first pass with the same pass plus independent retry. Each of the eight variants ran on 250 eligible crossings and 124 eligible speed pairs from 82 videos. The counts are proposals, before automatic acceptance. See the [protocol](../README.md) for training, eligibility and timing details.",
        "",
        "## Coverage and error",
        "",
        "MAE is mean absolute error on returned predictions. The two tolerance columns count successes over the whole eligible set, including missing predictions in the denominator.",
        "",
        "| Method | Crossings / 250 | Frame MAE | Within ±2 frames / 250 | Speeds / 124 | Speed MAE (mph) | Within ±2 mph / 124 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    arms = list(zip(summary[::2], summary[1::2]))

    def pair(a, b, k, digits=0):
        def fmt(x):
            return f"{float(x):.{digits}f}" if x else "—"

        return fmt(a[k]) + " → " + fmt(b[k])

    def row(items):
        lines.append("| " + " | ".join(items) + " |")

    for a, b in arms:
        assert a["method"] == b["method"]
        row(
            [
                a["method"],
                pair(a, b, "crossings"),
                pair(a, b, "frame_mae", 2),
                pair(a, b, "within_2_frames"),
                pair(a, b, "speeds"),
                pair(a, b, "mph_mae", 2),
                pair(a, b, "within_2_mph"),
            ]
        )
    lines.extend(
        [
            "",
            "## Reliability of the additions",
            "",
            "Existing predictions were preserved. The intervals describe the change in available-sample speed MAE after adding observations. They are 95% video bootstrap intervals, conditional on having results in both arms. Positive changes indicate larger errors.",
            "",
            "| Method | New speeds | Within ±2 mph | New speed MAE (mph) | Change in MAE, interval (mph) | Model seconds before → after |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for a, b in arms:
        new = [
            r
            for r in speeds
            if r["method"] == a["method"] and not r["before"] and r["after"]
        ]
        good = sum(abs(float(r["after"]) - float(r["reference"])) <= 2 for r in new)
        row(
            [
                a["method"],
                str(len(new)),
                str(good),
                f"{float(b['new_speed_mae']):.2f}" if new else "—",
                f"[{float(b['mae_delta_low']):+.2f}, {float(b['mae_delta_high']):+.2f}]",
                pair(a, b, "compute_seconds", 3),
            ]
        )
    first, more = run["preprocessing_seconds"]
    lines.extend(
        [
            "",
            f"Shared preparation took {first:.2f} seconds for the first pass and {more:.2f} additional seconds for expanded evidence. The experiment used precomputed RT-DETR associations. These durations exclude the original detector run, media transfer, training and model loading. Some CPU jobs ran concurrently.",
            "",
            "## Facility agreement",
            "",
            "Each cell gives the signed difference between the available method mean and the corresponding workbook mean in mph, followed by the sample size. The workbook samples are separate facility observations. A smaller difference can reflect sampling changes.",
            "",
        ]
    )
    sites = sorted({r["site"] for r in facility})
    row(["Method"] + sites)
    lines.append("|---|---:|---:|---:|")
    row(
        ["Workbook mean"]
        + [
            next(
                f"{float(r['excel_mph']):.2f} ({r['excel_n']})"
                for r in facility
                if r["site"] == site
            )
            for site in sites
        ]
    )
    for a, b in arms:

        def entry(r):
            return (
                f"{float(r['difference_mph']):+.2f} ({r['n']})"
                if r["n"] != "0"
                else "—"
            )

        row(
            [a["method"]]
            + [
                " → ".join(
                    entry(r)
                    for r in facility
                    if r["method"] == a["method"] and r["site"] == site
                )
                for site in sites
            ]
        )
    lines.extend(
        [
            "",
            "## Reasons for unresolved crossings",
            "",
            "Each case gets the last rejection from its own retry. The [diagnostics](diagnostics.csv) retain the earlier radii and counts of discarded pose detections.",
            "",
        ]
    )
    preds = json.loads((OUT / "predictions.json").read_text())
    for a, b in arms:
        reasons = Counter()
        for p in preds.values():
            s = p["methods"][a["method"]]["retry"]
            if s and s["frame"] is None:
                reasons[s["attempts"][-1]["reason"]] += 1
        lines.append(
            "- **"
            + a["method"]
            + "**  "
            + ", ".join(f"{n} {reason}" for reason, n in reasons.most_common())
        )
    (OUT / "comparison.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    render()
