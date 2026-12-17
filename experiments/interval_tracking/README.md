# Targeted recovery of missing homography speeds

Ten active cyclists have candidate speeds. Seven meet the exploratory motion agreement rule. Review three for motion disagreement and keep the deleted Pleasant Hill case separate. No new manual boxes are required to inspect these proposals.

## Coverage

The 151 previously estimated speeds are held fixed. Every MAE below is in mph. The possible match row is conditional on confirming identity. The baseline and all expanded scenarios therefore have identical matched MAE on those original 151 cyclists, 0.757 mph.

| Site | Scenario | Returned | MAE | Added | Added MAE |
|---|---|---:|---:|---:|---:|
| Combined | before | 151/162 | 0.757 | 0 | — |
| Combined | corroborated | 158/162 | 0.756 | 7 | 0.743 |
| Combined | active | 161/162 | 0.768 | 10 | 0.944 |
| Combined | with possible match | 162/162 | 0.766 | 11 | 0.898 |
| Baxter | before | 38/38 | 0.834 | 0 | — |
| Baxter | corroborated | 38/38 | 0.834 | 0 | — |
| Baxter | active | 38/38 | 0.834 | 0 | — |
| Pleasant Hill Path | before | 10/11 | 0.675 | 0 | — |
| Pleasant Hill Path | corroborated | 10/11 | 0.675 | 0 | — |
| Pleasant Hill Path | active | 10/11 | 0.675 | 0 | — |
| Pleasant Hill Path | with possible match | 11/11 | 0.654 | 1 | 0.443 |
| Rinehart Path | before | 80/86 | 0.743 | 0 | — |
| Rinehart Path | corroborated | 84/86 | 0.748 | 4 | 0.844 |
| Rinehart Path | active | 86/86 | 0.765 | 6 | 1.051 |
| West Orange Path | before | 23/27 | 0.713 | 0 | — |
| West Orange Path | corroborated | 26/27 | 0.701 | 3 | 0.608 |
| West Orange Path | active | 27/27 | 0.724 | 4 | 0.782 |

## Individual results

| Video | Cyclist | Proposal | Flag | Manual | Estimated | Absolute error | Fit frames |
|---|---:|---|---|---:|---:|---:|---|
| 16f2efafd3 | 4562 | 4566 | identity review | 10.017 | 10.460 | 0.443 | 72323–72372 |
| 48ab20c30b | 5 | combined | strict | 5.425 | 5.378 | 0.047 | 19592–19721 |
| 64c1071e31 | 1 | combined | motion review | 10.390 | 9.953 | 0.438 | 2560–2602 |
| 8d8a7f7ee1 | 3 | flow | motion review | 17.515 | 20.006 | 2.491 | 10175–10201 |
| 9dca3bbe47 | 3 | combined | strict | 13.932 | 12.962 | 0.970 | 16740–16785 |
| b13b4a833d | 4 | combined | strict | 14.596 | 12.821 | 1.775 | 10024–10069 |
| eaa6b9cbc7 | 4 | combined | strict | 6.663 | 7.249 | 0.585 | 20087–20162 |
| 106f56e8a1 | 11 | combined | strict | 3.899 | 3.700 | 0.199 | 22136–22293 |
| 16f958a74b | 4 | combined | motion review | 13.468 | 12.163 | 1.305 | 19649–19674 |
| bfbd4f0f1e | 1 | combined | strict | 11.396 | 11.871 | 0.475 | 3787–3830 |
| bfbd4f0f1e | 4 | sam | strict | 10.974 | 9.823 | 1.151 | 15384–15444 |

## Tracking evidence

Counts are frames, including padding. The two flow directions overlap. Re-detections include only matched candidates. A frame with a mask or detection may subsequently fail the spatial or reliability checks.

| Video | Cyclist | Backward | Forward | Both | SAM 2 | Re-detected |
|---|---:|---:|---:|---:|---:|---:|
| 16f2efafd3 | 4562 | 53 | 22 | 0 | 25 | 19 |
| 48ab20c30b | 5 | 107 | 0 | 0 | 46 | 12 |
| 64c1071e31 | 1 | 38 | 60 | 27 | 28 | 10 |
| 8d8a7f7ee1 | 3 | 34 | 4 | 2 | 19 | 8 |
| 9dca3bbe47 | 3 | 28 | 44 | 28 | 23 | 13 |
| b13b4a833d | 4 | 44 | 38 | 38 | 23 | 11 |
| eaa6b9cbc7 | 4 | 81 | 22 | 12 | 38 | 13 |
| 106f56e8a1 | 11 | 135 | 2 | 2 | 59 | 31 |
| 16f958a74b | 4 | 49 | 3 | 3 | 23 | 11 |
| bfbd4f0f1e | 1 | 50 | 0 | 0 | 26 | 14 |
| bfbd4f0f1e | 4 | 67 | 11 | 11 | 26 | 7 |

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

