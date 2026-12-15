# CycleScope boundary experiment

**Keep the boundary variant experimental.** None of the 98 missing Direction Shift crossings passed the forward exit checks. Of these, 66 lacked terminal clipping, 19 lacked enough reliable boxes, nine had unstable dimensions and four had sparse histories. These are first rejection reasons on individual crossings. They do not establish which tire was visible or whether the missing line was at entry. A forward forecast cannot recover an entry before the first reliable positions.

## Phase 1

The development roster covers 82 clips and 126 riders at Pleasant Hill, Rinehart and West Orange. There are 250 reference crossings and 124 complete speed references. Each cell gives count and mean absolute error on predictions available in that arm. Changes in coverage change the population scored. See results/phase1_summary.csv for matched errors, gains, losses, counts within two units, sites and folds.

| Method | Before crossings, frames | After crossings, frames | Before speeds, mph | After speeds, mph |
|---|---:|---:|---:|---:|
| original_box | 69 / 4.056 | 69 / 4.056 | 3 / 0.683 | 3 / 0.683 |
| track_based | 123 / 3.974 | 141 / 4.228 | 13 / 0.779 | 26 / 0.768 |
| direction_shift | 150 / 1.521 | 152 / 1.463 | 33 / 0.671 | 34 / 0.620 |
| ridge | 117 / 1.480 | 118 / 1.351 | 25 / 0.656 | 25 / 0.549 |
| logistic | 210 / 2.313 | 212 / 2.327 | 87 / 0.859 | 89 / 0.929 |
| resnet18 | 214 / 2.295 | 217 / 2.225 | 91 / 0.798 | 94 / 0.854 |
| line_strip | 137 / 2.746 | 141 / 2.707 | 41 / 0.720 | 43 / 0.746 |
| pose | 160 / 1.606 | 164 / 1.664 | 53 / 0.506 | 55 / 0.480 |

Both arms use frozen live inference with supplemental detection disabled. Before includes existing track data and corrections. After merges display-only geometry with priority for reviewed keys and protected observations. Original Box remains the observation control. Track-Based reads the assisted path. Direction Shift uses the augmented boxes. Logistic, ResNet18, Line Strip and Pose use the shared trajectory for sampling windows or crops. Line Strip still classifies image strips. Ridge retains its compatible Direction Shift prior requirement and excludes keyed and manual tracks. All outputs are research files only. These are descriptive development comparisons because some deployed weights saw development clips during training. Fold summaries are descriptive splits of the same frozen models.

## Phase 2

Each variant retains all Phase 1 Direction Shift hits. All three finished at 152/250 crossings with 1.463 frames MAE and 34/124 speeds with 0.620 mph MAE. No new natural crossing was accepted, so there is no natural forecast MAE. See results/phase2_detail.csv for individual decisions and results/phase2_summary.csv for site and fold splits.

The estimator uses geometry-matched observations and explicit box keys. Inferred positions can support the inherited prediction but cannot independently establish reliable motion. It fits up to 15 unclipped positions over 0.65 seconds, requires at least six, checks size stability, temporal gaps, motion residuals and velocity agreement between halves. The front contact proxy is bottom center plus 40% of typical width along velocity. This remains a geometric approximation.

Dimensions reconstruct the hidden edge from the opposite visible edge and median width or height. Extrapolation projects from the interior fit without clipping coordinates. Combined tries the reconstructed bracket first and projects from the last consistent reconstructed point if needed. It rejects contradictory fragments. Limits include 0.45 seconds, 1.5 widths of travel, half a width beyond gate endpoints, clip duration and a 0.10 second uncertainty heuristic. This heuristic is not a calibrated probability. Each accepted crossing carries its source in variants.json and the detail CSV.

## Simulated exit stress test

We selected exit lines with a full-path Direction Shift prediction and simulated a horizontal image crop at the gate x coordinate evaluated at median box bottom, or half a median width earlier. The simulation uses full-track direction and size for crop placement only. The estimator sees the visible prefix, ending when less than 35% of a box remains. The other crossing stays fixed for speed scoring. This evaluates proxy accuracy under artificial clipping. It does not measure extra coverage over running ordinary Direction Shift on cropped footage. Scenarios overlap.

Each entry gives accepted count and MAE. The paired baseline uses the original full-view prediction on exactly those accepted cases.

| Crop offset in widths | Method | Crossings / eligible | Paired full-view → test MAE in frames | Speeds / eligible | Paired full-view → test MAE in mph |
|---|---|---:|---:|---:|---:|
| 0 | dimensions | 40 / 81 | 0.809 → 1.309 | 7 / 21 | 0.349 → 0.226 | 
| 0 | extrapolation | 42 / 81 | 0.803 → 1.109 | 9 / 21 | 0.395 → 0.229 | 
| 0 | combined | 41 / 81 | 0.793 → 1.297 | 8 / 21 | 0.314 → 0.207 | 
| 0.5 | dimensions | 35 / 83 | 0.887 → 1.498 | 8 / 23 | 0.364 → 0.524 | 
| 0.5 | extrapolation | 44 / 83 | 0.865 → 1.526 | 10 / 23 | 0.348 → 0.580 | 
| 0.5 | combined | 36 / 83 | 0.864 → 1.507 | 8 / 23 | 0.364 → 0.524 | 

Only two accepted combined cases required extrapolation after reconstruction. The rest used reconstructed brackets. The small speed samples and selection by confidence limit conclusions. For example West Orange clip 088a64a5b9 rider 22 had a combined forecast at 9060.80 against frame 9060. Rinehart clip 29c0c05c4e rider 1 had 7559.17 against 7561 with no complete predicted speed.

## Reproduction

From this directory use the CycleScope Python environment. Run phase1.py in a fresh experiment output directory, then score.py phase1, phase2.py, score.py phase2 and stress.py. Run python -m unittest test_boundary for synthetic tests. The bundled phase1 replay refuses to overwrite predictions. To rescore the saved predictions skip phase1.py. The roster is guarded by dev_guard and video hashes. References enter only scoring. Speed uses interpolated playback timestamps or the archived frame rate clock and the configured distance. Every reference speed must reproduce within 0.001 mph.
