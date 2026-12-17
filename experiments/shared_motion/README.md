# Shared trajectory evidence across eight CycleScope methods

**Development** · 82 clips, 250 reviewed crossings, 124 complete speeds. Pose returned 123 speeds at 0.75 mph MAE. On the 70 riders newly covered by Pose, MAE was 0.89 mph. The new results increase coverage. Mean error over returned speeds also rose for all eight methods.

**Baxter diagnostic** · 16 clips, 76 crossings, 38 complete speeds. Direction Shift returned 38 speeds at 1.00 mph MAE. ResNet18 also returned 38, at 2.47 mph MAE. Full videos were unavailable. The image-dependent methods use verified cached outputs and geometric transfer only. Do not interpret their Baxter counts as full image replay results.

## How to read the tables

Each arrow compares the original output with the experimental output. Coverage counts require both crossings for the same rider. MAE is mean absolute error. Percentages are over returned speeds, inclusive of the threshold. Dashes mean no predictions. New MAE uses only riders with a missing baseline speed and a new complete speed. Total refers to the three development sites only. A short clip with one reviewed line contributes to crossing metrics only.

## Development combined

| Method | Complete / 124 | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |
|---|---:|---:|---:|---:|---:|---:|
| Original Box | 3 → 99 | 0.68 → 1.01 | 100.0 → 57.6 | 100.0 → 91.9 | 100.0 → 97.0 | 1.02 |
| Track-Based | 13 → 122 | 0.78 → 1.05 | 84.6 → 64.8 | 100.0 → 86.9 | 100.0 → 95.1 | 1.09 |
| Direction Shift | 33 → 123 | 0.67 → 0.94 | 78.8 → 71.5 | 97.0 → 87.0 | 100.0 → 94.3 | 1.06 |
| Ridge | 25 → 123 | 0.66 → 0.95 | 76.0 → 67.5 | 96.0 → 89.4 | 96.0 → 95.1 | 1.04 |
| Logistic | 87 → 123 | 0.86 → 1.06 | 70.1 → 63.4 | 90.8 → 87.0 | 96.6 → 93.5 | 1.43 |
| ResNet18 | 91 → 122 | 0.80 → 0.96 | 74.7 → 67.2 | 89.0 → 84.4 | 95.6 → 93.4 | 1.31 |
| Line Strip | 41 → 122 | 0.72 → 0.99 | 73.2 → 65.6 | 97.6 → 91.0 | 100.0 → 98.4 | 1.13 |
| Pose | 53 → 123 | 0.51 → 0.75 | 83.0 → 72.4 | 98.1 → 94.3 | 100.0 → 98.4 | 0.89 |

| Method | Crossings / 250 | MAE (frames) | Worst error (frames) |
|---|---:|---:|---:|
| Original Box | 69 → 205 | 4.06 → 4.74 | 13.17 → 23.29 |
| Track-Based | 123 → 247 | 3.97 → 4.91 | 22.96 → 35.75 |
| Direction Shift | 150 → 248 | 1.52 → 2.59 | 7.71 → 28.31 |
| Ridge | 117 → 248 | 1.48 → 3.56 | 8.09 → 30.17 |
| Logistic | 210 → 248 | 2.31 → 3.01 | 13.29 → 31.49 |
| ResNet18 | 214 → 247 | 2.30 → 2.96 | 15.23 → 60.11 |
| Line Strip | 137 → 246 | 2.75 → 2.92 | 19.49 → 19.49 |
| Pose | 160 → 248 | 1.61 → 2.69 | 16.55 → 45.70 |

## Pleasant Hill Path

| Method | Complete / 11 | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |
|---|---:|---:|---:|---:|---:|---:|
| Original Box | 0 → 10 | — → 0.64 | — → 80.0 | — → 100.0 | — → 100.0 | 0.64 |
| Track-Based | 2 → 10 | 0.66 → 0.72 | 100.0 → 80.0 | 100.0 → 90.0 | 100.0 → 100.0 | 0.73 |
| Direction Shift | 4 → 10 | 0.80 → 0.59 | 50.0 → 70.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.45 |
| Ridge | 2 → 10 | 0.97 → 0.76 | 50.0 → 80.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.70 |
| Logistic | 8 → 10 | 0.84 → 0.74 | 62.5 → 70.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.30 |
| ResNet18 | 7 → 10 | 0.52 → 0.49 | 71.4 → 80.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.39 |
| Line Strip | 5 → 10 | 0.15 → 0.44 | 100.0 → 80.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.73 |
| Pose | 2 → 10 | 0.75 → 0.32 | 50.0 → 90.0 | 100.0 → 100.0 | 100.0 → 100.0 | 0.22 |

| Method | Crossings / 23 | MAE (frames) | Worst error (frames) |
|---|---:|---:|---:|
| Original Box | 3 → 21 | 4.36 → 5.93 | 6.35 → 17.18 |
| Track-Based | 11 → 21 | 4.47 → 6.03 | 7.04 → 13.47 |
| Direction Shift | 14 → 21 | 2.32 → 2.64 | 7.71 → 13.24 |
| Ridge | 10 → 21 | 2.31 → 3.92 | 8.09 → 13.90 |
| Logistic | 18 → 21 | 3.88 → 4.42 | 10.25 → 11.30 |
| ResNet18 | 17 → 21 | 3.13 → 2.97 | 15.23 → 15.75 |
| Line Strip | 14 → 21 | 3.86 → 4.28 | 7.00 → 9.31 |
| Pose | 10 → 21 | 3.58 → 3.74 | 8.44 → 8.93 |

## Rinehart Path

| Method | Complete / 86 | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |
|---|---:|---:|---:|---:|---:|---:|
| Original Box | 0 → 67 | — → 1.17 | — → 46.3 | — → 89.6 | — → 95.5 | 1.17 |
| Track-Based | 3 → 85 | 0.92 → 1.14 | 66.7 → 58.8 | 100.0 → 84.7 | 100.0 → 94.1 | 1.15 |
| Direction Shift | 16 → 86 | 0.74 → 1.02 | 75.0 → 69.8 | 93.8 → 83.7 | 100.0 → 94.2 | 1.08 |
| Ridge | 12 → 86 | 0.81 → 0.99 | 66.7 → 64.0 | 91.7 → 87.2 | 91.7 → 95.3 | 1.03 |
| Logistic | 61 → 86 | 0.90 → 1.13 | 70.5 → 62.8 | 88.5 → 86.0 | 95.1 → 90.7 | 1.62 |
| ResNet18 | 66 → 85 | 0.91 → 1.03 | 71.2 → 64.7 | 86.4 → 83.5 | 93.9 → 91.8 | 1.33 |
| Line Strip | 27 → 85 | 0.86 → 1.10 | 63.0 → 63.5 | 96.3 → 88.2 | 100.0 → 97.6 | 1.21 |
| Pose | 38 → 86 | 0.48 → 0.84 | 84.2 → 69.8 | 97.4 → 93.0 | 100.0 → 97.7 | 1.03 |

| Method | Crossings / 172 | MAE (frames) | Worst error (frames) |
|---|---:|---:|---:|
| Original Box | 47 → 137 | 3.89 → 4.49 | 8.37 → 18.58 |
| Track-Based | 81 → 171 | 3.62 → 4.56 | 8.37 → 35.75 |
| Direction Shift | 97 → 172 | 1.17 → 2.29 | 6.38 → 24.16 |
| Ridge | 74 → 172 | 1.23 → 3.40 | 7.89 → 30.17 |
| Logistic | 147 → 172 | 2.11 → 2.78 | 12.02 → 31.49 |
| ResNet18 | 152 → 171 | 2.06 → 2.59 | 13.42 → 60.11 |
| Line Strip | 96 → 170 | 2.43 → 2.58 | 13.74 → 14.27 |
| Pose | 114 → 172 | 1.30 → 2.35 | 7.76 → 45.70 |

## West Orange Path

| Method | Complete / 27 | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |
|---|---:|---:|---:|---:|---:|---:|
| Original Box | 3 → 22 | 0.68 → 0.70 | 100.0 → 81.8 | 100.0 → 95.5 | 100.0 → 100.0 | 0.71 |
| Track-Based | 8 → 27 | 0.76 → 0.89 | 87.5 → 77.8 | 100.0 → 92.6 | 100.0 → 96.3 | 0.95 |
| Direction Shift | 13 → 27 | 0.55 → 0.82 | 92.3 → 77.8 | 100.0 → 92.6 | 100.0 → 92.6 | 1.21 |
| Ridge | 11 → 27 | 0.43 → 0.88 | 90.9 → 74.1 | 100.0 → 92.6 | 100.0 → 92.6 | 1.27 |
| Logistic | 18 → 27 | 0.74 → 0.96 | 72.2 → 63.0 | 94.4 → 85.2 | 100.0 → 100.0 | 1.15 |
| ResNet18 | 18 → 27 | 0.50 → 0.89 | 88.9 → 70.4 | 94.4 → 81.5 | 100.0 → 96.3 | 1.58 |
| Line Strip | 9 → 27 | 0.62 → 0.85 | 88.9 → 66.7 | 100.0 → 96.3 | 100.0 → 100.0 | 0.96 |
| Pose | 13 → 27 | 0.54 → 0.66 | 84.6 → 74.1 | 100.0 → 96.3 | 100.0 → 100.0 | 0.77 |

| Method | Crossings / 55 | MAE (frames) | Worst error (frames) |
|---|---:|---:|---:|
| Original Box | 19 → 47 | 4.43 → 4.94 | 13.17 → 23.29 |
| Track-Based | 31 → 55 | 4.71 → 5.55 | 22.96 → 23.29 |
| Direction Shift | 39 → 55 | 2.11 → 3.51 | 6.52 → 28.31 |
| Ridge | 33 → 55 | 1.79 → 3.92 | 5.51 → 24.76 |
| Logistic | 45 → 55 | 2.34 → 3.17 | 13.29 → 23.53 |
| ResNet18 | 45 → 55 | 2.79 → 4.10 | 9.79 → 24.21 |
| Line Strip | 27 → 55 | 3.30 → 3.43 | 19.49 → 19.49 |
| Pose | 36 → 55 | 2.04 → 3.36 | 16.55 → 25.52 |

## Baxter

| Method | Complete / 38 | MAE (mph) | ≤1 mph (%) | ≤2 mph (%) | ≤3 mph (%) | New MAE (mph) |
|---|---:|---:|---:|---:|---:|---:|
| Original Box | 5 → 24 | 0.66 → 3.58 | 100.0 → 41.7 | 100.0 → 41.7 | 100.0 → 58.3 | 4.35 |
| Track-Based | 6 → 37 | 0.57 → 3.08 | 100.0 → 24.3 | 100.0 → 40.5 | 100.0 → 73.0 | 3.57 |
| Direction Shift | 10 → 38 | 0.80 → 1.00 | 80.0 → 76.3 | 90.0 → 89.5 | 100.0 → 92.1 | 0.97 |
| Ridge | 6 → 9 | 1.26 → 1.04 | 16.7 → 33.3 | 100.0 → 100.0 | 100.0 → 100.0 | 0.60 |
| Logistic | 33 → 37 | 2.51 → 2.67 | 12.1 → 16.2 | 30.3 → 32.4 | 69.7 → 70.3 | 3.94 |
| ResNet18 | 33 → 38 | 2.35 → 2.47 | 18.2 → 23.7 | 45.5 → 47.4 | 63.6 → 65.8 | 3.27 |
| Line Strip | 4 → 15 | 2.00 → 1.51 | 50.0 → 40.0 | 50.0 → 66.7 | 75.0 → 93.3 | 1.34 |
| Pose | 19 → 34 | 1.19 → 1.82 | 47.4 → 38.2 | 84.2 → 64.7 | 94.7 → 82.4 | 2.62 |

| Method | Crossings / 76 | MAE (frames) | Worst error (frames) |
|---|---:|---:|---:|
| Original Box | 15 → 49 | 3.44 → 14.67 | 6.00 → 255.17 |
| Track-Based | 43 → 75 | 1.67 → 11.13 | 6.00 → 255.17 |
| Direction Shift | 47 → 76 | 1.80 → 3.11 | 4.28 → 76.69 |
| Ridge | 15 → 18 | 2.00 → 2.16 | 4.24 → 4.24 |
| Logistic | 71 → 75 | 2.84 → 6.53 | 7.31 → 273.14 |
| ResNet18 | 71 → 76 | 2.64 → 6.23 | 12.81 → 271.52 |
| Line Strip | 20 → 31 | 1.67 → 2.67 | 8.15 → 9.91 |
| Pose | 53 → 68 | 2.12 → 6.36 | 10.42 → 263.22 |

## What new image evidence contributes

The restricted control starts with each development model’s original hits. It can project a model-specific contact offset from the other gate, without reading new pixels. The full experiment adds the display trajectory replay, independent sampling and fresh image scores. This control was calculated after the diagnostic run using the frozen estimator. Historical Baxter inference may include supplemental detector support that was disabled in the development replay.

| Development method | Original speeds | No new pixels | Full replay | No new pixels MAE | Full MAE |
|---|---:|---:|---:|---:|---:|
| Ridge | 25 | 92 | 123 | 0.88 | 0.95 |
| Logistic | 87 | 122 | 123 | 1.02 | 1.06 |
| ResNet18 | 91 | 121 | 122 | 0.94 | 0.96 |
| Line Strip | 41 | 96 | 122 | 0.87 | 0.99 |
| Pose | 53 | 106 | 123 | 0.79 | 0.75 |

## What each method estimates

| Method | Independent recovery | Remaining limits |
|---|---|---|
| Original Box | Bottom center of adjacent measured boxes, with reviewed box corrections and supported fallback positions. | Requires an actual detector anchor. Purely manual tracks cannot establish this detector control. Adjacent speeds are sensitive to box jitter. |
| Track-Based | Intersect the displayed bottom-center trajectory with the line and fit local velocity at its ends. | Clipped or lingering boxes can move the bottom center away from the physical tire. |
| Direction Shift | Its own front proxy shifts 40% of box width along the heading. Fit from reliable interior positions in either time direction. | Requires movement. An incorrect endpoint or heading can bias an entire projection. |
| Ridge | For missing hits only, evaluate the frozen image residual model around an unshifted bottom-center prior without a speed input. | The deployed model learned residuals around the original Direction Shift prior. The new prior and manual tracks are a distribution change. With no fresh pixels and no prior Ridge hit, there is no evidence for a Ridge correction. |
| Logistic | Find an upward 0.5 transition in its crop probabilities or extrapolate a rising local trend. | Flat or reversed scores cannot establish a transition. |
| ResNet18 | Same time-series procedure using only its own neural crop probabilities. | Occlusion, edge crops and nearly flat scores can shift or erase the crossing. |
| Line Strip | Score the fixed strip around the original timing line in a rider-specific time window. | The classifier sees the line region. Other traffic can generate spurious transitions. Absent scores and no independent gate hit leave no rider-specific prediction. |
| Pose | Intersect its own predicted tire points with the gate using signed distance. | A missing or ambiguous tire prevents a point observation. Single low-score points can be noisy. |

### Evidence and safeguards

The unmodified baselines come from the paired live-model replay on development clips. Existing published results remain separate. The intermediate shared arm merges eligible inferred, interpolated and manually corrected boxes. Original Box remains the raw control at that stage. The final arm fills missing shared-arm hits. Some shared hits differ from the original baseline. No enhanced Direction Shift times or speeds enter any other method. The deployed baselines retain their historical dependencies, including Direction Shift sampling windows and the Ridge prior.

For new image windows, projected unshifted box positions select up to 49 real frames per line. Boxes can extend beyond the image. Only crops are clipped to real pixels. Missing image predictions may use that same model’s own opposite-gate crossing to infer a contact offset in box widths and project it on the motion path. This is model-specific trajectory transfer. It does not establish an independent visual observation at the second gate.

The experimental code checks recording bounds, forward travel order, elapsed time and a 60 mph ceiling on new pairs. The new non-Direction-Shift fits also require the projected bottom center to be within 1.5 median box widths of the line in its normal direction. This removed physically implausible flat-score projections found during development. The earlier Direction Shift comparator retains its own rules. New estimates default to low confidence outside Direction Shift. Existing predictions are labeled separately. Unrated means a changed shared input without a calibrated confidence score. These labels are for review.

Reference frames and derived reference speeds are used for scoring only. No manual point coordinates enter the motion fit. Human-edited boxes may reflect knowledge of the same clips. Some frozen weights saw development clips during training. These are descriptive results. The Baxter diagnostic uses the recorded pair for each rider. All 38 cache identities matched an earlier schema including track boxes, keys, observations, peer evidence, video hash, clock and gate. The older schema omitted the manual display frame list. The image model artifacts matched. No screenshot selected around a human crossing was used as input.

### Website status

The website already handles box edits and recalculates Track-Based geometry using displayed positions. The deployed inference worker passes saved boxes and keys to eligible models and can reuse archived predictions for eligible uncorrected tracks. Its original Ridge guard still excludes manual or keyed tracks. The uniform display merge across the other methods, new projected windows, model-specific recovery and confidence labels are experimental only. See [atomic_speed.py](../../cyclescope/service/atomic_speed.py), [worker](../../cyclescope/service/speed_method_jobs.py) and [inference](../../reports/cyclescope_research/tire_contact/live_deployment/infer.py).

### Reproduction

From experiments/shared_motion with the CycleScope interpreter, run signals.py, run.py dev, run.py baxter, checks/control.py and checks/report.py. The signal extractor reuses existing per-video files. Use an empty signals directory for new extraction. The development script fingerprints the experiment code and the Baxter runner verifies it. The fingerprint covers code, not all data artifacts. Input videos are checked against their stored SHA-256 before fresh extraction. The two detail CSVs include per-rider sources, tiers, input counts and cache filenames. The two summary CSVs include the intermediate shared-only arm.

## Same-rider speed comparison

Only cyclists with a complete speed in both arms enter the paired MAE. New estimates are scored separately. No complete baseline speed was lost in this study.

| Location | Method | Paired riders | Paired MAE before → after (mph) | Newly covered | New MAE (mph) |
|---|---|---:|---:|---:|---:|
| Total | Original Box | 3 | 0.68 → 0.68 | 96 | 1.02 |
| Total | Track-Based | 13 | 0.78 → 0.78 | 109 | 1.09 |
| Total | Direction Shift | 33 | 0.67 → 0.62 | 90 | 1.06 |
| Total | Ridge | 25 | 0.66 → 0.60 | 98 | 1.04 |
| Total | Logistic | 87 | 0.86 → 0.91 | 36 | 1.43 |
| Total | ResNet18 | 91 | 0.80 → 0.84 | 31 | 1.31 |
| Total | Line Strip | 41 | 0.72 → 0.72 | 81 | 1.13 |
| Total | Pose | 53 | 0.51 → 0.58 | 70 | 0.89 |
| Pleasant Hill Path | Original Box | 0 | — → — | 10 | 0.64 |
| Pleasant Hill Path | Track-Based | 2 | 0.66 → 0.66 | 8 | 0.73 |
| Pleasant Hill Path | Direction Shift | 4 | 0.80 → 0.80 | 6 | 0.45 |
| Pleasant Hill Path | Ridge | 2 | 0.97 → 1.00 | 8 | 0.70 |
| Pleasant Hill Path | Logistic | 8 | 0.84 → 0.85 | 2 | 0.30 |
| Pleasant Hill Path | ResNet18 | 7 | 0.52 → 0.53 | 3 | 0.39 |
| Pleasant Hill Path | Line Strip | 5 | 0.15 → 0.15 | 5 | 0.73 |
| Pleasant Hill Path | Pose | 2 | 0.75 → 0.75 | 8 | 0.22 |
| Rinehart Path | Original Box | 0 | — → — | 67 | 1.17 |
| Rinehart Path | Track-Based | 3 | 0.92 → 0.92 | 82 | 1.15 |
| Rinehart Path | Direction Shift | 16 | 0.74 → 0.74 | 70 | 1.08 |
| Rinehart Path | Ridge | 12 | 0.81 → 0.79 | 74 | 1.03 |
| Rinehart Path | Logistic | 61 | 0.90 → 0.93 | 25 | 1.62 |
| Rinehart Path | ResNet18 | 66 | 0.91 → 0.95 | 19 | 1.33 |
| Rinehart Path | Line Strip | 27 | 0.86 → 0.86 | 58 | 1.21 |
| Rinehart Path | Pose | 38 | 0.48 → 0.59 | 48 | 1.03 |
| West Orange Path | Original Box | 3 | 0.68 → 0.68 | 19 | 0.71 |
| West Orange Path | Track-Based | 8 | 0.76 → 0.76 | 19 | 0.95 |
| West Orange Path | Direction Shift | 13 | 0.55 → 0.40 | 14 | 1.21 |
| West Orange Path | Ridge | 11 | 0.43 → 0.31 | 16 | 1.27 |
| West Orange Path | Logistic | 18 | 0.74 → 0.86 | 9 | 1.15 |
| West Orange Path | ResNet18 | 18 | 0.50 → 0.55 | 9 | 1.58 |
| West Orange Path | Line Strip | 9 | 0.62 → 0.62 | 18 | 0.96 |
| West Orange Path | Pose | 13 | 0.54 → 0.54 | 14 | 0.77 |
| Baxter | Original Box | 5 | 0.66 → 0.66 | 19 | 4.35 |
| Baxter | Track-Based | 6 | 0.57 → 0.57 | 31 | 3.57 |
| Baxter | Direction Shift | 10 | 0.80 → 1.09 | 28 | 0.97 |
| Baxter | Ridge | 6 | 1.26 → 1.26 | 3 | 0.60 |
| Baxter | Logistic | 33 | 2.51 → 2.51 | 4 | 3.94 |
| Baxter | ResNet18 | 33 | 2.35 → 2.35 | 5 | 3.27 |
| Baxter | Line Strip | 4 | 2.00 → 2.00 | 11 | 1.34 |
| Baxter | Pose | 19 | 1.19 → 1.19 | 15 | 2.62 |
