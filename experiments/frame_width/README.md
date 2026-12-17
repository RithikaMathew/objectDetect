# Frame-edge homography

## Recommendations

- **Retain for comparison** with Track-Based and Original Bounding Box. Both improved speed MAE at every site. Line-Strip improved at three sites and tied at Pleasant Hill. Check timing separately before using speed improvements as evidence of more accurate crossings.
- **Keep Pose experimental.** Baxter improved by 0.280 mph, Rinehart by 0.013 mph. Pleasant Hill and West Orange worsened. The three development sites combined improved by just 0.002 mph.
- **Minimal benefit** for Ridge, Logistic and ResNet18. Ridge improved at three sites but worsened at Baxter, where it returned only nine speeds. Logistic changed five speeds and ResNet18 changed seven. Keep defaults unchanged.
- **Exclude from Direction Shift by default.** Only West Orange improved. Of 161 matched riders, 22 improved and 30 worsened.
- **Retain independent H as a diagnostic.** Coverage increased from 67 to 123. Across 65 common cyclists the MAE fell from 0.763 to 0.733 mph. On development alone it rose from 0.640 to 0.661. Rinehart worsened and Pleasant Hill lost a fit. Do not infer superiority over higher-coverage methods from separate samples.

## Protocol

The fixed study replay uses original measured and tracker-supported positions, unchanged timing lines, timestamps and motion checks. Projection is restricted to the two longitudinal gates and valid unclipped positions in the image. The lateral cutoff is removed. There is no extension past either timing line. The plane assumption becomes less certain farther from the four reference points. A longer retained trajectory can fail motion checks that a shorter one passed.

No H means the recovery-only baseline. Only weak crossings are eligible for assistance. The archived original research baseline is also in [summary.csv](summary.csv). Independent H estimates longitudinal speed directly. Its diagnostic crossings are fitted line intersections within 0.30 seconds of the fitted time span and within the clip.

All 162 riders have complete reference speeds. Baxter is diagnostic and uses archived image predictions. Development pools the other three sites. No holdout videos, fitting or parameter selection were used. Original-width outputs were checked for exact equality before extending each split. Run run.py in a fresh copy with the same inputs, then score.py. The replay refuses to overwrite saved predictions.

## Results

Coverage counts speeds. Error columns give MAE in mph. Matched columns compare the same riders within each row across all applicable settings, using original H as the reference for independent H. Better and worse count changes in absolute speed error. Unchanged riders are omitted from those two counts. Bias is predicted minus manual in mph. Timing is matched crossing MAE in frames for the same lines. See [individual results](riders.csv) and [all metrics](summary.csv) for coverage and errors by configuration.

### Combined

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 160 → 160 of 162 | 1.269 | 1.194 | 1.059 | 160 | 1.269 → 1.059 | 54 / 24 | -0.610 | 4.596 → 4.492 |
| Direction Shift | 161 → 161 of 162 | 0.870 | 0.888 | 0.903 | 161 | 0.870 → 0.903 | 22 / 30 | -0.125 | 2.435 → 2.509 |
| YOLO11n-Pose | 157 → 157 of 162 | 0.884 | 0.874 | 0.821 | 157 | 0.884 → 0.821 | 17 / 16 | -0.210 | 2.590 → 2.544 |
| Original Bounding Box | 124 → 124 of 162 | 1.248 | 1.200 | 1.132 | 124 | 1.248 → 1.132 | 35 / 8 | -0.882 | 4.718 → 4.758 |
| Ridge Regression Correction | 132 → 132 of 162 | 0.959 | 0.956 | 0.938 | 132 | 0.959 → 0.938 | 25 / 18 | -0.257 | 3.486 → 3.397 |
| Before/After Classifier (Logistic Regression) | 160 → 160 of 162 | 1.331 | 1.333 | 1.320 | 160 | 1.331 → 1.320 | 3 / 2 | 0.537 | 2.930 → 2.908 |
| Before/After Classifier (ResNet18) | 160 → 160 of 162 | 1.219 | 1.208 | 1.204 | 160 | 1.219 → 1.204 | 6 / 1 | 0.495 | 2.938 → 2.909 |
| Line-Strip Classifier (Logistic Regression) | 138 → 138 of 162 | 1.043 | 0.968 | 0.936 | 138 | 1.043 → 0.936 | 29 / 13 | 0.307 | 2.897 → 2.854 |
| Independent H | 67 → 123 of 162 | — | 0.745 | 0.736 | 65 | 0.763 → 0.733 | 8 / 7 | 0.322 | 3.476 → 3.479 |

### Development

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 122 → 122 of 124 | 1.020 | 0.991 | 0.951 | 122 | 1.020 → 0.951 | 33 / 24 | -0.400 | 4.959 → 5.030 |
| Direction Shift | 123 → 123 of 124 | 0.960 | 0.964 | 0.974 | 123 | 0.960 → 0.974 | 15 / 20 | -0.171 | 2.620 → 2.602 |
| YOLO11n-Pose | 123 → 123 of 124 | 0.724 | 0.713 | 0.722 | 123 | 0.724 → 0.722 | 8 / 15 | -0.022 | 2.600 → 2.612 |
| Original Bounding Box | 99 → 99 of 124 | 0.968 | 0.913 | 0.827 | 99 | 0.968 → 0.827 | 33 / 8 | -0.534 | 4.720 → 4.787 |
| Ridge Regression Correction | 123 → 123 of 124 | 0.953 | 0.949 | 0.929 | 123 | 0.953 → 0.929 | 25 / 17 | -0.209 | 3.583 → 3.493 |
| Before/After Classifier (Logistic Regression) | 123 → 123 of 124 | 1.020 | 1.023 | 1.006 | 123 | 1.020 → 1.006 | 3 / 1 | 0.056 | 2.911 → 2.888 |
| Before/After Classifier (ResNet18) | 122 → 122 of 124 | 0.922 | 0.915 | 0.908 | 122 | 0.922 → 0.908 | 4 / 0 | 0.091 | 2.985 → 2.975 |
| Line-Strip Classifier (Logistic Regression) | 122 → 122 of 124 | 0.991 | 0.911 | 0.913 | 122 | 0.991 → 0.913 | 21 / 13 | 0.339 | 2.897 → 2.909 |
| Independent H | 52 → 90 of 124 | — | 0.621 | 0.730 | 50 | 0.640 → 0.661 | 2 / 5 | 0.203 | 3.783 → 3.788 |

### Baxter

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 38 → 38 of 38 | 2.070 | 1.846 | 1.404 | 38 | 2.070 → 1.404 | 21 / 0 | -1.283 | 3.429 → 2.765 |
| Direction Shift | 38 → 38 of 38 | 0.575 | 0.642 | 0.673 | 38 | 0.575 → 0.673 | 7 / 10 | 0.027 | 1.834 → 2.206 |
| YOLO11n-Pose | 34 → 34 of 38 | 1.463 | 1.458 | 1.183 | 34 | 1.463 → 1.183 | 9 / 1 | -0.892 | 2.553 → 2.298 |
| Original Bounding Box | 25 → 25 of 38 | 2.355 | 2.336 | 2.337 | 25 | 2.355 → 2.337 | 2 / 0 | -2.261 | 4.711 → 4.642 |
| Ridge Regression Correction | 9 → 9 of 38 | 1.040 | 1.057 | 1.060 | 9 | 1.040 → 1.060 | 0 / 1 | -0.918 | 2.158 → 2.083 |
| Before/After Classifier (Logistic Regression) | 37 → 37 of 38 | 2.363 | 2.365 | 2.365 | 37 | 2.363 → 2.365 | 0 / 1 | 2.137 | 2.995 → 2.976 |
| Before/After Classifier (ResNet18) | 38 → 38 of 38 | 2.171 | 2.147 | 2.155 | 38 | 2.171 → 2.155 | 2 / 1 | 1.793 | 2.786 → 2.696 |
| Line-Strip Classifier (Logistic Regression) | 16 → 16 of 38 | 1.437 | 1.407 | 1.115 | 16 | 1.437 → 1.115 | 8 / 0 | 0.066 | 2.899 → 2.438 |
| Independent H | 15 → 33 of 38 | — | 1.173 | 0.753 | 15 | 1.173 → 0.971 | 6 / 2 | 0.648 | 2.231 → 2.231 |

### Pleasant Hill Path

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 10 → 10 of 11 | 0.715 | 0.708 | 0.707 | 10 | 0.715 → 0.707 | 2 / 0 | -0.663 | 5.995 → 6.044 |
| Direction Shift | 10 → 10 of 11 | 0.593 | 0.594 | 0.603 | 10 | 0.593 → 0.603 | 1 / 1 | -0.534 | 2.824 → 2.846 |
| YOLO11n-Pose | 10 → 10 of 11 | 0.317 | 0.328 | 0.328 | 10 | 0.317 → 0.328 | 0 / 2 | 0.067 | 3.460 → 3.358 |
| Original Bounding Box | 10 → 10 of 11 | 0.637 | 0.596 | 0.595 | 10 | 0.637 → 0.595 | 2 / 0 | -0.345 | 5.951 → 5.864 |
| Ridge Regression Correction | 10 → 10 of 11 | 0.742 | 0.649 | 0.649 | 10 | 0.742 → 0.649 | 1 / 1 | -0.245 | 3.982 → 3.708 |
| Before/After Classifier (Logistic Regression) | 10 → 10 of 11 | 0.730 | 0.724 | 0.730 | 10 | 0.730 → 0.730 | 0 / 0 | 0.470 | 4.112 → 4.112 |
| Before/After Classifier (ResNet18) | 10 → 10 of 11 | 0.484 | 0.462 | 0.479 | 10 | 0.484 → 0.479 | 1 / 0 | 0.042 | 2.986 → 2.973 |
| Line-Strip Classifier (Logistic Regression) | 10 → 10 of 11 | 0.440 | 0.440 | 0.440 | 10 | 0.440 → 0.440 | 0 / 0 | -0.306 | 4.179 → 4.179 |
| Independent H | 7 → 6 of 11 | — | 0.577 | 0.652 | 6 | 0.655 → 0.652 | 1 / 0 | 0.539 | 4.303 → 4.302 |

### Rinehart Path

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 85 → 85 of 86 | 1.097 | 1.055 | 1.003 | 85 | 1.097 → 1.003 | 28 / 22 | -0.266 | 4.623 → 4.758 |
| Direction Shift | 86 → 86 of 86 | 1.022 | 1.030 | 1.046 | 86 | 1.022 → 1.046 | 11 / 19 | 0.068 | 2.252 → 2.254 |
| YOLO11n-Pose | 86 → 86 of 86 | 0.795 | 0.770 | 0.782 | 86 | 0.795 → 0.782 | 7 / 10 | -0.063 | 2.248 → 2.259 |
| Original Bounding Box | 67 → 67 of 86 | 1.105 | 1.026 | 0.907 | 67 | 1.105 → 0.907 | 28 / 6 | -0.566 | 4.584 → 4.736 |
| Ridge Regression Correction | 86 → 86 of 86 | 0.988 | 1.007 | 0.980 | 86 | 0.988 → 0.980 | 19 / 16 | -0.116 | 3.383 → 3.301 |
| Before/After Classifier (Logistic Regression) | 86 → 86 of 86 | 1.111 | 1.115 | 1.090 | 86 | 1.111 → 1.090 | 3 / 1 | -0.110 | 2.768 → 2.736 |
| Before/After Classifier (ResNet18) | 85 → 85 of 86 | 1.005 | 0.997 | 0.985 | 85 | 1.005 → 0.985 | 3 / 0 | 0.156 | 2.624 → 2.611 |
| Line-Strip Classifier (Logistic Regression) | 85 → 85 of 86 | 1.101 | 1.001 | 1.004 | 85 | 1.101 → 1.004 | 17 / 13 | 0.452 | 2.585 → 2.587 |
| Independent H | 30 → 67 of 86 | — | 0.665 | 0.786 | 29 | 0.682 → 0.724 | 0 / 4 | 0.338 | 3.526 → 3.536 |

### West Orange Path

|Method|Coverage, reference → edge|No H|Original H|Edge|Matched n|Matched MAE|Better / worse|Edge bias|Matched timing|
|---|---|---|---|---|---|---|---|---|---|
| Track-Based Speed | 27 → 27 of 27 | 0.891 | 0.892 | 0.879 | 27 | 0.891 → 0.879 | 3 / 2 | -0.726 | 5.635 → 5.509 |
| Direction Shift | 27 → 27 of 27 | 0.900 | 0.891 | 0.881 | 27 | 0.900 → 0.881 | 3 / 0 | -0.800 | 3.717 → 3.621 |
| YOLO11n-Pose | 27 → 27 of 27 | 0.647 | 0.674 | 0.674 | 27 | 0.647 → 0.674 | 1 / 3 | 0.077 | 3.404 → 3.461 |
| Original Bounding Box | 22 → 22 of 27 | 0.703 | 0.710 | 0.691 | 22 | 0.703 → 0.691 | 3 / 2 | -0.521 | 4.575 → 4.450 |
| Ridge Regression Correction | 27 → 27 of 27 | 0.918 | 0.876 | 0.868 | 27 | 0.918 → 0.868 | 5 / 0 | -0.493 | 4.073 → 4.024 |
| Before/After Classifier (Logistic Regression) | 27 → 27 of 27 | 0.839 | 0.839 | 0.839 | 27 | 0.839 → 0.839 | 0 / 0 | 0.434 | 2.921 → 2.921 |
| Before/After Classifier (ResNet18) | 27 → 27 of 27 | 0.825 | 0.825 | 0.825 | 27 | 0.825 → 0.825 | 0 / 0 | -0.097 | 4.122 → 4.122 |
| Line-Strip Classifier (Logistic Regression) | 27 → 27 of 27 | 0.847 | 0.800 | 0.800 | 27 | 0.847 → 0.800 | 4 / 0 | 0.219 | 3.403 → 3.451 |
| Independent H | 15 → 17 of 27 | — | 0.553 | 0.536 | 15 | 0.553 → 0.543 | 1 / 1 | -0.450 | 4.120 → 4.116 |
