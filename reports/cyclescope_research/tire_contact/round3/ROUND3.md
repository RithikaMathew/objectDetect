# Round 3

## Gate B0

**Development, exploratory.** Reported metrics use the existing video-grouped development folds. The data loader checks every video request against the frozen development allowlist. The nine holdout marks without crops are an existing aggregate supplied in do2.md. No holdout labels, crops, predictions or metrics were used.

## Why crops were missing

61 development marks lacked original box crops. That includes two excluded duplicate-line marks, so the comparison denominator is 59 eligible missing marks and 192 crop-covered marks.

| Reason | Pleasant Hill Path | Rinehart Path | West Orange Path | Total |
| --- | ---: | ---: | ---: | ---: |
| Manual keyframes only | 0 | 0 | 0 | 0 |
| Gap around click exceeds interpolation support | 0 | 3 | 0 | 3 |
| Saved click linked to old ID in merged lineage | 0 | 0 | 0 | 0 |
| Unsupported box near click | 7 | 28 | 11 | 46 |
| Decode or crop-generation failure | 0 | 0 | 0 | 0 |
| Two saved clicks on the same line | 2 | 0 | 0 | 2 |
| Box available, missing crossing anchor | 2 | 8 | 0 | 10 |

The per-mark audit contains secondary evidence such as the distance in frames to the nearest box, exact-box status, manual keyframes and old-lineage matches. [Missing crop inventory](missing_crops.csv)

## Selection bias

| Characteristic | With crop | Without crop |
| --- | ---: | ---: |
| Pleasant Hill Path | 14/192 | 9/59 |
| Rinehart Path | 133/192 | 39/59 |
| West Orange Path | 45/192 | 11/59 |
| Direction, image right | 111/192 | 50/59 |
| Direction, image left | 81/192 | 7/59 |
| Direction, unknown | 0/192 | 2/59 |
| Annotation, original | 149/192 | 43/59 |
| Annotation, manually added | 19/192 | 6/59 |
| Annotation, merged | 21/192 | 7/59 |
| Annotation, reidentified | 3/192 | 3/59 |
| Mean human gate speed, mph (marks with a rider speed) | 12.16 (N=190) | 11.84 (N=58) |

The speed comparison is descriptive and weights each mark equally. Both clicks can contribute the same rider speed.

| Crop stratum | Method | Predictions | Frame MAE [95% video bootstrap CI] | Speed pairs | Speed MAE [95% CI], mph |
| --- | --- | ---: | ---: | ---: | ---: |
| with_crops | box | 141/192 | 4.89 [4.32, 5.51] | 27 | 1.30 [0.99, 1.63] |
| with_crops | direction_shift | 149/192 | 1.50 [1.26, 1.74] | 31 | 0.66 [0.48, 0.88] |
| without_crops | box | 0/59 | — | 0 | — |
| without_crops | direction_shift | 1/59 | 11.06 [11.06, 11.06] | 0 | — |

The missing subset tilts toward image-right travel and has a larger Pleasant Hill share. Speed and the share of manually added tracks are closer. The major difference is geometric support. Only one of the 59 missing eligible marks has a shifted-box result, so its error cannot characterize this group.

## Recovery options

**Detector and tracker.** Slurm array 54289939 reran the CycleScope RT-DETR checkpoint at the saved review frame. The click selected a nearby candidate box, so rider identity uses label information. The known click frame also indexes the detector seed. This tests box availability and local track support only. It cannot validate independently estimated crossing times. The existing forward/backward optical-flow tracker needed at least two neighboring boxes on each side for the supported result.

| Detector outcome | Marks |
| --- | ---: |
| ambiguous candidate | 1 |
| no detection near click | 51 |
| supported bidirectional track | 9 |

[Detector proposals and flow outcomes](detector_recovery.json)

**Line strip.** An 80 px strip around the physical line supplies 217 geometry-timed windows and 10,633 crops, including 25 marks that lacked the original box crop. The strip uses no bounding box to select pixels. A coarse track-derived passage window and travel direction are still required for associating a rider. The candidate window excludes click-frame information at inference. Training uses existing before/after labels.

**Human review.** All cases with no proposal remain in the eligible denominator and route to review.

## Development comparison

Three initializations of the convex before/after classifier use the same features, folds and regularization. The tables show the first fixed seed. Seed variability below uses all three. Prediction error conditions on a proposal.

### All eligible marks

| Method | Predictions | Frame MAE [95% video bootstrap CI] | Within ±2 frames | Speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| box | 141/251 | 4.89 [4.32, 5.51] | 14.9% | 27 | 1.30 [0.99, 1.63] |
| direction_shift | 150/251 | 1.56 [1.29, 1.82] | 70.0% | 32 | 0.78 [0.52, 1.05] |
| line_strip | 114/251 | 2.70 [2.04, 3.52] | 54.4% | 34 | 0.77 [0.59, 0.95] |

### Marks every method predicted

| Method | Predictions | Frame MAE [95% video bootstrap CI] | Within ±2 frames | Speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| box | 69/69 | 5.28 [4.43, 6.24] | 11.6% | 5 | 1.25 [0.64, 3.18] |
| direction_shift | 69/69 | 1.52 [1.13, 1.94] | 69.6% | 5 | 0.74 [0.32, 1.06] |
| line_strip | 69/69 | 1.88 [1.39, 2.43] | 68.1% | 5 | 1.22 [0.36, 2.45] |

### Previously missing box-crop marks

| Method | Predictions | Frame MAE [95% video bootstrap CI] | Within ±2 frames | Speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| line_strip | 12/59 | 3.42 [1.69, 4.83] | 41.7% | 0 | — |

Line-strip seed variability: frame MAE 2.697–2.697 frames (sample SD 0.000), with 114–114 proposals.

[Full seed metrics and counts](strip_results.json) · [Run provenance](runs.jsonl) · [Slurm compute log](compute_log.txt)

Gate B0 stops here for review. These results address selection and recovery. They do not yet establish whether the learning curves are data-limited.

## Gate B0b — detected-box trajectory recovery

**Development, exploratory.** All runs use the frozen video folds and the development allowlist. The holdout remained sealed. Official coverage keeps all 251 eligible marks in the denominator. A mark without a usable original or projected box routes to human review.

### Distance to observed boxes

Boxes were linked to non-coasted detector observations using their saved position and size. The fit excludes manual keyframes, propagated boxes and coasts. Some tracks have no surviving detector observations. Before and after are strictly relative to the saved click frame and used for diagnosis only.

| Site | Original missing-crop reason | Marks | Same-frame detected box | Frames to previous box, median [IQR] | Frames to next box, median [IQR] |
| --- | --- | ---: | ---: | --- | --- |
| Pleasant Hill Path | box unsupported near click | 7 | 0 | 0 available | 30.00 [17.00, 35.00], n=5 |
| Pleasant Hill Path | other duplicate same line | 2 | 0 | 0 available | 27.00 [25.50, 28.50], n=2 |
| Pleasant Hill Path | other no crossing anchor | 2 | 0 | 11.00 [11.00, 11.00], n=1 | 5.00 [5.00, 5.00], n=1 |
| Rinehart Path | box unsupported near click | 28 | 0 | 13.50 [9.75, 17.25], n=2 | 25.00 [15.50, 37.50], n=18 |
| Rinehart Path | other no crossing anchor | 8 | 1 | 5.50 [4.25, 6.75], n=2 | 2.00 [2.00, 5.00], n=5 |
| Rinehart Path | track gap | 3 | 0 | 11.00 [11.00, 11.00], n=1 | 8.00 [5.50, 10.50], n=2 |
| West Orange Path | box unsupported near click | 11 | 0 | 20.50 [16.75, 24.25], n=2 | 27.00 [10.00, 42.00], n=9 |

[Per-mark distances and observed sizes](box_distances_b0b.csv)

### Masked-box backtest

Robust linear and quadratic fits use all remaining detected boxes to estimate bottom center, width and height. The masking experiment hides observations within the stated radius around the click. The one-sided cases also discard all observations on the opposite side. Known clicks and masked boxes provide scoring targets.

The order and horizon for each validation fold were selected on the other video folds using coverage-aware loss (eight-frame penalty for a missing, over-limit or wrong-sided proposal). Interpolation caps measure the full span between supporting boxes. Extrapolation caps measure distance from the last supporting box. A nominal prediction width combines robust line-normal scatter and fit leverage divided by crossing velocity. This width is a diagnostic approximation and has not been calibrated as crossing-time coverage.

| Fold | Interpolation order / cap | Past-only order / cap | Future-only order / cap |
| --- | --- | --- | --- |
| 0 | 2 / 64 frames | 2 / 32 frames | 2 / 32 frames |
| 1 | 2 / 64 frames | 1 / 32 frames | 2 / 32 frames |
| 2 | 2 / 64 frames | 1 / 32 frames | 2 / 32 frames |

The following table uses each held-out development fold’s chosen order. Box projection is scored wherever the fit exists. Crossing error for the fits requires the selected support side and horizon. Smooth9 uses its original bracketing rule. Intervals resample whole videos.

| Mask | Radius | Box center px MAE [95% CI] | Center error / box diagonal [95% CI] | Box size px MAE [95% CI] | Unshifted crossing count / total, MAE [95% CI] | Shifted crossing count / total, MAE [95% CI] | Smooth9 count / total, MAE [95% CI] |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| both | 5 | 19.19 [16.38, 22.35] | 0.13 [0.11, 0.16] | 12.40 [10.21, 14.76] | 83/83, 5.22 [4.41, 6.11] | 83/83, 2.32 [1.93, 2.86] | 66/83, 4.78 [4.07, 5.68] |
| both | 10 | 30.29 [26.50, 34.27] | 0.20 [0.18, 0.22] | 15.82 [13.33, 18.49] | 65/65, 6.74 [5.85, 7.76] | 65/65, 3.56 [2.96, 4.28] | 4/65, 15.17 [11.70, 20.96] |
| both | 20 | 45.10 [34.38, 57.84] | 0.31 [0.24, 0.37] | 26.05 [20.68, 32.64] | 22/23, 10.58 [8.66, 12.42] | 22/23, 5.76 [3.95, 7.52] | 1/23, 23.91 [23.91, 23.91] |
| both | 30 | 51.29 [38.34, 62.56] | 0.40 [0.25, 0.57] | 39.32 [20.72, 57.38] | 4/5, 15.84 [14.43, 16.66] | 4/5, 6.39 [3.76, 9.02] | 0/5, — |
| past | 5 | 28.29 [24.77, 31.91] | 0.20 [0.18, 0.22] | 33.22 [28.91, 37.75] | 76/86, 5.42 [4.38, 6.55] | 75/86, 2.03 [1.77, 2.32] | 0/86, — |
| past | 10 | 44.36 [39.22, 50.44] | 0.31 [0.27, 0.35] | 54.14 [46.78, 62.59] | 65/76, 5.86 [4.51, 7.34] | 68/76, 3.18 [2.81, 3.56] | 0/76, — |
| past | 20 | 93.76 [76.19, 114.53] | 0.62 [0.51, 0.75] | 90.56 [74.26, 109.29] | 36/62, 3.70 [2.79, 4.77] | 52/62, 5.74 [4.97, 6.50] | 0/62, — |
| past | 30 | 187.49 [141.68, 243.62] | 1.21 [0.93, 1.53] | 200.31 [143.74, 265.72] | 20/53, 6.66 [4.51, 8.83] | 22/53, 8.91 [6.90, 11.01] | 0/53, — |
| future | 5 | 49.61 [28.82, 82.73] | 0.34 [0.22, 0.53] | 57.09 [35.55, 88.11] | 56/92, 3.79 [3.38, 4.20] | 78/92, 1.90 [1.58, 2.23] | 18/92, 9.37 [7.51, 11.72] |
| future | 10 | 81.18 [49.52, 127.02] | 0.56 [0.38, 0.83] | 86.75 [59.14, 124.18] | 53/84, 5.21 [4.54, 5.90] | 54/84, 2.90 [2.40, 3.43] | 5/84, 15.43 [12.18, 19.77] |
| future | 20 | 158.62 [99.55, 241.12] | 1.27 [0.81, 1.86] | 163.83 [102.04, 227.94] | 34/52, 7.96 [6.74, 9.25] | 33/52, 5.15 [4.00, 6.43] | 1/52, 23.91 [23.91, 23.91] |
| future | 30 | 190.72 [112.36, 295.95] | 1.45 [0.93, 2.05] | 222.54 [139.30, 320.71] | 26/33, 9.68 [7.60, 11.82] | 24/33, 5.96 [4.07, 7.65] | 0/33, — |

[Backtest CSV for each order and mask](masked_backtest_b0b.csv)

### Previously unsupported marks

Coverage of at least one official proposal rose from **189/251 to 228/251**. Both counts require original or fitted box support. The fixed line strip is therefore evaluated within the same operating policy. Original predictions were retained for originally supported marks.

The before/after models reused their original fold training sets and evaluated new trajectory crops only on the corresponding validation videos. Pose reused the frozen neural checkpoint for each video fold. No neural training was repeated here. Convex variability below uses 12 training-video resamples and fixed held-out development folds. Validation MAE intervals separately resample video groups.

#### All eligible, original support

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 | Rider speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 149/251 | 1.50 [1.26, 1.74] | 70.5% | 31 | 0.66 [0.48, 0.88] |
| classifier_a | 179/251 | 2.27 [1.94, 2.66] | 58.7% | 57 | 0.83 [0.59, 1.10] |
| pose_b | 126/251 | 2.60 [2.04, 3.28] | 60.3% | 32 | 0.84 [0.51, 1.32] |
| line_strip | 102/251 | 2.61 [1.91, 3.48] | 55.9% | 26 | 0.89 [0.70, 1.09] |

#### All eligible, original or fitted support

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 | Rider speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 188/251 | 2.58 [2.09, 3.13] | 59.6% | 65 | 1.73 [0.95, 3.05] |
| classifier_a | 207/251 | 2.79 [2.36, 3.21] | 54.1% | 83 | 1.13 [0.88, 1.40] |
| pose_b | 140/251 | 2.85 [2.28, 3.51] | 58.6% | 42 | 0.98 [0.68, 1.37] |
| line_strip | 119/251 | 2.80 [2.14, 3.61] | 54.6% | 34 | 0.82 [0.63, 1.01] |

#### Previously missing 59 eligible marks

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 | Rider speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 39/59 | 6.71 [5.07, 8.85] | 17.9% | 2 | 1.96 [1.56, 2.35] |
| classifier_a | 28/59 | 6.13 [4.04, 8.32] | 25.0% | 1 | 0.60 [0.60, 0.60] |
| pose_b | 14/59 | 5.11 [2.81, 7.90] | 42.9% | 0 | — |
| line_strip | 17/59 | 3.94 [2.27, 6.25] | 47.1% | 1 | 2.42 [2.42, 2.42] |

#### Common proposals after fitting

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 | Rider speed pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 55/55 | 2.05 [1.45, 2.64] | 60.0% | 7 | 0.53 [0.18, 0.80] |
| classifier_a | 55/55 | 2.51 [1.82, 3.41] | 60.0% | 7 | 0.85 [0.46, 1.37] |
| pose_b | 55/55 | 3.05 [2.14, 4.23] | 54.5% | 7 | 0.78 [0.47, 1.23] |
| line_strip | 55/55 | 2.71 [1.55, 4.30] | 63.6% | 7 | 0.77 [0.15, 1.52] |

- classifier_a training-video resample range: 2.65–3.18 frames MAE, SD 0.17, 199–207 proposals.
- line_strip training-video resample range: 2.54–3.30 frames MAE, SD 0.22, 102–127 proposals.

| Recovered support | Fitted cases | Gap, median [IQR] | Fit residual px, median [IQR] | Crossing interval width frames, median [IQR] | Frame MAE [95% CI] |
| --- | ---: | --- | --- | --- | --- |
| both | 1 | 24.00 [24.00, 24.00], n=1 | 13.75 [13.75, 13.75], n=1 | 7.84 [7.84, 7.84], n=1 | 5.95 [5.95, 5.95] |
| past | 5 | 8.30 [7.46, 22.67], n=5 | 2.18 [1.49, 2.67], n=5 | 2.89 [1.85, 3.39], n=5 | 1.54 [0.40, 3.52] |
| future | 33 | 13.44 [8.19, 18.78], n=33 | 3.64 [2.19, 11.27], n=33 | 4.03 [2.27, 5.06], n=33 | 7.51 [5.65, 9.78] |

[Fitted cases, support and intervals](trajectory_scored_cases.csv) · [Error by gap](trajectory_gap_error.png)

#### Missing anchors and long gaps

- other no crossing anchor: 7/10 fitted proposals. #22 (0.4-frame support, -4.41-frame error), #87 (5.0-frame support, -0.04-frame error), #147 (6.4-frame support, -6.42-frame error), #156 (7.5-frame support, -0.54-frame error), #222 (4.2-frame support, -2.20-frame error), #231 (16.6-frame support, +26.36-frame error), #302 (8.6-frame support, -3.57-frame error).
- track gap: 2/3 fitted proposals. #119 (24.0-frame support, -5.95-frame error), #153 (11.7-frame support, -8.75-frame error).

For missing anchors, the trajectory provided seven geometry-derived windows. Two remaining tracks have only manually propagated boxes and one has detected boxes but no supported root. Of the three long-gap cases, one proposal actually used the longer interpolation limit. The other localized by one-sided extrapolation. Neither long-gap proposal was within two frames.

### Why the base detector found no box near the click

All 51 misses decoded at the saved frame. Site counts were Pleasant Hill Path 8, Rinehart Path 34, West Orange Path 9. Directions were image left 6, image right 45. 26 clicks were within 24 pixels of the image edge. Detected track heights where available were 79.60 [71.75, 89.75], n=41 pixels. Whole-frame intensity was 112.94 [108.65, 119.12], n=51 on a 0–255 scale. Click-neighborhood intensity was 98.32 [84.19, 110.64], n=51.

| Diagnostic detector | Nearby candidate / misses |
| --- | ---: |
| RT-DETR v3, 0.05 full-frame | 22/51 |
| RT-DETR v3, 0.05 overlapping tiles | 21/51 |
| RT-DETR v2, 0.05 full-frame | 37/51 |
| RT-DETR v4 night, 0.05 full-frame | 28/51 |

The sweep found a nearby candidate for 41/51 misses across the variants. These are click-conditioned candidate counts. Low confidence and nearby competing riders can yield incorrect boxes. The image sample shows several border-clipped cyclists in daylight as well as nighttime examples with shadow or glare. Small or distant riders and occlusion cannot be isolated from these observations. Adjacent-frame tracks support some cases, but the saved frame detector can fail before the tracker has a viable box.

[Diagnostic image sample](detector_failure_sample.jpg) · [Full detector arrays](diag_0.json), [shard 2](diag_1.json), [shard 3](diag_2.json)

### Gate B0b decision

The recovered estimates justify a separate low-confidence review queue. The availability gain comes with higher timing error. The current evidence does not justify automatic acceptance or resolve the training-data question.

Gate B0b stops here. Task 2 remains pending.

## Gate B1 — hybrid residual and review triage

**Development, exploratory.** All estimates use the existing video-grouped development folds. The holdout stayed sealed.

The hybrid proposed 220/251 crossings. The 95% ±2-frame policy accepted 0/251 using calibrated signals, and perfect ranking by true error could accept 125/251 at that precision. 119/251 proposed crossings were actually within two frames.

### Hybrid residual model

The prior is the fitted or observed direction-shifted crossing. Ridge regression estimates the signed timing residual using appearance and edges from five crops near the prior, box position and size, travel direction, model-estimated gate speed, line and camera, and track support. The input windows and speed estimates are based on geometry and model predictions. The saved crossing frame is used for the training residual and for scoring. The fitted correction is capped at ±12 frames. The ridge penalty was selected inside the other video folds.

The fallback uses the pixel classifier if it has a supported crop and the shift cannot propose a crossing. If the shift exists without a usable crop, it passes through as the prior. An absent usable observed or projected box still routes to review. The hybrid abstained on 31 eligible marks.

Video bootstrap intervals resample whole videos. All scores below are from development validation folds.

#### All eligible marks

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 frames | Rider pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 188/251 | 2.58 [2.09, 3.13] | 59.6% | 65 | 1.73 [0.95, 3.05] |
| classifier_a | 207/251 | 2.79 [2.36, 3.21] | 54.1% | 83 | 1.13 [0.88, 1.40] |
| pose_b | 140/251 | 2.85 [2.28, 3.51] | 58.6% | 42 | 0.98 [0.68, 1.37] |
| line_strip | 119/251 | 2.80 [2.14, 3.61] | 54.6% | 34 | 0.82 [0.63, 1.01] |
| hybrid | 220/251 | 2.57 [2.27, 2.84] | 54.1% | 95 | 1.08 [0.84, 1.40] |

#### Marks predicted by every method

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 frames | Rider pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 55/55 | 2.05 [1.45, 2.64] | 60.0% | 7 | 0.53 [0.18, 0.80] |
| classifier_a | 55/55 | 2.51 [1.82, 3.41] | 60.0% | 7 | 0.85 [0.46, 1.37] |
| pose_b | 55/55 | 3.05 [2.14, 4.23] | 54.5% | 7 | 0.78 [0.47, 1.23] |
| line_strip | 55/55 | 2.71 [1.55, 4.30] | 63.6% | 7 | 0.77 [0.15, 1.52] |
| hybrid | 55/55 | 2.49 [1.78, 3.26] | 61.8% | 7 | 0.46 [0.13, 0.82] |

#### Residual and fallback subsets

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 frames | Rider pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| direction_shift | 188/188 | 2.58 [2.07, 3.11] | 59.6% | 65 | 1.73 [0.94, 3.02] |
| hybrid | 188/188 | 2.48 [2.12, 2.82] | 56.9% | 65 | 1.12 [0.81, 1.50] |

Branch counts and errors below retain the full eligible denominator. The branch speed counts require both crossings in that branch.

| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 frames | Rider pairs | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: |
| residual | 188/251 | 2.48 [2.14, 2.82] | 56.9% | 65 | 1.12 [0.81, 1.52] |
| prior_only | 0/251 | — | — | 0 | — |
| pixel_fallback | 32/251 | 3.07 [2.21, 3.96] | 37.5% | 0 | — |

On the same residual cases, applying the correction changed timing MAE by -0.09 [-0.51, 0.29] frames and paired speed MAE by -0.60 [-1.52, -0.05] mph. Negative values favor the hybrid.

Across 12 training-video resamples, residual-subset MAE ranged from 2.45 to 2.83 frames (SD 0.12). This measures variation from the training videos, with the validation videos fixed.

### Uncertainty signal ranking

Each signal ranks absolute hybrid error. Error-positive means outside ±2 frames. The agreement measures compare available direction shift, classifier, pose, strip and hybrid proposals. The hybrid shares a prior with direction shift, so two agreeing estimates can share the same error. The per-mark diagnostics retain both the number of methods and the number within two frames of the median.

The augmentation signal compares the classifier’s original and horizontally reflected crop, reflecting its geometry mask as well. The probability margin is measured in a ±12-frame neighborhood of the predicted transition. A transition width requires both the 0.1 and 0.9 levels in that neighborhood. Missing uncertainty scores abstain from that signal’s ranking.

AUROC, Spearman correlation and normalized area under the risk–coverage curve (AURC) use the marks where each signal exists. Lower AURC is better. Signal availability differs, so the plot shows coverage against all 251 marks. Intervals resample whole development videos. Plot points are attainable cutoffs, with connecting lines for readability.

| Signal | Scored marks | Error AUROC [95% CI] | Spearman ρ [95% CI] | AURC [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| bracket_width | 214 | 0.51 [0.48, 0.54] | 0.05 [-0.09, 0.19] | 0.45 [0.37, 0.52] |
| classifier_margin | 207 | 0.66 [0.60, 0.73] | 0.30 [0.19, 0.41] | 0.35 [0.27, 0.45] |
| max_gap | 220 | 0.63 [0.56, 0.71] | 0.31 [0.17, 0.43] | 0.39 [0.28, 0.48] |
| median_outside_fraction | 220 | 0.65 [0.59, 0.72] | 0.35 [0.24, 0.45] | 0.37 [0.29, 0.45] |
| std | 220 | 0.65 [0.58, 0.72] | 0.33 [0.20, 0.45] | 0.38 [0.27, 0.46] |
| track_gap | 188 | 0.66 [0.60, 0.72] | 0.32 [0.20, 0.43] | 0.36 [0.28, 0.44] |
| trajectory_interval | 39 | 0.55 [0.32, 0.80] | 0.17 [-0.28, 0.54] | 0.68 [0.46, 0.87] |
| trajectory_residual | 39 | 0.50 [0.31, 0.68] | -0.12 [-0.37, 0.17] | 0.75 [0.60, 0.89] |
| transition_width | 187 | 0.62 [0.55, 0.70] | 0.18 [0.04, 0.32] | 0.35 [0.25, 0.45] |
| tta_spread | 202 | 0.58 [0.50, 0.65] | 0.06 [-0.07, 0.20] | 0.38 [0.29, 0.48] |

[Risk–coverage and oracle curves](b1_oracle_risk.png) · [Per-mark signals](b1_signals_per_mark.json)

### Oracle and acceptance policies

The oracle accepts correct proposals first, then can add errors up to the stated risk. It cannot accept missing predictions.

| Target precision | Oracle accepts | Coverage [95% video bootstrap CI] |
| ---: | ---: | ---: |
| 70% | 170/251 | 67.7% [59.1%, 75.8%] |
| 80% | 148/251 | 59.0% [51.7%, 66.4%] |
| 90% | 132/251 | 52.6% [45.9%, 59.0%] |
| 95% | 125/251 | 49.8% [43.5%, 55.9%] |
| 99% | 120/251 | 47.8% [41.8%, 53.7%] |

The 95% oracle estimates an upper bound on the value of better ranking on these proposals. The gap to actual acceptance indicates uncertainty scores lack separation. The oracle’s remaining rejection also shows that proposal accuracy and availability limit automatic acceptance.

For each target, the rule selects the highest-coverage signal and cutoff on the other validation folds, requiring at least ten accepted calibration cases. The accept/reject columns pool the evaluated fold decisions. The pooled best is the maximum calibration coverage fitted on all development predictions and is optimistic. Upstream proposals were already grouped out of fold, but their training sets overlap the threshold calibration folds. These are exploratory policy estimates.

A rider qualifies for the speed criterion only with two automatic crossings and a shared signal. The less confident of its two scores determines acceptance.

| Criterion | Target | Accepted correct | Accepted wrong | Rejected correct | Rejected wrong | No proposal | Coverage [95% CI] | Precision [95% CI] | Pooled best accepted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| within_2_frames | 70% | 80 | 40 | 39 | 61 | 31 | 47.8% [42.0%, 53.4%] | 66.7% [57.4%, 75.9%] | 120/251 |
| within_2_frames | 80% | 0 | 0 | 119 | 101 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_2_frames | 90% | 0 | 0 | 119 | 101 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_2_frames | 95% | 0 | 0 | 119 | 101 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_2_frames | 99% | 0 | 0 | 119 | 101 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_3_frames | 70% | 149 | 64 | 1 | 6 | 31 | 84.9% [81.4%, 88.7%] | 70.0% [62.1%, 76.5%] | 211/251 |
| within_3_frames | 80% | 125 | 39 | 25 | 31 | 31 | 65.3% [60.9%, 70.4%] | 76.2% [69.7%, 82.4%] | 153/251 |
| within_3_frames | 90% | 0 | 0 | 150 | 70 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_3_frames | 95% | 0 | 0 | 150 | 70 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_3_frames | 99% | 0 | 0 | 150 | 70 | 31 | 0.0% [0.0%, 0.0%] | — | — |
| within_1_mph | 70% | 52 | 27 | 12 | 4 | 29 | 63.7% [55.3%, 71.7%] | 65.8% [57.6%, 76.7%] | 83/124 |
| within_1_mph | 80% | 41 | 13 | 23 | 18 | 29 | 43.5% [35.3%, 52.1%] | 75.9% [66.1%, 87.0%] | 57/124 |
| within_1_mph | 90% | 29 | 4 | 35 | 27 | 29 | 26.6% [18.5%, 35.7%] | 87.9% [75.0%, 100.0%] | 33/124 |
| within_1_mph | 95% | 12 | 3 | 52 | 28 | 29 | 12.1% [5.9%, 19.2%] | 80.0% [62.5%, 100.0%] | 23/124 |
| within_1_mph | 99% | 7 | 2 | 57 | 29 | 29 | 7.3% [2.5%, 13.1%] | 77.8% [60.0%, 100.0%] | — |

### Classifier probability calibration

The reliability diagram uses 8,169 validation crops outside the ±2-frame training exclusion band. Each temperature was fitted on the other development folds. This calibrates frame-level before/after probabilities. Crossing acceptance is evaluated separately.

Ten-bin expected calibration error was **0.021 [0.011, 0.035]** before scaling and **0.020 [0.011, 0.034]** after scaling.

[Reliability diagram](b1_probability_calibration.png) · [Full Triage and calibration results](b1_triage.json) · [Model and resampling results](b1_models.json)

Gate B1 stops here. The learning curves are pending.

## Gate B2 — learning curves and speed-first analyses

**Development, exploratory.** All fitting and evaluation use the guarded development folds. The holdout stayed sealed.

### Reading rules fixed before fitting

- **Data-limited** requires more than 15% validation MAE improvement from 50% to full training, an interval excluding zero, and at least 10% predicted improvement from doubling the full training set.
- **Plateau** requires under 5% improvement from 50% to full training and an interval that includes zero. All other results are inconclusive.
- A large train–validation gap can indicate overfitting or high variance. A plateau can also arise from replay-click uncertainty. Repeat clicks were not experimentally collected.

### Learning curves

The five sizes sample videos at 10%, 25%, 50%, 75%, and 100% of each outer training fold. The five subsets at each smaller size are nested within replicate. Pose uses three seeds across subsets and repeats all three at full size. The pose schedule uses exactly 400 training mini-batches per fit with identical gradient accumulation (160 label slots per epoch, batch 16, 40 epochs) with repeated small-set labels. Its checkpoint is pretrained. The convex frame classifiers use 150 deterministic full-batch updates for each fit. The hybrid ridge fits in closed form. Task 4 uses the Gate B1 feature sets and frozen priors. The logistic solver and pose budget are standardized across sizes in this sweep, so the full-size points need not reproduce Gate B1. All intervals resample validation videos and mix the pre-specified subsets or neural seeds.

The all-eligible population contains 251 marks. The detected-box population contains 130 marks with a matched detector box within two frames of the click. That restriction is used only in scoring. Missing proposals remain in coverage denominators. Timing MAE is conditional on proposal availability. Speed MAE uses rider pairs where both crossings produce a speed.

The speed-acceptance rows apply a fixed score threshold calibrated at 90% precision within ±1 mph on the other development folds using the previously fitted full-data proposals. They report the share of reference riders accepted at each size. Thresholds are not refitted at each training size.

#### All Eligible

| Method | Training fraction | Training videos / marks / crops | Train frame MAE | Validation frame MAE [95% CI] | Within ±2 frames | Predicted / eligible | Speed MAE, mph | Speed-policy coverage / precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 10.0% | 9 / 12 / 463 | 1.50 | 3.42 [2.62, 4.34] | 42.0% [28.8%, 52.2%] | 190.0/251 | 1.13 [0.81, 1.44] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 25.0% | 21 / 33 / 1241 | 2.09 | 3.30 [2.53, 4.14] | 44.3% [33.0%, 55.1%] | 196.6/251 | 1.25 [0.90, 1.62] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 50.0% | 41 / 64 / 2429 | 2.36 | 3.02 [2.46, 3.75] | 47.6% [39.3%, 55.5%] | 195.6/251 | 1.15 [0.85, 1.45] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 75.0% | 61 / 96 / 3633 | 2.50 | 2.96 [2.49, 3.55] | 48.1% [38.9%, 55.9%] | 195.4/251 | 1.14 [0.87, 1.43] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 100.0% | 81 / 128 / 4809 | 2.57 | 2.94 [2.48, 3.40] | 48.7% [41.2%, 54.4%] | 199.0/251 | 1.19 [0.92, 1.47] | 0.0% [0.0%, 0.0%] / — |
| pose_b | 10.0% | 9 / 12 / 523 | 0.96 | 3.58 [2.72, 4.50] | 41.4% [27.6%, 58.5%] | 119.2/251 | 0.80 [0.47, 1.20] | 1.9% [0.0%, 7.2%] / 91.7% [66.7%, 100.0%] |
| pose_b | 25.0% | 21 / 32 / 1400 | 1.25 | 3.01 [2.44, 3.75] | 46.7% [35.1%, 56.7%] | 132.8/251 | 0.75 [0.43, 1.18] | 3.5% [0.0%, 11.7%] / 81.8% [50.0%, 100.0%] |
| pose_b | 50.0% | 41 / 61 / 2736 | 1.58 | 2.80 [2.14, 3.56] | 54.8% [44.4%, 65.4%] | 124.4/251 | 0.70 [0.44, 1.10] | 2.9% [0.0%, 9.0%] / 72.2% [0.0%, 100.0%] |
| pose_b | 75.0% | 61 / 91 / 4092 | 1.80 | 2.89 [2.07, 3.73] | 51.7% [38.8%, 65.6%] | 128.0/251 | 0.71 [0.40, 1.13] | 4.4% [0.0%, 13.7%] / 74.1% [0.0%, 100.0%] |
| pose_b | 100.0% | 81 / 122 / 5421 | 2.02 | 2.68 [2.06, 3.42] | 52.6% [43.7%, 61.5%] | 130.0/251 | 0.60 [0.43, 0.85] | 2.2% [0.0%, 5.5%] / 62.5% [0.0%, 100.0%] |
| hybrid | 10.0% | 9 / 12 / 58 | 0.69 | 2.93 [2.44, 3.65] | 53.2% [42.4%, 62.1%] | 212.0/251 | 1.97 [1.03, 4.85] | 18.4% [11.8%, 26.4%] / 76.3% [51.7%, 100.0%] |
| hybrid | 25.0% | 21 / 33 / 163 | 1.25 | 2.78 [2.36, 3.35] | 51.9% [40.8%, 62.2%] | 213.8/251 | 1.31 [0.88, 1.91] | 18.5% [11.3%, 27.2%] / 72.2% [46.0%, 95.1%] |
| hybrid | 50.0% | 41 / 64 / 318 | 1.55 | 2.60 [2.22, 2.99] | 56.0% [47.5%, 64.7%] | 214.0/251 | 1.11 [0.83, 1.51] | 18.4% [11.8%, 26.9%] / 79.8% [57.1%, 100.0%] |
| hybrid | 75.0% | 61 / 95 / 477 | 1.71 | 2.56 [2.24, 2.90] | 55.4% [47.7%, 62.5%] | 214.2/251 | 1.07 [0.82, 1.35] | 18.2% [11.9%, 27.1%] / 80.5% [60.0%, 100.0%] |
| hybrid | 100.0% | 81 / 125 / 627 | 1.81 | 2.59 [2.29, 2.86] | 54.6% [48.0%, 61.2%] | 216.0/251 | 1.13 [0.88, 1.46] | 18.5% [12.0%, 27.2%] / 78.3% [56.4%, 100.0%] |
| line_strip | 10.0% | 9 / 14 / 623 | 1.70 | 3.00 [2.08, 4.61] | 53.8% [40.8%, 66.3%] | 97.8/251 | 0.87 [0.44, 1.36] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 25.0% | 21 / 38 / 1666 | 2.09 | 3.03 [2.30, 3.91] | 52.6% [42.2%, 63.9%] | 106.0/251 | 0.91 [0.52, 1.42] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 50.0% | 41 / 73 / 3214 | 2.31 | 2.86 [2.22, 3.73] | 51.1% [40.5%, 62.6%] | 113.2/251 | 0.84 [0.59, 1.13] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 75.0% | 61 / 109 / 4797 | 2.43 | 2.86 [2.21, 3.62] | 54.1% [44.7%, 64.0%] | 116.8/251 | 0.83 [0.58, 1.06] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 100.0% | 81 / 145 / 6375 | 2.62 | 2.90 [2.21, 3.85] | 53.8% [45.8%, 62.5%] | 119.0/251 | 0.81 [0.63, 0.99] | 0.0% [0.0%, 0.0%] / — |

[Overall curves](b2/curves_all_eligible_Overall.png) · [Pleasant Hill Path curves](b2/curves_all_eligible_Pleasant_Hill_Path.png) · [Rinehart Path curves](b2/curves_all_eligible_Rinehart_Path.png) · [West Orange Path curves](b2/curves_all_eligible_West_Orange_Path.png)

#### Detected Box

| Method | Training fraction | Training videos / marks / crops | Train frame MAE | Validation frame MAE [95% CI] | Within ±2 frames | Predicted / eligible | Speed MAE, mph | Speed-policy coverage / precision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 10.0% | 9 / 12 / 463 | 1.30 | 3.22 [2.41, 4.34] | 43.5% [29.1%, 56.8%] | 117.8/130 | 1.01 [0.66, 1.39] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 25.0% | 21 / 33 / 1241 | 1.67 | 2.95 [2.22, 3.71] | 45.6% [32.6%, 60.3%] | 118.8/130 | 1.01 [0.65, 1.35] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 50.0% | 41 / 64 / 2429 | 2.03 | 2.76 [2.24, 3.29] | 47.8% [36.3%, 58.0%] | 118.8/130 | 0.89 [0.58, 1.19] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 75.0% | 61 / 96 / 3633 | 2.14 | 2.65 [2.18, 3.14] | 49.6% [38.2%, 59.8%] | 118.2/130 | 0.88 [0.58, 1.16] | 0.0% [0.0%, 0.0%] / — |
| classifier_a | 100.0% | 81 / 128 / 4809 | 2.22 | 2.59 [2.16, 3.07] | 51.7% [42.7%, 59.8%] | 120.0/130 | 0.93 [0.64, 1.19] | 0.0% [0.0%, 0.0%] / — |
| pose_b | 10.0% | 9 / 12 / 523 | 0.84 | 3.36 [2.52, 4.52] | 44.5% [25.1%, 62.0%] | 76.8/130 | 0.69 [0.30, 1.15] | 3.4% [0.0%, 16.0%] / 100.0% [100.0%, 100.0%] |
| pose_b | 25.0% | 21 / 32 / 1400 | 1.18 | 2.70 [2.02, 3.66] | 51.1% [39.2%, 65.3%] | 81.0/130 | 0.57 [0.18, 0.89] | 6.3% [0.0%, 22.5%] / 72.7% [25.6%, 100.0%] |
| pose_b | 50.0% | 41 / 61 / 2736 | 1.37 | 2.43 [1.77, 3.32] | 62.3% [48.6%, 74.8%] | 75.4/130 | 0.58 [0.33, 0.89] | 4.6% [0.0%, 15.3%] / 75.0% [0.0%, 100.0%] |
| pose_b | 75.0% | 61 / 91 / 4092 | 1.68 | 2.54 [1.70, 3.58] | 55.8% [39.6%, 71.2%] | 78.2/130 | 0.61 [0.26, 1.07] | 4.0% [0.0%, 21.4%] / 71.4% [0.0%, 100.0%] |
| pose_b | 100.0% | 81 / 122 / 5421 | 1.89 | 2.57 [1.84, 3.44] | 53.1% [40.4%, 66.5%] | 80.3/130 | 0.50 [0.30, 0.74] | 1.9% [0.0%, 8.0%] / 0.0% [0.0%, 0.0%] |
| hybrid | 10.0% | 9 / 12 / 58 | 0.61 | 2.19 [1.65, 3.10] | 62.5% [46.0%, 75.7%] | 121.6/130 | 0.88 [0.55, 1.38] | 38.9% [21.5%, 57.1%] / 80.9% [53.5%, 100.0%] |
| hybrid | 25.0% | 21 / 33 / 163 | 1.06 | 2.25 [1.78, 2.84] | 59.7% [43.3%, 72.4%] | 121.2/130 | 0.87 [0.52, 1.25] | 38.9% [22.5%, 56.1%] / 75.0% [44.7%, 100.0%] |
| hybrid | 50.0% | 41 / 64 / 318 | 1.36 | 2.21 [1.72, 2.72] | 63.0% [51.4%, 74.5%] | 121.6/130 | 0.84 [0.51, 1.19] | 39.4% [23.4%, 58.1%] / 84.1% [62.0%, 100.0%] |
| hybrid | 75.0% | 61 / 95 / 477 | 1.49 | 2.17 [1.73, 2.70] | 63.1% [51.4%, 73.1%] | 121.4/130 | 0.75 [0.46, 1.07] | 38.9% [21.6%, 56.6%] / 85.3% [62.0%, 100.0%] |
| hybrid | 100.0% | 81 / 125 / 627 | 1.58 | 2.20 [1.77, 2.64] | 61.8% [51.3%, 71.4%] | 123.0/130 | 0.77 [0.53, 1.07] | 40.0% [24.2%, 58.5%] / 78.6% [56.7%, 100.0%] |
| line_strip | 10.0% | 9 / 14 / 623 | 1.63 | 2.90 [1.88, 4.53] | 53.9% [38.3%, 67.8%] | 61.2/130 | 0.81 [0.30, 1.36] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 25.0% | 21 / 38 / 1666 | 1.96 | 2.90 [1.94, 4.02] | 56.3% [42.5%, 70.2%] | 61.8/130 | 0.83 [0.40, 1.39] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 50.0% | 41 / 73 / 3214 | 2.12 | 2.64 [1.84, 3.72] | 55.3% [44.0%, 68.3%] | 66.2/130 | 0.78 [0.41, 1.11] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 75.0% | 61 / 109 / 4797 | 2.24 | 2.73 [1.85, 3.96] | 56.2% [43.1%, 68.4%] | 69.8/130 | 0.80 [0.50, 1.14] | 0.0% [0.0%, 0.0%] / — |
| line_strip | 100.0% | 81 / 145 / 6375 | 2.38 | 2.76 [1.89, 3.81] | 53.5% [43.5%, 64.4%] | 71.0/130 | 0.88 [0.60, 1.15] | 0.0% [0.0%, 0.0%] / — |

[Overall curves](b2/curves_detected_box_Overall.png) · [Pleasant Hill Path curves](b2/curves_detected_box_Pleasant_Hill_Path.png) · [Rinehart Path curves](b2/curves_detected_box_Rinehart_Path.png) · [West Orange Path curves](b2/curves_detected_box_West_Orange_Path.png)

[Full metrics, intervals and sample sizes](b2/learning_curves.csv) · [Frozen subset plan](b2/plan.json) · [Pose Slurm compute log](b2/pose_compute_log.txt) · [Verified pose run records](b2/verified_pose_runs.jsonl)

#### Is performance data-limited?

The extrapolation fits a non-increasing power curve to validation MAE versus training video count. Doubling beyond the observed data is extrapolation. The intervals repeat the fit on the video-bootstrap curves.

| Population | Method | 50% → 100% improvement [95% CI] | Predicted improvement from doubling [95% CI] | Decision |
| --- | --- | ---: | ---: | --- |
| all_eligible | classifier_a | 2.7% [-11.8%, 19.8%] | 4.7% [0.0%, 9.5%] | plateau |
| all_eligible | pose_b | 4.2% [-28.9%, 30.4%] | 1.4% [0.0%, 13.2%] | plateau |
| all_eligible | hybrid | 0.5% [-11.4%, 10.2%] | 2.3% [0.0%, 6.2%] | plateau |
| all_eligible | line_strip | -1.4% [-26.7%, 16.9%] | 1.3% [0.0%, 8.9%] | plateau |
| detected_box | classifier_a | 6.2% [-8.3%, 19.4%] | 6.2% [0.0%, 11.7%] | inconclusive |
| detected_box | pose_b | -5.6% [-59.3%, 25.5%] | 0.3% [0.0%, 14.1%] | plateau |
| detected_box | hybrid | 0.4% [-22.4%, 13.6%] | 0.2% [0.0%, 5.6%] | plateau |
| detected_box | line_strip | -4.5% [-53.7%, 16.9%] | 1.2% [0.0%, 11.6%] | plateau |

At full size, pooled validation pose MAE by seed was 20261204: 2.92 frames, 20261205: 2.37 frames, 20261206: 2.75 frames. The smaller-size uncertainty bands mix training-subset and seed variation.

These results separate the sampled learning trend from visibility and confidence. Conditional timing MAE can move when a larger training set produces proposals for harder marks. Same-population coverage and speed precision should be read alongside it. For inconclusive curves, repeat the size comparisons with additional independent video groups, or first stabilize the proposal population.

### Combined uncertainty versus single signals

A logistic model combines existing signals, track support and geometry-derived distance to the image edge. Regularization and normalization are fitted inside nested video folds. The fixed base proposals come from the earlier out-of-fold run, whose training sets overlap the uncertainty calibration folds. Classification discrimination and selective coverage are development diagnostics.

| Criterion | Signal | Failure AUROC [95% CI] | AURC [95% CI] | Coverage at 90% target | Coverage at 95% target |
| --- | --- | ---: | ---: | ---: | ---: |
| frame | track_gap | 0.66 [0.60, 0.72] | 0.36 [0.28, 0.44] | 0.0% | 0.0% |
| frame | combined | 0.70 [0.63, 0.78] | 0.33 [0.23, 0.43] | 0.0% | 0.0% |
| frame | Oracle | — | — | 52.6% | 49.8% |
| speed | track_gap | 0.77 [0.67, 0.87] | 0.16 [0.08, 0.25] | 34.7% | 15.8% |
| speed | combined | 0.72 [0.59, 0.84] | 0.20 [0.11, 0.32] | 0.0% | 0.0% |
| speed | Oracle | — | — | 74.7% | 70.5% |

[Combined score and oracle risk–coverage curves](b2/combined_risk.png)

### Speed-first policies

The tables use only rider pairs with two automatic crossings. To see operational coverage among all reference riders, divide accepted counts by 124. The acceptance signal is the same nested combined score trained on errors above 1 mph. At each tolerance, a threshold is calibrated on the other development folds with at least ten accepted calibration pairs. Targets are calibration targets. Precision below is observed on the evaluation folds.

| Speed tolerance | Target | Accept correct | Accept wrong | Reject correct | Reject wrong | Coverage [95% CI] | Observed precision [95% CI] |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ±1 mph | 70.0% | 63 | 23 | 1 | 8 | 90.5% [84.4%, 96.0%] | 73.3% [64.8%, 81.9%] |
| ±1 mph | 80.0% | 49 | 14 | 15 | 17 | 66.3% [56.0%, 77.0%] | 77.8% [66.9%, 87.8%] |
| ±1 mph | 90.0% | 0 | 0 | 64 | 31 | 0.0% [0.0%, 0.0%] | — |
| ±1 mph | 95.0% | 0 | 0 | 64 | 31 | 0.0% [0.0%, 0.0%] | — |
| ±1.5 mph | 70.0% | 72 | 22 | 0 | 1 | 98.9% [96.6%, 100.0%] | 76.6% [67.8%, 84.7%] |
| ±1.5 mph | 80.0% | 57 | 14 | 15 | 9 | 74.7% [65.6%, 84.3%] | 80.3% [70.3%, 88.4%] |
| ±1.5 mph | 90.0% | 10 | 3 | 62 | 20 | 13.7% [6.8%, 22.3%] | 76.9% [54.5%, 100.0%] |
| ±1.5 mph | 95.0% | 0 | 0 | 72 | 23 | 0.0% [0.0%, 0.0%] | — |
| ±2 mph | 70.0% | 80 | 14 | 0 | 1 | 98.9% [96.6%, 100.0%] | 85.1% [79.3%, 92.0%] |
| ±2 mph | 80.0% | 80 | 14 | 0 | 1 | 98.9% [96.6%, 100.0%] | 85.1% [79.3%, 92.0%] |
| ±2 mph | 90.0% | 58 | 6 | 22 | 9 | 67.4% [58.1%, 77.7%] | 90.6% [83.6%, 96.8%] |
| ±2 mph | 95.0% | 11 | 2 | 69 | 13 | 13.7% [6.8%, 22.3%] | 84.6% [60.0%, 100.0%] |

#### Development group speeds

| Population | N | Mean mph [95% CI] | Median mph [95% CI] |
| --- | ---: | ---: | ---: |
| human all | 124 | 12.08 [11.35, 12.77] | 12.02 [10.77, 12.77] |
| human paired | 95 | 12.35 [11.52, 13.21] | 12.02 [10.76, 13.47] |
| automatic | 95 | 12.54 [11.62, 13.46] | 11.68 [10.34, 13.47] |
| bias | 95 | 0.19 [-0.13, 0.59] | -0.02 [-0.21, 0.30] |

The paired bias slope is 0.03 [-0.05, 0.13] mph of bias per mph of human reference speed. A slope against the reference can partly reflect reference error.

[Speed bias by rider speed](b2/speed_bias.png)

### Mean-speed correction from a reviewer sample

For 95 paired automatic riders, the corrected mean subtracts the sampled automatic-minus-human mean error from the automatic mean. Equivalently, it uses manual values for the reviewed riders and debiases the remaining automatic values. The error below compares against the fully human mean of those same riders. The 29 unpaired riders are outside this correction.

Random review uses 1,200 samples without replacement per size. Nominal intervals bootstrap reviewed videos with a finite-population adjustment. The uncertainty-ranked sample is deterministic and can overrepresent difficult cases. Its interval is descriptive and does not provide probability-sampling coverage.

| Riders reviewed | Random mean absolute estimate error, mph | Random mean interval width | Ranked absolute estimate error, mph | Ranked nominal width |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 0.41 | 1.73 | 1.08 | 4.69 |
| 20 | 0.27 | 1.24 | 0.98 | 2.27 |
| 30 | 0.22 | 0.97 | 0.59 | 1.49 |
| 40 | 0.17 | 0.80 | 0.30 | 1.10 |
| 50 | 0.14 | 0.66 | 0.19 | 0.88 |
| 60 | 0.11 | 0.55 | 0.09 | 0.62 |
| 70 | 0.08 | 0.43 | 0.02 | 0.47 |
| 80 | 0.06 | 0.32 | 0.08 | 0.35 |
| 90 | 0.03 | 0.17 | 0.01 | 0.18 |
| 100 | Unavailable with 95 paired riders | — | — | — |

The uncorrected paired mean absolute error is 0.19 mph. At k=10, random review averaged 0.41 mph corrected error, versus 1.08 mph from ranking. Random review first improved on the uncorrected mean at k=40 in this grid.

[Review correction plot](b2/review_correction.png)

### Image-edge geometry and fitted-support review queue

The line-to-edge distance is the minimum clearance of the physical segment endpoints. Clip evidence requires a matched detected box within two frames. Outside that support, clipping remains unknown. Click-edge distance is used for retrospective diagnosis only. The combined confidence model uses geometric projection and detected boxes instead.

| Site | Physical line | Direction | Marks | Line-to-edge px | Detected clip / assessable | Original missing box crop |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Pleasant Hill Path | 1 | image left | 4 | 107.27 | 0/3 | 0/4 |
| Pleasant Hill Path | 1 | image right | 7 | 107.27 | 0/1 | 5/7 |
| Pleasant Hill Path | 1 | unknown | 1 | 107.27 | 0/0 | 1/1 |
| Pleasant Hill Path | 2 | image left | 4 | 129.68 | 0/3 | 1/4 |
| Pleasant Hill Path | 2 | image right | 6 | 129.68 | 0/5 | 1/6 |
| Pleasant Hill Path | 2 | unknown | 1 | 129.68 | 0/0 | 1/1 |
| Rinehart Path | 1 | image left | 17 | 8.32 | 0/14 | 1/17 |
| Rinehart Path | 1 | image right | 51 | 8.32 | 0/15 | 22/51 |
| Rinehart Path | 1 | unknown | 18 | 8.32 | 0/0 | 11/18 |
| Rinehart Path | 2 | image left | 17 | 73.86 | 0/14 | 2/17 |
| Rinehart Path | 2 | image right | 51 | 73.86 | 0/47 | 2/51 |
| Rinehart Path | 2 | unknown | 18 | 73.86 | 0/0 | 1/18 |
| West Orange Path | 1 | image left | 13 | 28.64 | 0/7 | 2/13 |
| West Orange Path | 1 | image right | 10 | 28.64 | 0/2 | 8/10 |
| West Orange Path | 1 | unknown | 5 | 28.64 | 0/0 | 0/5 |
| West Orange Path | 2 | image left | 14 | 64.05 | 0/10 | 1/14 |
| West Orange Path | 2 | image right | 10 | 64.05 | 0/9 | 0/10 |
| West Orange Path | 2 | unknown | 4 | 64.05 | 0/0 | 0/4 |

| Click-edge distance px | Original crop missing (rate [95% CI]) | Proposals | Hybrid frame MAE [95% CI] |
| --- | ---: | ---: | ---: |
| 0–<24 | 28/49 (57.1% [44.4%, 71.4%]) | 29/49 | 3.94 [2.85, 5.18] |
| 24–<48 | 6/20 (30.0% [14.3%, 48.9%]) | 15/20 | 4.75 [2.89, 6.91] |
| 48–<96 | 12/69 (17.4% [8.6%, 26.5%]) | 66/69 | 2.34 [1.78, 3.01] |
| ≥96 | 13/113 (11.5% [4.0%, 18.1%]) | 110/113 | 2.05 [1.64, 2.50] |

The high missing rate at the edge, observed clipping, and earlier detector stills support a camera-geometry limit for some riders. Lighting, direction and checkpoint confidence also vary, so the full association cannot be attributed to clipping alone.

The [fitted-support queue](b2/fitted_support_review_queue.csv) contains **39 marks**. Show the supporting boxes and gap length before disclosing suggestions when independent review is the goal. Prefilled clicks could anchor annotators. The app and its annotations were untouched.

| Support gap frames | Queue marks | Hybrid proposals | Hybrid frame MAE [95% CI] |
| --- | ---: | ---: | ---: |
| 0–<8 | 10 | 10 | 4.13 [2.96, 5.48] |
| 8–<16 | 13 | 13 | 4.36 [2.55, 6.69] |
| 16–<24 | 6 | 6 | 5.49 [1.43, 10.10] |
| ≥24 | 10 | 10 | 4.62 [2.33, 6.92] |

### Click revision proxy

The audit history contains **1** geometrically matched same-line revision across 1 video. 8 other slot edits changed physical line or failed the same-line check. The surviving revision moved 2.83 pixels and zero frames. This is a lower-bound observation in one case, with no independent re-annotation. The share of remaining timing error attributable to click noise is unidentifiable.

[All additions and uncertainty intervals](b2/additions.json) · [Edge records](b2/image_edge_records.json) · [Audit revision pairs](b2/click_revision_pairs.json)

### Gate B2 decision

The learning curves and additions are complete. Task 5’s one-factor diagnostics remain pending. The [prepared final scoring entry point](b2/final_holdout_score.py) and [evaluation design](b2/final_evaluation_design.json) were not run. Final model artifacts and policy thresholds are to be frozen on development data before separate authorization.

[Plain-language summary](b2/SUMMARY_B2.md)

## Gate C — final development decisions

**Development, exploratory.** The split was held fixed and the holdout stayed sealed. The findings apply to the three recorded camera sites and the annotated development riders.

### 1. Blind repeat-click packet

The standalone reviewer contains 30 clips, with 10 at Pleasant Hill Path, 10 at Rinehart Path, 10 at West Orange Path. 8 use a physical line within 48 pixels of the image border and 8 riders have both lines available. The order is shuffled. The clips start at a randomized offset from a track-geometry anchor. The page displays the physical line and original playback frames. The scorer’s earlier clicks and model suggestions stay outside the reviewer page.

Open the reviewer, re-mark independently, and download the JSON when finished. The scorer can join that export to the separate reference key and report mean and median absolute timing difference, signed SD, agreement within one and two frames, and paired rider speed difference. The model comparison uses the same repeat-marked cases.

[Open the blind reviewer](gate_c/blind_review/index.html)

The reviewer returned 28 marks. C05 and C24 were unsubmitted. C13 was excluded because multiple cyclists were present and the repeat click was closer to other tracks than to the intended rider.

On 27 scored repeats, mean absolute difference was 0.96 [0.58, 1.59] frames, median 1.00 frame, and signed SD 1.50 frames. 85.2% were within one frame and 96.3% within two. Mean absolute speed difference across 7 riders with both crossings was 0.14 [0.06, 0.24] mph.

On the same 23 cases with a direction-shift proposal, repeat-click MAE was 1.00 frame. The model differed from the original by 1.62 frames and from the repeat by 1.50 frames. Under independent, equally variable click errors, about 25.1% of the model’s squared timing discrepancy on these cases could be attributed to click noise. This is a sensitivity estimate, not an identified share.

[Repeat-mark results](gate_c/repeat_measurement.json) · [All submitted marks sensitivity analysis](gate_c/repeat_measurement_all_submitted.json)

### 2. Crop size, padding and temporal context

All variants use the same development video folds, proposal windows, training labels and support policy. Sizes are regenerated from the playback pixels before feature extraction. The classifier and ridge hybrid retain their original descriptor sizes. The padding comparison holds resolution at 64 pixels. The temporal variant stacks the frame and its immediate neighbors, with a center-frame fallback when a neighbor is unavailable. Directions and crop placement use track geometry, independent of the review click.

MAE is in frames. Paired differences are variant error minus comparator error on their common predicted marks. Intervals resample videos. The training SD describes variation in the base-relative effect across 12 paired training-video resamples. Edge strata use the saved click for scoring only.

| Population | Direction-shift proposals | Direction-shift MAE [95% CI] |
| --- | ---: | ---: |
| all | 188/251 | 2.58 [2.07, 3.11] |
| under_48px | 23/69 | 7.35 [5.21, 9.98] |
| at_least_48px | 165/182 | 1.91 [1.44, 2.47] |

#### all

| Variant | Model | Proposals | Frame MAE [95% CI] | Paired Δ vs 64 px / .35 [95% CI] | Training-resample Δ SD | Paired Δ vs direction shift [95% CI] |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 64px_pad0.35 | classifier_a | 207/251 | 2.79 [2.36, 3.21] | 0.00 [0.00, 0.00] | 0.00 | 0.69 [0.32, 1.09] |
| 64px_pad0.35 | hybrid | 220/251 | 2.59 [2.29, 2.86] | 0.00 [0.00, 0.00] | 0.00 | -0.07 [-0.49, 0.33] |
| 96px_pad0.35 | classifier_a | 204/251 | 2.79 [2.35, 3.22] | 0.01 [-0.02, 0.04] | 0.01 | 0.66 [0.30, 1.06] |
| 96px_pad0.35 | hybrid | 220/251 | 2.58 [2.28, 2.86] | -0.01 [-0.05, 0.03] | 0.02 | -0.08 [-0.51, 0.31] |
| 128px_pad0.35 | classifier_a | 204/251 | 2.80 [2.37, 3.23] | 0.02 [-0.02, 0.06] | 0.03 | 0.67 [0.30, 1.08] |
| 128px_pad0.35 | hybrid | 220/251 | 2.60 [2.29, 2.89] | 0.01 [-0.04, 0.06] | 0.03 | -0.05 [-0.48, 0.33] |
| 192px_pad0.35 | classifier_a | 205/251 | 2.86 [2.42, 3.28] | 0.05 [-0.00, 0.09] | 0.05 | 0.70 [0.33, 1.11] |
| 192px_pad0.35 | hybrid | 221/251 | 2.66 [2.31, 2.98] | 0.04 [-0.04, 0.12] | 0.04 | -0.03 [-0.44, 0.36] |
| 256px_pad0.35 | classifier_a | 206/251 | 2.90 [2.46, 3.33] | 0.06 [0.00, 0.11] | 0.03 | 0.75 [0.37, 1.17] |
| 256px_pad0.35 | hybrid | 221/251 | 2.67 [2.32, 3.00] | 0.05 [-0.05, 0.15] | 0.03 | -0.01 [-0.44, 0.38] |
| 64px_pad0.20 | classifier_a | 207/251 | 2.78 [2.34, 3.20] | -0.01 [-0.09, 0.08] | 0.05 | 0.65 [0.28, 1.03] |
| 64px_pad0.20 | hybrid | 222/251 | 2.67 [2.35, 2.98] | 0.06 [-0.01, 0.13] | 0.05 | 0.00 [-0.44, 0.39] |
| 64px_pad0.50 | classifier_a | 204/251 | 2.93 [2.52, 3.35] | 0.08 [-0.00, 0.16] | 0.03 | 0.86 [0.48, 1.29] |
| 64px_pad0.50 | hybrid | 219/251 | 2.56 [2.26, 2.85] | -0.03 [-0.11, 0.05] | 0.04 | -0.09 [-0.53, 0.32] |
| 64px_temporal | classifier_a | 205/251 | 2.73 [2.30, 3.16] | -0.11 [-0.16, -0.05] | 0.03 | 0.57 [0.19, 0.98] |
| 64px_temporal | hybrid | 219/251 | 2.68 [2.38, 2.98] | 0.06 [-0.00, 0.13] | 0.03 | 0.00 [-0.44, 0.43] |

#### under 48px

| Variant | Model | Proposals | Frame MAE [95% CI] | Paired Δ vs 64 px / .35 [95% CI] | Training-resample Δ SD | Paired Δ vs direction shift [95% CI] |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 64px_pad0.35 | classifier_a | 35/69 | 4.31 [3.08, 5.55] | 0.00 [0.00, 0.00] | 0.00 | -0.12 [-1.35, 1.18] |
| 64px_pad0.35 | hybrid | 44/69 | 4.26 [3.35, 5.34] | 0.00 [0.00, 0.00] | 0.00 | -2.32 [-4.77, -0.07] |
| 96px_pad0.35 | classifier_a | 35/69 | 4.28 [2.99, 5.56] | -0.04 [-0.10, 0.02] | 0.03 | -0.17 [-1.51, 1.23] |
| 96px_pad0.35 | hybrid | 44/69 | 4.29 [3.37, 5.36] | 0.03 [-0.02, 0.08] | 0.05 | -2.24 [-4.71, 0.01] |
| 128px_pad0.35 | classifier_a | 35/69 | 4.28 [2.96, 5.60] | -0.03 [-0.13, 0.07] | 0.13 | -0.19 [-1.60, 1.27] |
| 128px_pad0.35 | hybrid | 44/69 | 4.36 [3.43, 5.43] | 0.10 [0.02, 0.17] | 0.09 | -2.13 [-4.55, 0.14] |
| 192px_pad0.35 | classifier_a | 36/69 | 4.45 [3.07, 5.81] | -0.02 [-0.14, 0.11] | 0.31 | -0.17 [-1.62, 1.30] |
| 192px_pad0.35 | hybrid | 45/69 | 4.54 [3.54, 5.69] | 0.16 [0.05, 0.27] | 0.13 | -2.02 [-4.38, 0.19] |
| 256px_pad0.35 | classifier_a | 36/69 | 4.45 [3.08, 5.81] | -0.02 [-0.14, 0.11] | 0.06 | -0.17 [-1.62, 1.30] |
| 256px_pad0.35 | hybrid | 45/69 | 4.50 [3.49, 5.61] | 0.12 [-0.01, 0.25] | 0.13 | -2.10 [-4.44, 0.06] |
| 64px_pad0.20 | classifier_a | 37/69 | 4.47 [3.18, 5.68] | 0.10 [-0.13, 0.31] | 0.10 | 0.16 [-1.04, 1.43] |
| 64px_pad0.20 | hybrid | 46/69 | 4.40 [3.47, 5.46] | 0.09 [-0.10, 0.29] | 0.13 | -2.12 [-4.55, 0.10] |
| 64px_pad0.50 | classifier_a | 35/69 | 4.82 [3.36, 6.59] | -0.12 [-0.30, 0.06] | 0.16 | 1.23 [-1.09, 4.83] |
| 64px_pad0.50 | hybrid | 44/69 | 4.27 [3.29, 5.39] | -0.02 [-0.19, 0.15] | 0.07 | -2.24 [-4.77, 0.11] |
| 64px_temporal | classifier_a | 34/69 | 4.63 [3.32, 5.98] | 0.07 [-0.14, 0.25] | 0.14 | -0.04 [-1.38, 1.31] |
| 64px_temporal | hybrid | 43/69 | 4.47 [3.48, 5.56] | 0.01 [-0.18, 0.19] | 0.10 | -2.34 [-4.82, -0.07] |

#### at least 48px

| Variant | Model | Proposals | Frame MAE [95% CI] | Paired Δ vs 64 px / .35 [95% CI] | Training-resample Δ SD | Paired Δ vs direction shift [95% CI] |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 64px_pad0.35 | classifier_a | 172/182 | 2.48 [2.03, 2.98] | 0.00 [0.00, 0.00] | 0.00 | 0.76 [0.38, 1.16] |
| 64px_pad0.35 | hybrid | 176/182 | 2.17 [1.83, 2.52] | 0.00 [0.00, 0.00] | 0.00 | 0.25 [-0.10, 0.54] |
| 96px_pad0.35 | classifier_a | 169/182 | 2.48 [2.01, 2.97] | 0.02 [-0.01, 0.05] | 0.02 | 0.74 [0.36, 1.15] |
| 96px_pad0.35 | hybrid | 176/182 | 2.16 [1.80, 2.51] | -0.02 [-0.07, 0.03] | 0.03 | 0.23 [-0.12, 0.51] |
| 128px_pad0.35 | classifier_a | 169/182 | 2.49 [2.02, 2.98] | 0.03 [-0.01, 0.08] | 0.03 | 0.75 [0.38, 1.17] |
| 128px_pad0.35 | hybrid | 176/182 | 2.17 [1.81, 2.52] | -0.01 [-0.07, 0.05] | 0.03 | 0.24 [-0.11, 0.51] |
| 192px_pad0.35 | classifier_a | 169/182 | 2.52 [2.06, 3.00] | 0.06 [0.00, 0.11] | 0.03 | 0.78 [0.40, 1.19] |
| 192px_pad0.35 | hybrid | 176/182 | 2.18 [1.81, 2.57] | 0.01 [-0.08, 0.10] | 0.03 | 0.25 [-0.10, 0.53] |
| 256px_pad0.35 | classifier_a | 170/182 | 2.57 [2.11, 3.05] | 0.07 [0.01, 0.13] | 0.03 | 0.83 [0.45, 1.23] |
| 256px_pad0.35 | hybrid | 176/182 | 2.21 [1.82, 2.60] | 0.03 [-0.08, 0.15] | 0.03 | 0.28 [-0.08, 0.56] |
| 64px_pad0.20 | classifier_a | 170/182 | 2.41 [1.95, 2.89] | -0.03 [-0.12, 0.05] | 0.05 | 0.70 [0.32, 1.08] |
| 64px_pad0.20 | hybrid | 176/182 | 2.22 [1.87, 2.56] | 0.05 [-0.04, 0.13] | 0.04 | 0.30 [-0.05, 0.59] |
| 64px_pad0.50 | classifier_a | 169/182 | 2.54 [2.08, 3.02] | 0.12 [0.04, 0.21] | 0.04 | 0.83 [0.46, 1.23] |
| 64px_pad0.50 | hybrid | 175/182 | 2.13 [1.79, 2.48] | -0.03 [-0.12, 0.06] | 0.05 | 0.21 [-0.16, 0.52] |
| 64px_temporal | classifier_a | 171/182 | 2.35 [1.87, 2.85] | -0.14 [-0.20, -0.08] | 0.02 | 0.62 [0.25, 1.03] |
| 64px_temporal | hybrid | 176/182 | 2.25 [1.89, 2.59] | 0.08 [0.01, 0.15] | 0.04 | 0.33 [-0.04, 0.64] |

Temporal stacking improved classifier timing by 0.11 frames on common proposals (signed change -0.11 [-0.16, -0.05]). The hybrid did not improve from stacking. No resolution or padding gain clearly exceeded training-resample variability and the video-bootstrap uncertainty. The two requested diagnostics did not both improve performance, so the architecture and training-strategy sweeps were skipped.

[Diagnostic metrics and intervals](gate_c/diagnostics.json)

### 3. Final candidate and operating point

The development comparison fixed ±2 mph tolerance and a 90% calibration target with at least ten accepted training-fold riders. Both crossings must have detected-box support within eight frames. The detected bottom center is projected onto the physical line to estimate edge clearance. Either crossing under 48 pixels from the edge, fitted-only support, missing detection, or a failed threshold sends the rider to review. The saved click is used for scoring only. Only the reference speed uses the human timings.

| Candidate | Estimated speeds before routing | Accept eligible after routing | Accepted / all reference riders | Observed precision [95% video CI] |
| --- | ---: | ---: | ---: | ---: |
| direction_shift | 65/124 | 20 | 18/124 (14.5%) | 100.0% [100.0%, 100.0%] |
| hybrid | 95/124 | 25 | 20/124 (16.1%) | 95.0% [85.7%, 100.0%] |

For the simple model, all 18 accepted cases were correct. Resampling these observed videos returns 100% in every replicate. This degenerate interval cannot establish perfect reliability on future riders.

| Candidate | Accepted speed source | Mean [95% CI], mph | Median [95% CI], mph | 85th percentile [95% CI], mph |
| --- | --- | ---: | ---: | ---: |
| direction_shift | automatic | 11.60 [9.38, 13.91] | 10.20 [7.89, 15.95] | 16.55 [11.60, 20.26] |
| direction_shift | human | 11.91 [9.77, 14.13] | 10.58 [8.28, 16.13] | 16.57 [12.10, 20.63] |
| hybrid | automatic | 12.92 [11.07, 14.94] | 12.12 [9.59, 15.87] | 17.22 [14.07, 20.50] |
| hybrid | human | 12.71 [11.06, 14.52] | 12.27 [9.68, 14.60] | 16.57 [13.93, 19.85] |

**Selected system: direction shift plus detected track gap.** The hybrid accepted two more riders under the same routing policy, with one miss outside ±2 mph. The simple model uses box geometry and one transparent confidence variable. Its small coverage cost is preferable to the added dependencies of the hybrid and combined scorer.

The frozen candidate shifts the box bottom center forward by 40% of its width. It uses a 12-frame crossing bracket and accepts detected gaps up to 28 frames after the support and edge gates. The full-development refit smoke test returned 20/124 accepts. The comparison table above uses the out-of-fold policy results.

[Coverage removals, fold thresholds and speed summaries](gate_c/candidate_results.json)

### 4. Random-review group speed statement

This estimates the mean and median of the 95 development riders with both hybrid speed proposals, separately from the selected direction-shift review policy. Subsetting to paired riders changes which riders the estimate represents. The all-human 124-rider summary is displayed for context. The correction uses a fixed random permutation of paired riders, with nested samples and no uncertainty-ranked sampling.

| Population | Riders | Mean mph [95% video CI] | Median mph [95% video CI] |
| --- | ---: | ---: | ---: |
| All human reference riders | 124 | 12.08 [11.35, 12.77] | 12.02 [10.77, 12.77] |
| Paired human riders | 95 | 12.35 [11.52, 13.21] | 12.02 [10.76, 13.47] |
| Paired automatic speeds | 95 | 12.54 [11.62, 13.46] | 11.68 [10.34, 13.47] |

| Randomly reviewed riders | Reviewed videos | Corrected mean mph [95% interval] | Corrected median mph [95% interval] |
| ---: | ---: | ---: | ---: |
| 10 | 10 | 11.30 [9.27, 12.56] | 12.26 [9.46, 12.26] |
| 20 | 19 | 11.69 [10.55, 12.53] | 12.26 [12.18, 12.26] |
| 40 | 37 | 12.01 [11.48, 12.49] | 12.26 [12.18, 12.26] |
| 60 | 49 | 12.15 [11.82, 12.42] | 12.02 [11.40, 12.26] |
| 80 | 59 | 12.31 [12.11, 12.49] | 12.02 [11.25, 12.26] |

The mean correction adds the sampled human-minus-automatic speed residual to the automatic mean. The median correction adjusts the automatic empirical distribution using the sampled human and automatic values. The approximate intervals resample reviewed video groups and apply a finite-population adjustment. A random reviewer sample gives a defensible uncertainty statement even when the uncorrected mean is already close. The small-sample interval can be wide and its corrected point estimate can move away from the human mean. The 20- and 40-rider median intervals miss the known paired median in this simulated draw, so the nominal intervals should not be read as a calibration guarantee.

[Random-review estimates](gate_c/group_statement.json)

### 5. Frozen evaluation package

The selected model is deterministic. Its inference code, configuration, split and dependencies are fingerprinted. The final scorer generates proposals for both physical lines from the saved tracks before opening scoring annotations. A final-run marker prevents a second scoring run.

The frozen report will include:

- Eligible crossings and rider pairs, with proposal and accept counts, edge and support review reasons.
- Crossing error mean absolute, median absolute, bias, and within 1, 2, and 3 frames with video intervals.
- Rider speed acceptance correct and wrong, coverage over all reference riders, precision within ±2 mph and video interval.
- Speed mean, median, and 85th percentile for accepted paired manual and automatic estimates, with speed MAE and bias.
- Candidate versus fully manual cohort and paired automatic speed distributions with video intervals.
- Site, physical line, and detected-box/edge breakdown as descriptive subgroup counts.

[Frozen evaluation design](b2/final_evaluation_design.json) · [Candidate settings](gate_c/frozen_direction_shift.json) · [Prepared final scorer](gate_c/final_evaluator.py)

**Gate C stops here.** No final holdout inference or scoring was run.

## Authorized final holdout evaluation

**Final held-out result.** Slurm job 54334945 ran the frozen **direction shift plus RT-DETR v3 low-confidence redetection supplement**. The detector confidence was 0.05, the edge clearance gate was 48 px, and the final track-gap cutoff was 28 frames. The holdout has now been scored **three times total**: the first pilot, Round 2, and this single authorized final evaluation of the frozen candidate. The initial cluster launch failed during import before creating a run marker or reading the scoring annotations. A compatibility launcher loaded the same frozen functions without editing their source.

### 1. Crossing and rider coverage, with review routes

| Population | Eligible | With proposal | Accepted |
| --- | ---: | ---: | ---: |
| Crossings | 70 | 41 | 14 |
| Reference riders | 34 | 10 | 7 |

| Rider review reason | Riders |
| --- | ---: |
| unverified detected support | 4 |
| edge under 48px | 5 |
| no proposal | 24 |

Review reasons can overlap for a rider whose crossings triggered different rules.

### 2. Crossing timing error

| Population | Predicted / eligible | MAE, frames | Median absolute error, frames | Signed bias, frames | Within ±1 frame | Within ±2 frames | Within ±3 frames |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All eligible | 41/70 | 1.58 [1.12, 2.24] | 0.90 [0.51, 1.72] | 0.24 [-0.39, 1.11] | 51.2% [37.1%, 65.6%] | 73.2% [58.3%, 86.4%] | 78.0% [63.9%, 89.5%] |
| Accepted rider crossings | 14/14 | 2.34 [1.26, 3.80] | 2.00 [0.57, 3.68] | 1.34 [-0.11, 3.25] | 42.9% [21.4%, 64.3%] | 50.0% [28.6%, 71.4%] | 57.1% [35.7%, 78.6%] |

Intervals are 95% video bootstraps. Positive bias means the estimate was later than the manual mark.

### 3. Rider acceptance within ±2 mph

| Site | Reference riders | Accepted | Coverage | Correct | Wrong | Precision [95% exact binomial CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall | 34 | 7 | 20.6% | 7 | 0 | 100.0% [59.0%, 100.0%] |
| Pleasant Hill Path | 1 | 0 | 0.0% | 0 | 0 | — |
| Rinehart Path | 28 | 3 | 10.7% | 3 | 0 | 100.0% [29.2%, 100.0%] |
| West Orange Path | 5 | 4 | 80.0% | 4 | 0 | 100.0% [39.8%, 100.0%] |

| Site | Video | Track | Automatic mph | Manual mph | Signed error mph | Within ±2 mph |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Rinehart Path | 02fbc969bc | 40 | 20.88 | 22.70 | -1.82 | Yes |
| Rinehart Path | 0d4f91eab1 | 469 | 14.63 | 14.95 | -0.32 | Yes |
| Rinehart Path | d97e2cb478 | 1 | 14.57 | 16.57 | -1.99 | Yes |
| West Orange Path | 0b2859e1f4 | 148 | 6.07 | 5.87 | 0.20 | Yes |
| West Orange Path | 1a33dc44d5 | 4 | 10.00 | 10.77 | -0.77 | Yes |
| West Orange Path | 8be1ad2411 | 3 | 7.83 | 8.23 | -0.40 | Yes |
| West Orange Path | 96f50873ef | 1 | 7.25 | 7.60 | -0.35 | Yes |

Precision uses two-sided Clopper–Pearson intervals. All other reported intervals are video bootstraps.

### 4. Accepted rider speed distribution and agreement

| Source | Riders | Mean mph | Median mph | 85th percentile mph |
| --- | ---: | ---: | ---: | ---: |
| Accepted automatic | 7 | 11.60 [8.43, 15.66] | 10.00 [7.25, 14.63] | 15.25 [10.00, 20.88] |
| Accepted human | 7 | 12.38 [8.79, 16.98] | 10.77 [7.60, 16.57] | 17.18 [10.77, 22.70] |

| Agreement on accepted riders | mph [95% video CI] |
| --- | ---: |
| mae | 0.84 [0.37, 1.42] |
| bias | -0.78 [-1.38, -0.25] |

### 5. Fully manual cohort and paired automatic speed distributions

| Source | Riders | Mean mph [95% video CI] | Median mph [95% video CI] | 85th percentile mph [95% video CI] |
| --- | ---: | ---: | ---: | ---: |
| Fully manual cohort | 34 | 13.78 [12.02, 15.85] | 13.20 [11.15, 15.72] | 19.81 [15.34, 21.29] |
| Paired automatic | 10 | 12.80 [8.98, 16.77] | 12.42 [7.83, 17.75] | 18.69 [10.69, 21.88] |
| Paired manual | 10 | 13.28 [9.34, 17.13] | 12.86 [8.23, 18.17] | 18.65 [10.77, 22.70] |

### 6. Site, physical line and support subgroups

| Site | Crossings with proposals / eligible | Riders with proposals / reference | Accepted riders |
| --- | ---: | ---: | ---: |
| Pleasant Hill Path | 1/2 | 0/1 | 0 |
| Rinehart Path | 31/56 | 6/28 | 3 |
| West Orange Path | 9/12 | 4/5 | 4 |

| Breakdown | Crossings with proposals / eligible | Frame MAE [95% video CI] |
| --- | ---: | ---: |
| Physical line 1 | 12/36 | 2.94 [1.77, 4.12] |
| Physical line 2 | 29/34 | 1.02 [0.72, 1.45] |
| Verified detector support | 36/36 | 1.46 [1.00, 2.22] |
| Edge under 48 px | 5/5 | 1.36 [0.56, 2.34] |

The two support rows are descriptive subsets. Edge-near crossings can also have verified detector support.

### Development comparison

**Exploratory, post-hoc.** Development values reconstruct the same quantities from the saved out-of-fold outputs. Development used the pre-frozen fold-specific cutoffs of 9, 28 and 28 frames. The final evaluation used the frozen 28-frame cutoff.

| Quantity | Development | Final holdout |
| --- | ---: | ---: |
| Accepted / reference | 27/124 | 7/34 |
| Correct / accepted within ±2 mph | 27/27 | 7/7 |
| All timing MAE | 1.51 | 1.58 |
| All timing median absolute error | 0.83 | 0.90 |
| All timing bias | -0.25 | 0.24 |
| All timing within ±1 frame | 51.9% | 51.2% |
| All timing within ±2 frames | 72.1% | 73.2% |
| All timing within ±3 frames | 85.1% | 78.0% |
| Accepted timing MAE | 1.70 | 2.34 |
| Accepted timing median absolute error | 1.20 | 2.00 |
| Accepted timing bias | 0.05 | 1.34 |
| Accepted timing within ±1 frame | 44.4% | 42.9% |
| Accepted timing within ±2 frames | 70.4% | 50.0% |
| Accepted timing within ±3 frames | 83.3% | 57.1% |
| Riders with paired estimates | 36 | 10 |
| Paired automatic mean, mph | 11.96 | 12.80 |
| Paired automatic median, mph | 11.06 | 12.42 |
| Paired human mean, mph | 12.41 | 13.28 |
| Paired human median, mph | 11.71 | 12.86 |

[Frozen design](b2/final_evaluation_design.json) · [Frozen evaluator output](gate_c/final_holdout_results.json) · [Reporting data and exact intervals](support/authorized_final_report_data.json)
