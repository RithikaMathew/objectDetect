"""Build a review list and tables from frozen predictions only."""

import csv
from pathlib import Path
from collections import Counter
from coverage_run import digest, OUT, write

assert digest() == (OUT / "coverage_freeze.txt").read_text().strip()


def read(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def load(suffix):
    return sum(
        (read("coverage_" + stage + "_" + suffix) for stage in ["dev", "baxter"]), []
    )


def key(r):
    return tuple(r[k] for k in ("dataset", "site", "video", "track", "pair"))


summary = load("summary")
detail = load("detail")
audit = load("audit")
original = {
    (r["video"], r["track"], r["line"]): r
    for r in read("stress")
    if r["method"] == "extrapolation" and r["offset"] == "0"
}
crop = [
    r
    for r in audit
    if r["dataset"] == "crop0" and (r["video"], r["track"], r["line"]) in original
]
assert len(crop) == len(original) == 81
for r in crop:
    prior = original[r["video"], r["track"], r["line"]]
    assert prior["label"] == r["first_check"]
    if prior["prediction"]:
        assert abs(float(prior["prediction"]) - float(r["strict"])) < 1e-7
assert (
    len(
        [
            r
            for r in detail
            if r["mode"] == "all" and r["dataset"] == "dev" and r["unit"] == "frames"
        ]
    )
    == 250
)
byline = {(key(r), r["line"]): r for r in audit}
pred = {(key(r), r["line"]): r for r in detail if r["mode"] == "all"}
review = []
for (identity, line), r in pred.items():
    if line or r["dataset"].startswith("crop"):
        continue
    item = {k: r[k] for k in ("dataset", "site", "video", "track", "pair")}
    item.update(mph=r["prediction"], confidence=r["tier"])
    for i in ["1", "2"]:
        hit = pred[identity, i]
        c = byline.get((identity, i), {})
        for name, val in [
            ("frame", hit["prediction"]),
            ("tier", hit["tier"]),
            ("source", c.get("kind") or c.get("reason") or "baseline"),
            ("seconds", c.get("seconds")),
            ("assisted", c.get("assisted")),
        ]:
            item["physical_" + i + "_" + name] = val
    item.update(reference_mph=r["target"], absolute_error=r["error"])
    review.append(item)
assert len(review) == 162
write("coverage_review", review)
report = [
    "# Direction Shift coverage study",
    "",
    "The 81 original crop results were reproduced rider by rider. First failures are mutually exclusive. Other checks may also fail.",
    "",
]
for reason, n in Counter(
    r["first_check"] for r in crop if not r["strict"]
).most_common():
    report.append(f"- {reason} ({n})")
report += [
    "",
    "Each table gives absolute errors over returned predictions. Percentages use returned speeds as the denominator. P95 uses linear interpolation. A dash means no estimate. The speed tier is the weaker of its two crossing tiers. Baseline hits keep their separate label. Confidence is a screening heuristic, not a probability.",
    "",
    "The high and medium rows are cumulative. The three time caps isolate the horizon with other confidence filters off. Forward and reverse each retain baseline crossings. Both excludes interpolation. All includes interpolation and has no confidence or time cutoff. Tier-only rows partition the all row.",
    "",
]
for ds, title in [
    ("dev", "Pleasant Hill, Rinehart and West Orange"),
    ("Baxter", "Baxter diagnostic"),
    ("crop0", "Original crop at the gate"),
    ("crop0.5", "Crop half a width earlier"),
]:
    report += ["## " + title, ""]
    for unit in ["frames", "mph"]:
        subset = [r for r in summary if r["dataset"] == ds and r["unit"] == unit]
        report += [
            "### "
            + (
                "Crossing errors in frames"
                if unit == "frames"
                else "Speed errors in mph"
            ),
            "",
            "| Configuration | Count | MAE | Median | P95 |"
            + (
                " Within 1 (%) | Within 2 (%) | Within 3 (%) |" if unit == "mph" else ""
            ),
            "|---|---:|---:|---:|---:|" + ("---:|---:|---:|" if unit == "mph" else ""),
        ]
        for r in subset:
            fields = ["mae", "median", "p95"] + (
                ["within1", "within2", "within3"] if unit == "mph" else []
            )
            name = (
                r["mode"]
                .replace("only_", "Tier only · ")
                .replace("cap", "Time cap ")
                .replace("legacy", "Original strict")
            )
            values = ["%.2f" % float(r[k]) if r[k] else "—" for k in fields]
            report.append(
                "| "
                + " | ".join([name, r["count"] + " / " + subset[0]["total"]] + values)
                + " |"
            )
        report += [""]
report += [
    "## Interpretation and reproduction",
    "",
    "The two simulated crops overlap. They withhold the exit and hold the other full-view Direction Shift estimate fixed. Only cases with an available counterpart enter simulated speed evaluation. Natural trials preserve all existing Phase 1 Direction Shift predictions. References are used for roster selection and scoring only. Predictions use playback timestamps where available.",
    "",
    "The estimator fits recent unclipped bottom centers and shifts the contact proxy forward by 40% of median width. Reverse projection uses early positions with the physical front of the bike unchanged. A two-point fallback, interpolation, clipped-only fit or assisted-track fallback receives low confidence. No fitted crossing can leave the recording. Estimated pairs must follow horizontal travel order, exceed one frame in duration and yield a positive speed of at most 60 mph. The ceiling is an experimental sanity check. Extension beyond gate endpoints and long extrapolation remain possible and warrant review.",
    "",
    "High requires at least six positions and at most 0.45 seconds. Medium requires at least four and at most one second. Both check span, gaps, size stability, residuals, gate extension, travel, incidence and estimated timing uncertainty. See candidates.py for numerical thresholds. The original strict algorithm additionally requires terminal clipping.",
    "",
    "Run coverage_run.py dev, then coverage_run.py baxter and coverage_report.py from this directory with the CycleScope interpreter. The Baxter step verifies the development code fingerprint in results/coverage_freeze.txt. Baxter was reviewed previously and is diagnostic. The freeze covers the experiment scripts and Direction Shift settings. No model fitting or annotation edits occur. Physical indices 1 and 2 mean left and right within the recorded pair, independent of displayed line numbering.",
    "",
]
report[1:1] = [
    "",
    "**Coverage rose from 34 to 123 of 124 development speeds and from 11 to 38 of 38 Baxter speeds.** Development rider 4562 in 16f2efafd3 has only one recorded box. Its speed remains missing. Reverse projection contributed most development recoveries. Forward projection contributed most Baxter recoveries.",
    "",
    "**Review Baxter job c842626de9, rider 5 first.** The merged path reached the left edge and lingered for roughly 70 frames. The two-point fallback projected from the end of that path. The forecast at 21233.69 differs by 76.69 frames from reference 21157. The speed was 7.25 mph against 17.83 mph. This low-confidence case stays in all reported metrics. A short forecast horizon can hide an unreliable starting point.",
    "",
    "Also review e1b67ab7f6 rider 3. Its new high-confidence crossing was within 0.40 frames, but the inherited crossing missed by 14.88 frames. Its speed error was 3.42 mph. Tiers describe the added estimates only. They cannot certify inherited evidence or whole-speed accuracy. Baxter has only one new high and one new medium speed.",
    "",
    "[Open the rider review list](results/coverage_review.csv). The two audit CSVs give fit diagnostics and first rejection reasons. They include predictions without references. Summary metrics include scored cases only.",
    "",
]
Path("COVERAGE.md").write_text("\n".join(report))
