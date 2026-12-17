# Independent projection beyond the timing strip

Open Speed Analysis, choose a rider under Experimental Homography Comparison, and expand **Spatial extrapolation and independent calibration** within the Projection Viewer. The original viewer still shows the previous experiments. The new section always starts from audited anchor positions. Its controls are independent of the older trajectory selector.

[Matched results by location and method](matched.csv) · [Per-rider speeds](lateral.json) · [Fit diagnostics and road outline](comparison.json) · [Development Pose coordinates](pose.json)

## Evaluation design

This is a diagnostic sensitivity analysis. Baxter had already been inspected. There is no claim of unseen-test improvement. No manual crossing labels or tire annotations were used as prediction inputs. Existing manual box edits and tracker-supported positions can influence both comparisons. The 124 development and 38 Baxter references are used to calculate errors after fitting. Some Pose weights have seen development examples. The speed study's test partition remains excluded.

* Frozen study repeats the historical selection, which excluded tracker positions sharing a frame with display-only inference. Evidence audit checks these against active boxes, prioritizes manual keys, flags stalled and unsupported rows and tests short interpolations against an anchor-only fit. The earlier audit’s recovery addendum retained accepted frozen speeds. The audit-only row refits all riders.
* The new inside control starts from audit positions labeled detector, manual or tracker and eligible for the fit before spatial selection. It omits display interpolation and temporal continuation, so its scores can differ from both historic versions. The only change across new box modes is the allowed spatial range.
* The four original endpoints map to (0,0), (0,1), (1,0), (1,1). The longitudinal coordinate is scaled by the recorded line separation. Sides +50% retains 0 ≤ u ≤ 1 and −0.5 ≤ v ≤ 1.5. The transverse margin uses normalized units. No physical width has been inferred. A larger margin does not add calibration evidence. The code rejects proximity to the transform horizon.
* Select the longest continuous span, breaking at gaps over 0.25 s, subsampling to at most 90 positions. Require 12 positions, 0.60 s and 12 ft. Estimate longitudinal speed from the median of pairwise slopes spanning at least one third of the interval. Apply the original speed range, residual, half-trajectory stability and ±2 pixel sensitivity checks. Expanded spans can introduce noise or curvature and fail these checks. Positions selected for screening may still produce no speed.
* The side-only recovery variant keeps frozen speeds, then uses Evidence Audit, then 25% and 50% side margins for remaining gaps. This yields 94/124 development and 30/38 Baxter at 0.719 and 1.043 mph MAE. It is separate from refitting every rider at 50%. The two other recovery variants expand all edges.

## Main results

| Model | Development coverage | MAE mph | Baxter coverage | MAE mph |
|---|---:|---:|---:|---:|
| Frozen H | 52/124 | 0.621 | 15/38 | 1.173 |
| Audit refit | 50/124 | 0.612 | 18/38 | 1.223 |
| Inside anchor control | 51/124 | 0.618 | 18/38 | 1.216 |
| Sides +25% | 77/124 | 0.707 | 24/38 | 0.980 |
| Sides +50% | 90/124 | 0.741 | 30/38 | 0.873 |
| Ends +25% | 44/124 | 1.018 | 10/38 | 2.109 |
| All edges +25% | 60/124 | 0.917 | 4/38 | 1.047 |
| All edges +50% | 71/124 | 0.914 | 8/38 | 0.781 |
| Pose contact, sides +50% | 52/124 | 1.439 | unavailable | — |

The development side-only refit at 50% returns 5/11 at Pleasant Hill (0.630 mph MAE), 68/86 at Rinehart (0.801) and 17/27 at West Orange (0.536). Relative to the inside control, errors on the 49 shared development riders change from 0.638 to 0.659 mph. On 18 shared Baxter riders the corresponding change is 1.216 to 1.022 mph. These are partial-track estimates compared with manual whole-gate averages. Changes in actual cyclist speed can contribute to the difference.

### Baxter paired comparison

| Existing method | Full coverage | Matched riders | Method MAE mph | Sides +50% MAE mph |
|---|---:|---:|---:|---:|
| Track-Based | 38 | 30 | 1.984 | 0.873 |
| Direction Shift | 38 | 30 | 0.539 | 0.873 |
| Pose | 34 | 26 | 1.469 | 0.840 |
| Original Box | 25 | 22 | 2.390 | 0.983 |
| Ridge | 9 | 6 | 0.887 | 0.859 |
| Logistic | 37 | 30 | 2.483 | 0.873 |
| ResNet18 | 38 | 30 | 2.196 | 0.873 |
| Line Strip | 16 | 12 | 1.545 | 0.996 |

Pairs differ by row. No additional rider lacking all eight estimates gained a speed. Do not substitute H results into the eight methods. The eight remaining Baxter failures include two unstable trajectories, two outside the expanded area, two short durations, one short displacement and one insufficient sample count.

## Position checks

Of 1,111 Baxter positions marked outside in the evidence audit, 898 fall in the saved Travel Lane polygon. A polygon represents the drawn area only. The background may be another recording and the boundary is not a survey.

* 14d0230408 #8 has eight screened positions in 0.234 s and 2.30 ft. Sides +50% yields 59 positions, including 51 outside the original rectangle, 24.70 ft, 1.935 s and 9.091 mph versus 8.808 manual. The saved road contains 39 of 65 outside positions.
* c6f7a12238 #1 has 71 outside, 54 unverified or coasted and five continuation samples. Only four of 130 bottom centers fall in the drawn travel lane. Sides +50% gives seven positions spanning 3.40 ft in 0.267 s. Expanding all edges by 50% gives 6.91 ft. Neither passes. It is impossible to resolve physical tire location from the reference still alone.

The deployed tire Pose checkpoint was run on eligible, matching development boxes using the existing padded crop, single detection and 0.35 keypoint confidence checks. Unlike ordinary Pose crossing detection, this experiment retains full image coordinates before measuring signed distance to a line. Of 5,993 paired frames, 904 moved inside and 324 moved outside when using the estimated tire point. Median absolute offsets were 21.4 px horizontally and 13.6 px vertically. On 50 shared riders, restricting both inputs to frames with a valid Pose point, box MAE was 0.751 mph versus 1.451 for tire Pose with the same lateral allowance. The point definitions can change eligibility. These results cannot establish true tire location on Baxter. Cached Pose hits are projected onto timing lines and lack a dense trajectory. SSH was refused and local originals were unavailable.

## Independent calibration and interactions

Use a real ground rectangle. Enter both measured sides in feet. Select points A, B, D, C around its perimeter. AB is across the facility and AC runs along it. Reposition any point by selecting its letter. The experimental map converts u and v to feet with length and width. Longitudinal speed uses only the first component. Save local area stores an editable preset for the current video and surface in browser storage. It does not change the study or interaction pipeline. Four corner correspondences fit exactly by construction. Validate additional measured landmarks and camera stability before interpreting results. No independently measured larger rectangle was found in the study jobs. Drawing a larger quadrilateral and assigning the original line distance would change scale without evidence.

Use one common plane where pavement is coplanar. Distinct planes may be needed at raised sidewalks or grade breaks. Align them to a shared surveyed coordinate frame before calculating cross-facility distances, and handle changes of surface explicitly. Independent local origins cannot be compared directly.

The current uncalibrated interaction branch uses projected image overlap and occupancy. The existing calibrated branch supports world correspondences, a calibration hull, local velocities and assumed object dimensions. A verified map could improve physical separation, velocity and conflict-zone boundaries. TTC depends on footprint and motion assumptions. PET measures time, so its benefit depends on improving identification of shared space and entry/exit events. A single tire point does not locate an entire vehicle footprint. Evaluate calibrated versus pixel timing on the same independently annotated encounters, including missed conflicts, false positives, timing error and surveyed clearance. No such accuracy gain was measured here. See [FHWA surrogate safety measures](https://www.fhwa.dot.gov/publications/research/safety/10020/).

## Files

The replay sequence is pose.py, evaluate.py, lateral.py. The scripts use exclusive creation for saved results. Reproduce in a new sibling experiment folder to preserve this snapshot. The website reads lateral.json for comparisons against Sides +50%. The first exploratory summary.csv uses a different comparator, recovery at all edges +25%, so use matched.csv for the tables above.

## Frame-edge extension

[Separate results](edges.csv) are generated by edges.py using the unchanged calibration correspondences and longitudinal scale. Edge strip accepts supported points anywhere across the visible surface between the two extended end lines (0 ≤ u ≤ 1). Entire frame removes both coordinate bounds. All stability checks remain. Extrapolation assumes the same physical plane and does not establish that every point belongs to it.

Baxter edge strip returned 36/38 at 0.771 mph MAE. On the 30 riders shared with Sides +50%, MAE changed from 0.873 to 0.828 mph. Direction Shift returned 0.554 mph on the 36 matched riders. Entire frame returned 6/38 because 31 fits failed motion stability and one failed endpoint sensitivity. Development returned 90/124 at 0.740 mph for edge strip and 71/124 at 0.915 mph for entire frame. The edge_fill row retains lateral recovery speeds before trying edge strip and then entire frame.

Open Video library → a folder → Homography. Choose the surface, draw across AB, along BD and across DC, then enter measured AC and AB distances in feet. Save in the current browser. In the study Projection Viewer select Independent four-point area, choose the same surface and load the folder calibration. Check the camera alignment and evaluate. Saved areas are local to that browser, origin, folder, dimensions and surface. Standalone drawing does not require a timing gate or a study record.
