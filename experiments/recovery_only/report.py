"""Render summaries without touching saved model runs."""

import csv
from pathlib import Path

here = Path(__file__).resolve().parent
rows = list(csv.DictReader((here / "results/summary.csv").open()))
lines = [
    """# CycleScope recovery-only comparison

The site keeps each method's existing live crossings and fills only missing ones. Archived research estimates remain separate. Full enhancement reruns methods on expanded trajectories and can move existing hits. Recovery also excludes stalled boundary tails from motion fits. The unguarded column isolates the effect of this filter. No method borrows another method's recovered times. Reference tire marks enter scoring only.

Development covers 124 speed references and 250 individual crossings across 82 videos. These descriptive results include development data used in model development. Baxter covers 38 speeds across 16 videos using cached model evidence and current geometry. Baxter was inspected while diagnosing edge stalls, so treat it as diagnostic. Original-video results will be written separately to results/baxter_fresh_summary.csv.

Each main cell gives count and mean absolute error. Speed errors use mph and crossing errors use frames. The last column compares only cases with predictions from all three configurations for that method. Its order is count, original, full, recovery. These matched subsets vary by method. The [summary CSV](results/summary.csv) includes median, 95th percentile, percentages within 1, 2 and 3 units, and separate metrics on newly covered cases.

Confidence is a support heuristic. Observed means a measured position exists at the predicted frame. Interpolated includes fractional frames and gaps within support. Extrapolated includes forward and reverse extensions. Unverified means no trajectory support. Human assistance indicates corrected trajectory inputs and does not imply manual approval of a prediction. Original detector hits retain automatic status.

## Validation

Frozen evidence reproduced 2,992 development and 912 Baxter website values including missing outputs. Live Baxter API checks matched all 912. Fresh development inference matched all 992 speed outcomes within 0.00001 mph. Two of 2,000 crossing checks differed by 0.00001864 frames for Ridge on fb2a07a08f rider 43. The [fresh check](results/dev_fresh.csv) retains both tolerance failures. An isolated keyframe edit on 64c1071e31 rider 467 triggered fresh inference. Six speeds changed, Line Strip stayed the same, and Original Box remained unavailable. Manual marks were unchanged.

The guard detects at least six near-stationary boundary boxes spanning at least 0.4 seconds following movement, in either time direction. It protects keyed tails and leaves stored boxes intact. It flagged 18 development trajectories and five Baxter trajectories. On Baxter c842626de9 rider 5, excluding 64 stalled samples changed Direction Shift from 7.34 to 18.30 mph against 17.83 mph manual. A real stop at the edge can resemble a stall. Review flagged estimates.

## Reproduction

From the repository root use cyclescope/.venv/bin/python with experiments/recovery_only/recovery_study.py --baxter, then verify.py and report.py in the same folder. live_check.py dev requires the original development videos. http_check.py reads the running API. edit_check.py uses a temporary job copy. The pending local Baxter request runs on the next successful CycleScope SSH connection, verifies SHA-256 digests, and runs live_check locally. Progress goes to cyclescope/.share/baxter-replay.log. Remove cyclescope/.share/pending-baxter.json to cancel before login.
"""
]
for site in dict.fromkeys(r["site"] for r in rows):
    lines.append("## " + site)
    for unit in ("mph", "frames"):
        d = {
            (r["method"], r["cohort"], r["stage"]): r
            for r in rows
            if r["site"] == site and r["unit"] == unit
        }
        lines.extend(
            [
                "",
                "### "
                + (
                    "Complete speeds in mph" if unit == "mph" else "Crossings in frames"
                ),
                "",
                "|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|",
                "|---|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for name in dict.fromkeys(k[0] for k in d):

            def cell(stage, cohort="available"):
                r = d[name, cohort, stage]
                error = f"{float(r['mae']):.3f}" if r["mae"] else "—"
                return r["n"] + " / " + error if cohort == "available" else error

            matched = (
                d[name, "same riders", "original"]["n"]
                + " / "
                + " / ".join(
                    cell(s, "same riders") for s in ["original", "full", "recovery"]
                )
            )
            lines.append(
                "|"
                + "|".join(
                    [
                        name.replace("_", " ").title(),
                        d[name, "available", "original"]["total"],
                        *[
                            cell(s)
                            for s in ["original", "full", "unguarded", "recovery"]
                        ],
                        matched,
                    ]
                )
                + "|"
            )
        lines.append("")
(here / "README.md").write_text("\n".join(lines))
