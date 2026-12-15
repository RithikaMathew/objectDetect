# Development replay results

Each arrow compares the experimental first pass with the same pass plus independent retry. Each of the eight variants ran on 250 eligible crossings and 124 eligible speed pairs from 82 videos. The counts are proposals, before automatic acceptance. See the [protocol](../README.md) for training, eligibility and timing details.

## Coverage and error

MAE is mean absolute error on returned predictions. The two tolerance columns count successes over the whole eligible set, including missing predictions in the denominator.

| Method | Crossings / 250 | Frame MAE | Within ±2 frames / 250 | Speeds / 124 | Speed MAE (mph) | Within ±2 mph / 124 |
|---|---:|---:|---:|---:|---:|---:|
| original_box | 68 → 140 | 4.07 → 4.41 | 10 → 19 | 3 → 32 | 0.68 → 1.14 | 3 → 26 |
| track_based | 141 → 162 | 4.84 → 4.65 | 23 → 32 | 28 → 45 | 1.29 → 1.32 | 22 → 33 |
| direction_shift | 146 → 163 | 1.55 → 1.81 | 103 → 109 | 31 → 43 | 0.79 → 0.93 | 29 → 38 |
| ridge_direct | 97 → 160 | 2.09 → 2.35 | 54 → 86 | 13 → 46 | 0.63 → 0.75 | 12 → 42 |
| logistic | 192 → 215 | 2.81 → 2.90 | 99 → 107 | 70 → 91 | 1.10 → 1.09 | 58 → 76 |
| line_strip | 114 → 197 | 2.66 → 3.04 | 62 → 104 | 31 → 78 | 0.69 → 2.25 | 31 → 72 |
| pose | 145 → 172 | 2.66 → 2.75 | 90 → 103 | 42 → 58 | 0.75 → 0.72 | 39 → 55 |
| resnet18 | 191 → 216 | 1.98 → 2.24 | 122 → 131 | 69 → 92 | 0.76 → 0.80 | 62 → 84 |

## Reliability of the additions

Existing predictions were preserved. The intervals describe the change in available-sample speed MAE after adding observations. They are 95% video bootstrap intervals, conditional on having results in both arms. Positive changes indicate larger errors.

| Method | New speeds | Within ±2 mph | New speed MAE (mph) | Change in MAE, interval (mph) | Model seconds before → after |
|---|---:|---:|---:|---:|---:|
| original_box | 29 | 23 | 1.19 | [+0.15, +0.89] | 0.017 → 0.036 |
| track_based | 17 | 11 | 1.38 | [-0.22, +0.28] | 0.012 → 0.025 |
| direction_shift | 12 | 9 | 1.32 | [-0.03, +0.37] | 0.033 → 0.055 |
| ridge_direct | 33 | 30 | 0.79 | [-0.16, +0.46] | 0.037 → 0.079 |
| logistic | 21 | 18 | 1.07 | [-0.11, +0.13] | 0.526 → 0.675 |
| line_strip | 47 | 41 | 3.29 | [+0.01, +5.02] | 0.629 → 1.134 |
| pose | 16 | 16 | 0.65 | [-0.14, +0.07] | 20.600 → 31.088 |
| resnet18 | 23 | 22 | 0.92 | [-0.04, +0.11] | 76.747 → 99.970 |

Shared preparation took 13.30 seconds for the first pass and 17.18 additional seconds for expanded evidence. The experiment used precomputed RT-DETR associations. These durations exclude the original detector run, media transfer, training and model loading. Some CPU jobs ran concurrently.

## Facility agreement

Each cell gives the signed difference between the available method mean and the corresponding workbook mean in mph, followed by the sample size. The workbook samples are separate facility observations. A smaller difference can reflect sampling changes.

| Method | Pleasant Hill Path | Rinehart Path | West Orange Path |
|---|---:|---:|---:|
| Workbook mean | 9.87 (41) | 12.94 (25) | 10.78 (25) |
| original_box | — → -1.57 (1) | — → +0.42 (22) | -1.35 (3) → +0.48 (9) |
| track_based | +0.19 (3) → -0.28 (4) | +0.46 (15) → +0.00 (27) | -0.89 (10) → +0.31 (14) |
| direction_shift | +0.18 (4) → +0.18 (4) | +1.69 (16) → +1.13 (25) | -1.08 (11) → -1.51 (14) |
| ridge_direct | +0.38 (4) → -0.48 (5) | -0.44 (6) → -0.64 (29) | -0.21 (3) → -0.53 (12) |
| logistic | +1.05 (7) → +0.56 (8) | +0.69 (47) → +0.38 (63) | +0.77 (16) → +1.13 (20) |
| line_strip | -2.37 (2) → -2.00 (4) | -0.78 (23) → +0.10 (56) | -0.23 (6) → +6.93 (18) |
| pose | -2.28 (2) → -1.21 (3) | -0.30 (28) → -0.22 (41) | -0.45 (12) → -0.25 (14) |
| resnet18 | +0.32 (6) → -0.62 (8) | +1.14 (48) → +0.77 (65) | +0.13 (15) → +0.23 (19) |

## Reasons for unresolved crossings

Each case gets the last rejection from its own retry. The [diagnostics](diagnostics.csv) retain the earlier radii and counts of discarded pose detections.

- **original_box**  75 no bracket, 16 multiple possible brackets, 12 nonadjacent detections, 7 fewer than two boxes
- **track_based**  72 no bracket, 14 multiple possible brackets, 2 fewer than two boxes
- **direction_shift**  79 no bracket, 5 multiple possible brackets, 2 fewer than two boxes, 1 gap exceeds 12 frames
- **ridge_direct**  63 outside box support, 25 median absolute deviation exceeds three frames, 2 fewer than three boxes
- **logistic**  31 no upward threshold crossing, 2 end median does not exceed start median, 2 fewer than five usable samples
- **line_strip**  37 end median does not exceed start median, 10 no upward threshold crossing, 6 multiple supported transitions
- **pose**  33 contact jump exceeds 18 pixels per frame, 33 no upward threshold crossing, 6 multiple supported transitions, 2 all transitions span more than three frames, 2 fewer than five usable samples, 2 end median does not exceed start median
- **resnet18**  22 no upward threshold crossing, 9 end median does not exceed start median, 2 fewer than five usable samples, 1 multiple supported transitions
