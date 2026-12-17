from pathlib import Path
import csv, json

D = Path(__file__).resolve().parent


def table(file):
    with (D / file).open() as f:
        return list(csv.DictReader(f))


def f(x):
    return f"{float(x):.3f}" if x else "—"


def line(*cells):
    print("| " + " | ".join(map(str, cells)) + " |")


print("""# Targeted recovery of missing homography speeds

Ten active cyclists have candidate speeds. Seven meet the exploratory motion agreement rule. Review three for motion disagreement and keep the deleted Pleasant Hill case separate. No new manual boxes are required to inspect these proposals.

## Coverage

The 151 previously estimated speeds are held fixed. Every MAE below is in mph. The possible match row is conditional on confirming identity. The baseline and all expanded scenarios therefore have identical matched MAE on those original 151 cyclists, 0.757 mph.

| Site | Scenario | Returned | MAE | Added | Added MAE |
|---|---|---:|---:|---:|---:|""")
for r in table("summary.csv"):
    if r["scenario"] == "with_possible_match" and r["site"] not in [
        "Combined",
        "Pleasant Hill Path",
    ]:
        continue
    line(
        r["site"],
        r["scenario"].replace("_", " "),
        r["n"] + "/" + r["total"],
        f(r["mae"]),
        r["additional"],
        f(r["additional_mae"]),
    )
print("""
## Individual results

| Video | Cyclist | Proposal | Flag | Manual | Estimated | Absolute error | Fit frames |
|---|---:|---|---|---:|---:|---:|---|""")
for r in table("errors.csv"):
    line(
        r["video"],
        r["track"],
        r["method"],
        r["flag"],
        f(r["manual"]),
        f(r["mph"]),
        f(r["error"]),
        r["first"] + "–" + r["last"],
    )
print("""
## Tracking evidence

Counts are frames, including padding. The two flow directions overlap. Re-detections include only matched candidates. A frame with a mask or detection may subsequently fail the spatial or reliability checks.

| Video | Cyclist | Backward | Forward | Both | SAM 2 | Re-detected |
|---|---:|---:|---:|---:|---:|---:|""")
for r in json.loads((D / "proposals.json").read_bytes()):
    line(
        r["video"],
        r["track"],
        *[r["counts"][k] for k in ["back", "forward", "both", "sam", "redetected"]],
    )
print("""
## Interpretation and limitations

- **Annotation-assisted evaluation.** The two manual marks bound decoding with 12 frames of padding per end. Neither elapsed manual crossing time nor manual speed is used to fit or rank candidates. Window selection can still affect coverage and error. This is a targeted diagnostic on known misses, not an independent validation of automatic detection. Baxter was unchanged. No reserved holdout footage was used.
- **Motion.** Optical flow followed image features backward and forward, restarting at saved anchors. Features must move and round-trip within 1.5 pixels. Opposing predictions more than 24 pixels apart are dropped from the combined flow. Saved manual boxes supersede detector and tracker positions. Tracker propagation is evidence of movement, not a new independent detector observation.
- **Models.** The existing RT-DETR checkpoint was evaluated every fourth frame on original and locally contrast-enhanced images, keeping cyclist candidates spatially consistent with the track. For example, the West Orange night clip 16f958a74b had detections on 11 sampled originals versus four enhanced frames. Using both protects against losses from enhancement. SAM 2.1 Tiny propagated an existing box every third frame in both directions. The cached masks are represented by their boxes. No model was trained. Detector and SAM results are reused when recalculating, with inconsistent mask prompts disabled.
- **Selection.** Try the combined, SAM, flow and re-detected paths in that order within each reliability tier. Favor fits within 15% of another eligible path. Strict fits need 12 samples, 0.60 s, 12 ft, stable residuals, consistent half-slopes and calibration perturbation checks. Flag a flow/SAM speed ratio above 1.25 for review. The paths share anchors and proposals, so agreement is a screening heuristic, not independent replication. An isolated motion segment may have a different speed from the entire manual interval.
- **Identity.** Rinehart 9dca3bbe47 #3 travels left below a second cyclist. Vertical and center-distance gating reject incompatible re-detections. Pleasant Hill #4562 stays deleted. SAM propagation from its single saved box gave median IoU 0.502 with #4566 and 0.162 with #4565. Both existing tracks fit, at 10.460 and 9.05 mph respectively. Confirm identity before linking records. No new track or merge was created.
- **Trailer.** For the right-moving trailer cyclist, a separate diagnostic uses the median x of mask pixels near the bottom of the leading 35% of the silhouette. It estimated 3.822 mph against 3.899 manual, an absolute error of 0.076 mph versus 0.199 for the combined box fit. This is a single-case proxy for tire contact. The published aggregate keeps the standard selection and does not substitute the better outcome.
- **Adaptive displacement.** With the original evidence, requiring at least 12 positions over 0.60 seconds and strict stability checks while permitting 5.5 ft accepts 5.832 ft over 0.667 s for eaa6b9cbc7 #4. It yields 5.963 mph, an error of 0.700. Automatic recovery instead spans about 24.7 ft and has an error of 0.585. There is no reason from this case to lower the global threshold.
- **Website.** Select Homography Review beside Speed Analysis. Choose a path to inspect individual estimates. Returning from the live editor reloads corrections. Recalculate trajectory repeats motion tracking and fitting on the current interval. It does not retrain models, rerun neural inference, update the published study or write annotations. Saved candidate boxes only cover the original padded interval. If marks are moved outside it, fresh neural inference would be needed for those additional frames.

[Individual estimates and alternatives](errors.csv) · [Coverage and accuracy](summary.csv) · [Adaptive test](adaptive.json) · [Frame-level proposals](proposals.json)
""")
