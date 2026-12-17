# Homography evidence audit

This separate replay reproduced all 162 frozen independent H decisions and speeds. Manual crossing speeds were used only to score finished predictions. The website keeps the frozen experiment separate from this recovery analysis.

## Baxter

The original fit dropped tracker positions when display inference occupied the same frame. The audit restores matching saved tracker boxes, gives manual box keys priority and counts each frame once. Detector observations must agree with the active geometry. Tracker positions may carry a fit on their own but remain correlated estimates. Interpolation requires bracketing support within 0.25 s and an independently passing fit without interpolation within 5%. Unverified boxes, stalled motion and projected continuation cannot establish speed.

All three new fits rely entirely on tracker positions within the selected span. Keep them provisional pending inspection of the videos. Coverage increases from 15/38 to 18/38. MAE rises from 1.173 to 1.236 mph and signed bias from +1.080 to +1.102 mph. The original 15 estimates are unchanged. The added riders change the scored population.

D/M/T counts active detector, manual key and tracker positions across the track before screening. I/C counts display interpolation and continuation after resolving overlapping frames. Selected counts positions in the longest eligible span before final checks. See [source counts and detector-only results](baxter_rejections.csv) for archived, unverified and clipped positions.

| Video | ID | D/M/T | I/C | Selected (tracker) | ft | s | Decision | Manual mph |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| 14d0230408 | 4 | 0/1/44 | 0/12 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 25.81 |
| 14d0230408 | 5 | 48/0/0 | 1/5 | 5 (0) | 12.44 | 0.4 | Fewer than 12 continuous positions | 22.29 |
| 14d0230408 | 8 | 0/1/93 | 0/9 | 8 (8) | 2.3 | 0.234 | Fewer than 12 continuous positions | 8.81 |
| 49f2107574 | 2 | 0/1/58 | 0/11 | 46 (46) | 44.58 | 1.502 | Provisional 21.43 mph | 20.87 |
| 49f2107574 | 3 | 0/1/49 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 21.80 |
| 511b1facd3 | 4 | 51/0/0 | 0/2 | 15 (0) | 9.64 | 0.467 | Under 0.60 s | 16.48 |
| a9d0715e40 | 1 | 67/0/0 | 1/5 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 11.88 |
| b0e6214262 | 2 | 0/1/49 | 0/7 | 21 (21) | 21.12 | 0.667 | Provisional 22.30 mph | 22.81 |
| b0e6214262 | 3 | 0/1/45 | 0/0 | 18 (18) | 19.69 | 0.567 | Under 0.60 s | 25.81 |
| ba1184962b | 112 | 0/1/64 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 18.51 |
| ba1184962b | 113 | 0/3/65 | 0/0 | 8 (6) | 11.82 | 0.467 | Fewer than 12 continuous positions | 19.23 |
| c6f7a12238 | 1 | 71/0/0 | 0/5 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 11.61 |
| c842626de9 | 7 | 0/1/238 | 0/0 | 25 (25) | 27.72 | 0.801 | Provisional 24.45 mph | 20.87 |
| c842626de9 | 73 | 0/1/59 | 0/0 | 3 (3) | 1.85 | 0.067 | Fewer than 12 continuous positions | 20.02 |
| eddd194b61 | 2 | 56/0/0 | 0/8 | 2 (0) | 1.05 | 0.033 | Fewer than 3 unclipped positions inside zone | 15.48 |
| fee181df0b | 312 | 0/1/39 | 0/0 | 17 (17) | 19.73 | 0.534 | Under 0.60 s | 28.02 |
| fee181df0b | 313 | 0/1/38 | 0/0 | 13 (13) | 17.52 | 0.4 | Under 0.60 s | 28.02 |
| fee181df0b | 314 | 0/1/52 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 23.35 |
| fee181df0b | 315 | 0/1/38 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 27.25 |
| fee181df0b | 316 | 0/1/40 | 0/0 | 7 (7) | 7.24 | 0.2 | Fewer than 12 continuous positions | 28.02 |
| fee181df0b | 317 | 0/1/41 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 26.51 |
| fee181df0b | 318 | 0/1/40 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 28.02 |
| fee181df0b | 319 | 0/1/41 | 0/0 | 0 (0) | 0.0 | 0.0 | Fewer than 3 unclipped positions inside zone | 27.25 |

Three archived detector-only fits merit review. They are alternative histories of the same track. Mixing them with edited boxes could undo a correction or join different riders. They do not establish additional recoveries.

- 14d0230408 #8 returned 9.04 mph on 68 archived positions. The active track has 0 matching detections.
- 49f2107574 #3 returned 23.67 mph on 28 archived positions. The active track has 0 matching detections.
- b0e6214262 #2 returned 24.16 mph on 24 archived positions. The active track has 0 matching detections.

## Location comparisons

Each method compares its frozen recovery-only result with projection assistance. Independent H compares the original fit with the recovery addendum. All errors are in mph. Positive bias means predicted speed exceeds manual speed on average. Rates use all reference riders at that site and errors use available pairs. Baxter is diagnostic. [Full precision and expanded-only scores](locations.csv).

| Site | Method | Coverage | MAE | Bias |
|---|---|---|---|---|
| Rinehart Path | track_based | 85/86 → 85/86 | 1.097 → 1.055 | -0.455 → -0.391 |
| Rinehart Path | direction_shift | 86/86 → 86/86 | 1.022 → 1.030 | -0.024 → +0.019 |
| Rinehart Path | pose | 86/86 → 86/86 | 0.795 → 0.770 | -0.096 → -0.091 |
| Rinehart Path | original_box | 67/86 → 67/86 | 1.105 → 1.026 | -0.765 → -0.683 |
| Rinehart Path | ridge | 86/86 → 86/86 | 0.988 → 1.007 | -0.254 → -0.226 |
| Rinehart Path | logistic | 86/86 → 86/86 | 1.111 → 1.115 | -0.140 → -0.136 |
| Rinehart Path | resnet18 | 85/86 → 85/86 | 1.005 → 0.997 | +0.134 → +0.143 |
| Rinehart Path | line_strip | 85/86 → 85/86 | 1.101 → 1.001 | +0.542 → +0.442 |
| Rinehart Path | homography | 30/86 → 30/86 | 0.665 → 0.665 | +0.235 → +0.235 |
| West Orange Path | track_based | 27/27 → 27/27 | 0.891 → 0.892 | -0.748 → -0.739 |
| West Orange Path | direction_shift | 27/27 → 27/27 | 0.900 → 0.891 | -0.825 → -0.816 |
| West Orange Path | pose | 27/27 → 27/27 | 0.647 → 0.674 | +0.162 → +0.077 |
| West Orange Path | original_box | 22/27 → 22/27 | 0.703 → 0.710 | -0.547 → -0.540 |
| West Orange Path | ridge | 27/27 → 27/27 | 0.918 → 0.876 | -0.504 → -0.500 |
| West Orange Path | logistic | 27/27 → 27/27 | 0.839 → 0.839 | +0.434 → +0.434 |
| West Orange Path | resnet18 | 27/27 → 27/27 | 0.825 → 0.825 | -0.097 → -0.097 |
| West Orange Path | line_strip | 27/27 → 27/27 | 0.847 → 0.800 | +0.267 → +0.219 |
| West Orange Path | homography | 15/27 → 15/27 | 0.553 → 0.553 | -0.456 → -0.456 |
| Pleasant Hill Path | track_based | 10/11 → 10/11 | 0.715 → 0.708 | -0.715 → -0.662 |
| Pleasant Hill Path | direction_shift | 10/11 → 10/11 | 0.593 → 0.594 | -0.586 → -0.524 |
| Pleasant Hill Path | pose | 10/11 → 10/11 | 0.317 → 0.328 | +0.030 → +0.067 |
| Pleasant Hill Path | original_box | 10/11 → 10/11 | 0.637 → 0.596 | -0.407 → -0.344 |
| Pleasant Hill Path | ridge | 10/11 → 10/11 | 0.742 → 0.649 | -0.349 → -0.245 |
| Pleasant Hill Path | logistic | 10/11 → 10/11 | 0.730 → 0.724 | +0.470 → +0.464 |
| Pleasant Hill Path | resnet18 | 10/11 → 10/11 | 0.484 → 0.462 | +0.047 → +0.025 |
| Pleasant Hill Path | line_strip | 10/11 → 10/11 | 0.440 → 0.440 | -0.306 → -0.306 |
| Pleasant Hill Path | homography | 7/11 → 7/11 | 0.577 → 0.577 | +0.481 → +0.481 |
| Baxter | track_based | 38/38 → 38/38 | 2.070 → 1.846 | -1.998 → -1.756 |
| Baxter | direction_shift | 38/38 → 38/38 | 0.575 → 0.642 | -0.378 → -0.164 |
| Baxter | pose | 34/38 → 34/38 | 1.463 → 1.458 | -1.238 → -1.167 |
| Baxter | original_box | 25/38 → 25/38 | 2.355 → 2.336 | -2.343 → -2.262 |
| Baxter | ridge | 9/38 → 9/38 | 1.040 → 1.057 | -0.999 → -0.921 |
| Baxter | logistic | 37/38 → 37/38 | 2.363 → 2.365 | +2.117 → +2.136 |
| Baxter | resnet18 | 38/38 → 38/38 | 2.171 → 2.147 | +1.729 → +1.770 |
| Baxter | line_strip | 16/38 → 16/38 | 1.437 → 1.407 | -0.301 → -0.225 |
| Baxter | homography | 15/38 → 18/38 | 1.173 → 1.236 | +1.080 → +1.102 |

## Geometry and limitations

Top and bottom endpoints of the first line map to (0,0) and (0,1), those of the second to (1,0) and (1,1). Multiply the first coordinate by the saved distance in feet. Fit the median pairwise slope of that longitudinal coordinate against timestamps and convert ft/s to mph. The unknown width prevents a calibrated lateral component. The rectangle assumes a planar surface and aligned equal-width stripes. Endpoint stability cannot verify that assumption or the physical distance.

The frozen fit requires 12 positions, 12 ft, 0.60 s, gaps at most 0.25 s, 2–40 mph, limited residuals, half-track slopes within 25% and speed sensitivity at most 5% under two-pixel endpoint perturbations. The viewer shows the screened span even for failed fits. Baxter geometry is displayed on a labeled camera still when the original clip is unavailable. It cannot verify rider identity, occlusion or tracker drift.

