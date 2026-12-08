# Guided Speed Recovery Results

## Pleasant Hill Status

No inference process is running. The 19 saved Pleasant Hill recovery sidecars are present and have no recorded errors; no saved review state or manual annotation was changed. The table is a diagnostic of those saved sidecars, not a homogeneous rerun under one current code fingerprint: their inference bundles come from multiple source versions, and none matches the current full 14-source fingerprint. No new video decoding or model inference was started after the interrupted refresh.

| Method | Saved speeds before → after recovery / 19 | New automatic crossing points | Manual-assisted points |
| --- | ---: | ---: | ---: |
| Original Bounding Box | 12 → 13 | 2 | 0 |
| Track-Based Speed | 16 → 17 | 2 | 0 |
| Direction Shift | 14 → 14 | 1 | 0 |
| Ridge Regression Correction | 15 → 15 | 0 | 0 |
| Before/After Logistic Regression | 17 → 17 | 0 | 0 |
| Before/After ResNet18 | 15 → 15 | 0 | 0 |
| Line-Strip Logistic Regression | 10 → 17 | 7 | 0 |
| YOLO11n-Pose | 10 → 14 | 4 | 0 |

All 19 have an automatic speed from at least one method both before and after this saved recovery pass. That union does not mean each method is complete or that each speed passed a common reliability rule. No assisted crossing candidate was saved for these Pleasant Hill riders.

The all-site operational before/after table below combines refreshed and older sidecars, so do not treat it as the final 160-rider coverage comparison. The independent development accuracy table uses the three consistent video-grouped folds; the preserved research baseline remains [Atomic Development Evaluation](ATOMIC_DEVELOPMENT_EVALUATION.md).

## Scope and safeguards

The current Missing second crossing queue contained 160 riders: 19 Pleasant Hill, 100 Rinehart, and 41 West Orange. All selected riders were in the development partition. The batch wrote separate review-only sidecars; it did not alter saved review states, manual annotations, original baselines, or holdout artifacts.

Automatic recovery uses other automatic crossing estimates only to select a local frame window. Each estimator then makes its own prediction from its own evidence; no other method’s final speed is copied. Manual-assisted candidates are counted separately and are excluded from the out-of-fold accuracy table. The three accuracy folds are video-grouped; no manual mark from a scored video was supplied as inference input.

## Current Queue Coverage

| Method | Baseline crossings / 320 | Recovered automatic crossings | After crossings / 320 | Baseline speeds / 160 | After speeds / 160 | Manual-assisted points / speed candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Bounding Box | 202 | 3 | 205 (64.1%) | 54 | 56 (35.0%) | 0 / 0 |
| Track-Based Speed | 207 | 6 | 213 (66.6%) | 63 | 67 (41.9%) | 0 / 0 |
| Direction Shift | 223 | 1 | 224 (70.0%) | 70 | 70 (43.8%) | 0 / 0 |
| Ridge Regression Correction | 247 | 2 | 249 (77.8%) | 93 | 94 (58.8%) | 0 / 0 |
| Before/After Logistic Regression | 294 | 1 | 295 (92.2%) | 134 | 135 (84.4%) | 1 / 1 |
| Before/After ResNet18 | 298 | 2 | 300 (93.8%) | 140 | 142 (88.8%) | 2 / 2 |
| Line-Strip Logistic Regression | 198 | 84 | 282 (88.1%) | 63 | 131 (81.9%) | 7 / 4 |
| YOLO11n-Pose | 251 | 20 | 271 (84.7%) | 96 | 113 (70.6%) | 1 / 0 |

The automatic-method union increased from 154/160 to 156/160 riders with at least one complete method-specific speed. The five initial no-speed riders are listed below; after recovery, 4 riders still have no automatic speed.

| Site | Video ID | Track ID |
| --- | --- | ---: |
| Rinehart Path | `25872f6e54` | 11 |
| Rinehart Path | `3e01893319` | 1 |
| Rinehart Path | `48ab20c30b` | 5 |
| Rinehart Path | `9cd1987d01` | 493 |
| Rinehart Path | `eaa6b9cbc7` | 4 |
| West Orange Path | `106f56e8a1` | 11 |

Still without an automatic speed after recovery:

| Site | Video ID | Track ID | Remaining evidence gap |
| --- | --- | ---: | --- |
| Rinehart Path | `48ab20c30b` | 5 | No supported crossing on line 1; box/track methods also see multiple candidates on line 2. Learned methods do not recover line 1. |
| Rinehart Path | `9cd1987d01` | 493 | No pair of supported crossings after bounded recovery. |
| Rinehart Path | `eaa6b9cbc7` | 4 | No method supports line 1. Track-Based Speed has only an interpolated line-2 crossing. |
| West Orange Path | `106f56e8a1` | 11 | No supported line-1 crossing; box/track methods find ambiguous candidates on line 2, and pose returns no usable pair. |

### Pleasant Hill: all 19 queue riders

| Video ID | Track | Auto speeds before → after | Methods with new automatic point(s) | Assisted methods |
| --- | ---: | ---: | --- | --- |
| `3b65fdaa22` | 1 | 4 → 5 | pose | none |
| `3ee3c416cb` | 1 | 7 → 8 | line_strip | none |
| `54b848d73d` | 13 | 4 → 4 | none | none |
| `54b848d73d` | 21 | 7 → 8 | line_strip | none |
| `54b848d73d` | 23 | 7 → 7 | none | none |
| `54b848d73d` | 26 | 3 → 4 | pose | none |
| `54b848d73d` | 27 | 5 → 5 | direction_shift | none |
| `54b848d73d` | 31 | 6 → 6 | none | none |
| `54b848d73d` | 32 | 5 → 6 | line_strip | none |
| `54b848d73d` | 35 | 7 → 7 | none | none |
| `54b848d73d` | 4 | 7 → 7 | none | none |
| `54b848d73d` | 45 | 6 → 7 | pose | none |
| `5e5fd6466d` | 2 | 6 → 8 | line_strip; pose | none |
| `85aedb7b01` | 19 | 6 → 8 | original_box; track_based | none |
| `a5ae4ba78a` | 13 | 6 → 7 | line_strip | none |
| `a5ae4ba78a` | 2 | 7 → 7 | none | none |
| `a5ae4ba78a` | 9 | 6 → 7 | line_strip | none |
| `d01631903d` | 5 | 7 → 7 | none | none |
| `f3c566b1c6` | 33 | 3 → 4 | original_box; track_based; line_strip | none |

The complete 160-rider, per-method audit is in `guided_recovery_queue.csv`. `manual_assisted_crossings` are suggestions centered using an existing mark; they are not included in automatic coverage or automatic accuracy.

## Independent Development Accuracy

The out-of-fold benchmark contains 248 independent crossings across 124 riders. MAE intervals are 95% bootstrap intervals resampling videos. Speed accuracy is reported as the share within ±2 mph among returned speeds.

| Method | Crossings before → after | Crossing MAE before → after, frames | Within ±2 frames before → after | Speeds before → after / 124 | Speed MAE before → after, mph | Within ±2 mph before → after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Bounding Box | 140 (56.5%) → 156 (62.9%) | 4.89 [4.31, 5.47] → 4.80 [4.28, 5.38] | 15.0% → 17.3% | 27 → 40 | 1.30 [0.99, 1.65] → 1.18 [0.93, 1.47] | 77.8% → 80.0% |
| Track-Based Speed | 96 (38.7%) → 131 (52.8%) | 4.15 [3.63, 4.67] → 4.06 [3.65, 4.47] | 13.5% → 17.6% | 4 → 24 | 0.63 [0.46, 0.77] → 1.05 [0.66, 1.49] | 100.0% → 79.2% |
| Direction Shift | 153 (61.7%) → 162 (65.3%) | 1.51 [1.25, 1.81] → 1.73 [1.41, 2.04] | 71.9% → 69.8% | 36 → 45 | 0.53 [0.41, 0.64] → 0.70 [0.54, 0.89] | 100.0% → 95.6% |
| Ridge Regression Correction | 186 (75.0%) → 186 (75.0%) | 2.49 [2.14, 2.81] → 2.49 [2.12, 2.85] | 57.0% → 57.0% | 65 → 65 | 1.12 [0.81, 1.50] → 1.12 [0.80, 1.53] | 83.1% → 83.1% |
| Before/After Logistic Regression | 205 (82.7%) → 212 (85.5%) | 2.79 [2.38, 3.23] → 2.80 [2.36, 3.25] | 54.6% → 54.7% | 83 → 89 | 1.13 [0.90, 1.37] → 1.11 [0.88, 1.35] | 85.5% → 85.4% |
| Before/After ResNet18 | 207 (83.5%) → 207 (83.5%) | 2.52 [2.19, 2.86] → 2.52 [2.21, 2.86] | 57.0% → 57.0% | 87 → 87 | 0.94 [0.77, 1.13] → 0.94 [0.77, 1.13] | 92.0% → 92.0% |
| Line-Strip Logistic Regression | 118 (47.6%) → 201 (81.0%) | 2.81 [2.11, 3.67] → 2.70 [2.27, 3.22] | 54.2% → 53.2% | 34 → 83 | 0.82 [0.64, 1.02] → 0.98 [0.82, 1.13] | 94.1% → 89.2% |
| YOLO11n-Pose | 138 (55.6%) → 138 (55.6%) | 2.84 [2.30, 3.46] → 2.84 [2.25, 3.51] | 58.7% → 58.7% | 42 → 42 | 0.98 [0.66, 1.33] → 0.98 [0.69, 1.34] | 88.1% → 88.1% |

Manual marks are used only as scoring references in this table. Empty proposals remain in the full denominators. A recovered point that was already present is not counted twice.

## Reliability and Failure Reasons

The queue had 155/160 riders with at least one automatic method speed before recovery. The existing frozen reliability acceptance rule is implemented only for Direction Shift; 56 queue riders have an accepted Direction Shift estimate. This is not a shared reliability certification for all eight methods. On the independent development benchmark, the frozen policy accepted 27/124 riders; all 27 accepted pairs were within ±2 mph, with a small-sample exact 95% precision interval of 87.2–100%. The remaining methods have proposals and review warnings but no comparable automatic acceptance policy, so “speed returned” must not be read as “reliability passed.”

| Method | Missing speeds | Recorded failure reasons |
| --- | ---: | --- |
| Original Bounding Box | 106 | 65 saved path did not bracket a line; 15 detection gaps; 15 insufficient support/timing; 11 ambiguous crossings |
| Track-Based Speed | 97 | 83 saved path did not bracket a line; 14 insufficient support/timing; 12 ambiguous crossings; 5 excessive gaps |
| Direction Shift | 90 | 90 unavailable direction-shift crossings after support checks |
| Ridge Regression Correction | 67 | 67 incompatible/missing Direction Shift prior or rider crop |
| Before/After Logistic Regression | 26 | 23 unsupported before/after transitions |
| Before/After ResNet18 | 20 | 21 unsupported before/after transitions |
| Line-Strip Logistic Regression | 97 | 100 unsupported transitions under the current line-strip rule |
| YOLO11n-Pose | 64 | 73 missing usable pose/contact crossings |

## Findings

- Line-Strip had the largest recoverable failure class. Shared automatic windows plus a fresh, method-specific strip trace added 87 crossing points and increased complete method speeds from 60 to 130 in the pending queue. Out-of-fold accuracy must be consulted alongside that coverage gain.
- YOLO11n-Pose added 17 automatic crossings and 15 complete speeds in the queue, supporting nearby-frame recovery when boxes provide a crop; it does not eliminate unsupported contact points.
- Bounded geometry recovered a small number of crossings. Original boxes and Track-Based Speed retain different gap policies; neither was broadened into long, unvalidated extrapolation.
- Ridge still depends on a compatible Direction Shift prior and crop. The earlier redetected-prior refit worsened crossing MAE (2.09 to 2.70 frames on 18 crossings), so it is not enabled indiscriminately.
- Five riders remain without an automatic speed if listed above. Visual invisibility, a track that does not span both lines, ambiguous repeated crossings, and unsupported crops remain legitimate abstention causes.
- Existing manual marks yielded 13 method-specific assisted crossing suggestions and 9 complete assisted speed candidates (Logistic 1, ResNet18 2, Line-Strip 6). These came from Rinehart and West Orange; none of the 19 Pleasant Hill riders had an assisted candidate. They are separate from automatic recovery and have no independent accuracy score against the guiding marks.
- No manual annotations were added. Any of the three residual riders could still be recoverable after a reviewer resolves track identity or crossing ambiguity, but the available evidence does not justify an automatic speed.

## Artifacts

- `guided_recovery_queue.csv`: all pending riders with per-method before/after speeds, new automatic crossings, and manual-assisted counts.
- `guided_recovery_summary.json`: machine-readable aggregate metrics and bootstrap intervals.
- `guided_recovery_fold0.json` through `guided_recovery_fold2.json`: video-grouped out-of-fold development predictions.
- `ATOMIC_DEVELOPMENT_EVALUATION.md` and `ATOMIC_FAILURE_AUDIT.md`: preserved original baselines and prior diagnostics.
