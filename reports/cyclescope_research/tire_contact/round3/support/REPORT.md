# Development support recovery

**Development, exploratory.** The holdout stayed sealed. The audit covers the 101 original support-routed riders and the 18 accepted riders. The experiment compares all 124 reference riders.

## Edge and original box support

The audit CSV records the physical segment endpoint clearance, the track-bottom-center projection onto the line, the nearest observed box position and size, and whether a verified detector box exists within two frames of each reference crossing. The reference frame is used only to score temporal support.

| Cohort | Riders | Both lines have a box within ±2 frames | Median projected clearance | Missing boxes near edge | Median nearest detected box (width × height) |
| --- | ---: | ---: | ---: | ---: | --- |
| Support-routed | 101 | 19 | 71.9 px | 52/111 | 115.2 × 76.6 px (N=158) |
| Accepted | 18 | 15 | 101.2 px | 1/3 | 92.1 × 73.0 px (N=36) |

52 of 111 unsupported crossings (46.8%) were within 48 pixels of the image edge, affecting 50 of the 101 riders. This is an association. The remaining misses show that proximity to an edge cannot account for the entire support problem. A box at a reference crossing also does not guarantee a usable automatic crossing estimate.

[Per-crossing edge, position, size and detection audit](crossing_audit.csv)

## Detector and tracker changes

All 81 development clips decoded. Detection windows and identity association use existing track geometry. No click or reference frame is supplied to detector inference or association. The control re-detects using v3 at 0.25. One factor changes in each arm: v2 weights, v3 at 0.05, track-centered tiles, or constant-velocity association. New boxes need neighboring detections or a nearby original observation to contribute support.

| Variant | Pleasant Hill | Rinehart | West Orange | All riders | Newly supported crossings with timing / newly supported | Frame MAE [95% video CI] |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Stored detector boxes | 2/11 (18.2%) | 26/86 (30.2%) | 7/27 (25.9%) | 35/124 (28.2%) | — | — |
| baseline | 3/11 (27.3%) | 41/86 (47.7%) | 10/27 (37.0%) | 54/124 (43.5%) | 19/36 | 0.94 [0.56, 1.55] |
| lower_confidence | 5/11 (45.5%) | 57/86 (66.3%) | 15/27 (55.6%) | 77/124 (62.1%) | 34/67 | 0.99 [0.58, 1.63] |
| tiled | 2/11 (18.2%) | 38/86 (44.2%) | 10/27 (37.0%) | 50/124 (40.3%) | 4/19 | 0.86 [0.68, 1.39] |
| tracker | 3/11 (27.3%) | 41/86 (47.7%) | 9/27 (33.3%) | 53/124 (42.7%) | 20/35 | 1.10 [0.69, 1.65] |
| earlier_checkpoint | 2/11 (18.2%) | 48/86 (55.8%) | 13/27 (48.1%) | 63/124 (50.8%) | 17/47 | 0.99 [0.52, 1.81] |

| Variant | Added unique rider-frame boxes | Added boxes overlapping another verified track | Wrong-track candidate events rejected | Duplicate candidate events |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1275 | 19 | 77 | 722 |
| lower_confidence | 2729 | 27 | 261 | 6301 |
| tiled | 306 | 2 | 24 | 298 |
| tracker | 1297 | 29 | 66 | 714 |
| earlier_checkpoint | 1399 | 23 | 65 | 447 |

The overlap and duplicate counts are box-quality diagnostics, not exhaustive false-positive labels. A candidate event can recur in overlapping windows. Assignment keeps one detection per target and frame, and does not treat an unassigned detection as false when ground truth is absent. The accepted new box count deduplicates by rider and frame.

## Selected change and routing

Lower confidence recovered the most two-crossing detector support. The same edge rule and ±2 mph criterion were kept. Track-gap thresholds were calibrated on the other development folds at a 90% target with at least ten calibration accepts. Both rerouted crossings need a proposal supported within two frames of its estimated crossing, and clear the 48 px edge gate.

| Site | Accepted / reference | Within ±2 mph | Precision [95% video bootstrap CI] |
| --- | ---: | ---: | ---: |
| Pleasant Hill Path | 2/11 | 2/2 | 100.0% [100.0%, 100.0%] |
| Rinehart Path | 14/86 | 14/14 | 100.0% [100.0%, 100.0%] |
| West Orange Path | 11/27 | 11/11 | 100.0% [100.0%, 100.0%] |
| Overall | 27/124 | 27/27 | 100.0% [100.0%, 100.0%] |

All observed accepts were correct, so the video bootstrap interval degenerates. This does not establish perfect reliability for future riders. The frozen design retains the original candidate where it had eligible support and uses lower-confidence redetection as a supplement.

[Raw development metrics](results.json) · [Frozen evaluation design](../b2/final_evaluation_design.json)

The final evaluator was not executed.
