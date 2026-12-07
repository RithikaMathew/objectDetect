# Development-only ResNet18 crossing comparison

The holdout remained sealed. The earlier resolution check reduced all crops to fixed 12×12 grayscale and Sobel descriptors. It does not test full-resolution input. This experiment feeds all RGB pixels plus a signed line-distance channel at the stated resolution.

The ImageNet-pretrained ResNet18 receives a zero-initialized fourth convolution channel and a new one-logit head. All layers are fine-tuned with AdamW. Augmentation mirrors all four channels together and varies RGB brightness and contrast. Inner early stopping uses class-balanced log loss on whole training videos removed from fitting, with at most 12 epochs and patience 3. The outer video folds, before/after labels, ±2-frame exclusion, median-filtered crossing extraction and abstention criteria match classifier_a.

Each CNN comparison pools each seed over all three outer folds. Intervals bootstrap videos and sample a seed for CNNs. Predicted counts for CNNs are seed averages. As in the earlier resolution check, edge distance is measured from the human mark to the nearest image border for scoring. A speed pair is near-edge if either crossing is under 48 px, and otherwise goes in the farther stratum.
This is a timing comparison on the existing rider crops and candidate windows. Predicting crossings from an untrimmed video would additionally require localizing candidate riders and windows.

## Full-data comparison

### All

| Model | Predicted / eligible | Coverage [95% CI] | Frame MAE [95% CI] | Within ±2 frames [95% CI] | Speed pairs / reference | Speed MAE mph [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 207/251 | 82.5% [79.1%, 85.9%] | 2.79 [2.35, 3.23] | 54.1% [47.3%, 60.8%] | 83/124 | 1.13 [0.88, 1.41] |
| direction_shift | 188/251 | 74.9% [70.1%, 79.6%] | 2.58 [2.11, 3.08] | 59.6% [53.4%, 66.1%] | 65/124 | 1.73 [0.94, 2.90] |
| hybrid | 220/251 | 87.6% [84.0%, 91.0%] | 2.57 [2.28, 2.83] | 54.1% [47.7%, 60.9%] | 95/124 | 1.08 [0.83, 1.38] |
| ResNet18 96 px | 201/251 | 80.1% [75.7%, 84.5%] | 2.87 [2.15, 4.08] | 53.7% [38.9%, 66.1%] | 78.7/124 | 1.26 [0.81, 2.95] |
| ResNet18 128 px | 208.7/251 | 83.1% [78.8%, 87.6%] | 2.39 [2.04, 2.76] | 59.9% [52.1%, 68.1%] | 85.3/124 | 0.97 [0.76, 1.21] |

### Under 48 px

| Model | Predicted / eligible | Coverage [95% CI] | Frame MAE [95% CI] | Within ±2 frames [95% CI] | Speed pairs / reference | Speed MAE mph [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 35/69 | 50.7% [39.7%, 60.9%] | 4.31 [2.95, 5.56] | 34.3% [19.2%, 50.7%] | 35/69 | 0.96 [0.72, 1.28] |
| direction_shift | 23/69 | 33.3% [23.4%, 43.0%] | 7.35 [5.23, 10.12] | 13.0% [0.0%, 29.5%] | 21/69 | 3.09 [1.27, 7.40] |
| hybrid | 44/69 | 63.8% [52.9%, 75.0%] | 4.22 [3.29, 5.26] | 36.4% [24.4%, 50.0%] | 44/69 | 1.27 [0.83, 1.89] |
| ResNet18 96 px | 37.7/69 | 54.6% [40.6%, 66.7%] | 4.32 [2.96, 5.83] | 40.7% [23.3%, 61.0%] | 36.7/69 | 1.49 [0.71, 5.16] |
| ResNet18 128 px | 40.3/69 | 58.5% [47.7%, 70.3%] | 4.10 [3.11, 5.29] | 41.3% [25.9%, 58.5%] | 40/69 | 1.03 [0.79, 1.36] |

### 48 px or more

| Model | Predicted / eligible | Coverage [95% CI] | Frame MAE [95% CI] | Within ±2 frames [95% CI] | Speed pairs / reference | Speed MAE mph [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 172/182 | 94.5% [91.3%, 97.8%] | 2.48 [2.04, 2.98] | 58.1% [50.9%, 65.4%] | 48/55 | 1.25 [0.89, 1.65] |
| direction_shift | 165/182 | 90.7% [86.8%, 94.9%] | 1.91 [1.45, 2.40] | 66.1% [59.1%, 73.6%] | 44/55 | 1.08 [0.63, 1.78] |
| hybrid | 176/182 | 96.7% [93.9%, 99.4%] | 2.16 [1.80, 2.51] | 58.5% [50.3%, 66.7%] | 51/55 | 0.91 [0.66, 1.18] |
| ResNet18 96 px | 163.3/182 | 89.7% [83.7%, 95.2%] | 2.54 [1.72, 3.92] | 56.7% [39.6%, 70.6%] | 42/55 | 1.07 [0.70, 1.53] |
| ResNet18 128 px | 168.3/182 | 92.5% [87.6%, 96.9%] | 1.98 [1.59, 2.43] | 64.4% [56.2%, 72.8%] | 45.3/55 | 0.92 [0.61, 1.32] |

### Common proposals across all methods and seeds (N=153)

| Model | Predicted / eligible | Coverage [95% CI] | Frame MAE [95% CI] | Within ±2 frames [95% CI] | Speed pairs / reference | Speed MAE mph [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classifier_a | 153/153 | 100.0% [100.0%, 100.0%] | 2.30 [1.91, 2.77] | 61.4% [54.6%, 67.6%] | 39/39 | 1.20 [0.92, 1.57] |
| direction_shift | 153/153 | 100.0% [100.0%, 100.0%] | 1.74 [1.48, 2.01] | 66.7% [60.0%, 73.5%] | 39/39 | 0.87 [0.67, 1.07] |
| hybrid | 153/153 | 100.0% [100.0%, 100.0%] | 2.14 [1.80, 2.50] | 60.8% [50.6%, 70.2%] | 39/39 | 0.95 [0.71, 1.18] |
| ResNet18 96 px | 153/153 | 100.0% [100.0%, 100.0%] | 2.44 [1.78, 3.54] | 56.2% [38.9%, 69.3%] | 39/39 | 1.09 [0.79, 1.47] |
| ResNet18 128 px | 153/153 | 100.0% [100.0%, 100.0%] | 1.93 [1.57, 2.34] | 65.6% [56.3%, 73.8%] | 39/39 | 1.03 [0.75, 1.38] |

### Seed variability

| Population | CNN | Frame MAE range (SD) | Within two frames range | Coverage range | Speed MAE range |
| --- | --- | ---: | ---: | ---: | ---: |
| All | ResNet18 96 px | 2.47–3.60 (SD 0.63) | 43.5%–60.9% | 79.7%–80.5% | 1.02–1.71 |
| All | ResNet18 128 px | 2.29–2.51 (SD 0.11) | 56.9%–63.8% | 82.5%–83.7% | 0.93–1.04 |
| Under 48 px | ResNet18 96 px | 3.96–4.49 (SD 0.31) | 36.6%–47.2% | 52.2%–59.4% | 0.90–2.64 |
| Under 48 px | ResNet18 128 px | 3.86–4.35 (SD 0.25) | 37.5%–46.3% | 58.0%–59.4% | 0.95–1.07 |
| 48 px or more | ResNet18 96 px | 2.04–3.37 (SD 0.72) | 45.3%–63.9% | 87.4%–91.2% | 0.95–1.14 |
| 48 px or more | ResNet18 128 px | 1.80–2.14 (SD 0.17) | 61.5%–68.0% | 91.8%–92.9% | 0.81–1.02 |

## Learning curve

The 96 px resolution was fixed for the learning curve before results. The training subsets reuse Gate B2’s 10%, 25%, 50%, 75% and full outer-training video selections, with five subsets below full size and three seeds at full size. The effective training-video counts exclude the inner early-stopping videos and videos without labeled input crops. Bootstrap bands resample outer videos and the frozen subsets or seeds.

The pre-specified rule requires a >15% MAE reduction from 50% to full training, an interval excluding zero, and ≥10% projected gain from doubling to conclude data-limited. Less than 5% improvement with an interval including zero is a plateau. Other outcomes are inconclusive. Click repeatability can contribute to a plateau.

### All

| Outer training fraction | Mean fitted videos / marks / crops | Train MAE | Validation MAE [95% CI] | Within ±2 | Predicted / eligible | Speed MAE [95% CI] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 4.9 / 9.7 / 361 | 1.60 | 5.51 [3.93, 7.74] | 29.6% [13.4%, 43.1%] | 99.2/251 | 4.49 [0.78, 40.50] |
| 25% | 11.7 / 27.4 / 1018 | 1.50 | 3.58 [2.62, 4.82] | 43.1% [29.7%, 55.9%] | 160.4/251 | 1.22 [0.73, 1.92] |
| 50% | 22.9 / 50.8 / 1922 | 1.72 | 2.90 [2.31, 3.74] | 48.5% [36.2%, 61.2%] | 192.2/251 | 1.13 [0.77, 1.58] |
| 75% | 33.9 / 77.7 / 2924 | 1.74 | 2.80 [2.25, 3.43] | 52.7% [40.7%, 62.3%] | 200.6/251 | 1.28 [0.80, 3.32] |
| 100% | 44.3 / 101.7 / 3815 | 1.83 | 2.87 [2.16, 4.07] | 53.7% [39.8%, 65.1%] | 201/251 | 1.26 [0.79, 2.43] |

**Plateau** under the fixed rule. Full-vs-half MAE improvement was 1.0% [-54.0%, 30.4%]. The fitted non-increasing power curve projects 3.6% [0.2%, 23.8%] improvement from doubling effective training videos.

### Under 48 px

| Outer training fraction | Mean fitted videos / marks / crops | Train MAE | Validation MAE [95% CI] | Within ±2 | Predicted / eligible | Speed MAE [95% CI] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 4.9 / 9.7 / 361 | 1.43 | 6.65 [1.63, 19.50] | 42.2% [0.0%, 87.1%] | 9/69 | 7.67 [0.30, 170.04] |
| 25% | 11.7 / 27.4 / 1018 | 2.61 | 5.09 [2.69, 12.87] | 39.4% [10.5%, 65.2%] | 21.8/69 | 0.94 [0.50, 1.87] |
| 50% | 22.9 / 50.8 / 1922 | 2.66 | 3.92 [2.73, 5.19] | 43.0% [23.7%, 65.4%] | 33/69 | 1.00 [0.63, 1.50] |
| 75% | 33.9 / 77.7 / 2924 | 2.59 | 4.14 [2.62, 6.07] | 43.4% [25.0%, 66.3%] | 36.4/69 | 1.54 [0.66, 6.46] |
| 100% | 44.3 / 101.7 / 3815 | 2.94 | 4.32 [3.00, 5.84] | 40.7% [23.7%, 59.2%] | 37.7/69 | 1.49 [0.72, 5.13] |

**Plateau** under the fixed rule. Full-vs-half MAE improvement was -10.2% [-59.8%, 24.6%]. The fitted non-increasing power curve projects 3.2% [0.0%, 26.8%] improvement from doubling effective training videos.

### 48 px or more

| Outer training fraction | Mean fitted videos / marks / crops | Train MAE | Validation MAE [95% CI] | Within ±2 | Predicted / eligible | Speed MAE [95% CI] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 4.9 / 9.7 / 361 | 1.62 | 5.39 [3.86, 7.68] | 28.4% [12.9%, 43.1%] | 90.2/182 | 2.39 [0.53, 6.01] |
| 25% | 11.7 / 27.4 / 1018 | 1.30 | 3.35 [2.42, 4.52] | 43.7% [29.3%, 57.2%] | 138.6/182 | 1.40 [0.70, 2.32] |
| 50% | 22.9 / 50.8 / 1922 | 1.53 | 2.69 [2.05, 3.71] | 49.6% [34.9%, 64.8%] | 159.2/182 | 1.23 [0.76, 1.91] |
| 75% | 33.9 / 77.7 / 2924 | 1.57 | 2.50 [1.92, 3.17] | 54.8% [41.2%, 66.7%] | 164.2/182 | 1.06 [0.72, 1.49] |
| 100% | 44.3 / 101.7 / 3815 | 1.57 | 2.54 [1.77, 3.96] | 56.7% [41.0%, 70.5%] | 163.3/182 | 1.07 [0.70, 1.48] |

**Inconclusive** under the fixed rule. Full-vs-half MAE improvement was 5.6% [-63.6%, 40.7%]. The fitted non-increasing power curve projects 4.3% [0.2%, 26.5%] improvement from doubling effective training videos.

### Detected-box subset

| Outer training fraction | Mean fitted videos / marks / crops | Train MAE | Validation MAE [95% CI] | Within ±2 | Predicted / eligible | Speed MAE [95% CI] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 4.9 / 9.7 / 361 | 1.50 | 5.23 [3.77, 7.79] | 29.9% [11.4%, 46.5%] | 65.6/130 | 1.12 [0.18, 3.95] |
| 25% | 11.7 / 27.4 / 1018 | 1.16 | 3.15 [2.18, 4.26] | 47.0% [29.8%, 65.7%] | 98.2/130 | 0.86 [0.46, 1.48] |
| 50% | 22.9 / 50.8 / 1922 | 1.30 | 2.55 [1.89, 3.61] | 52.4% [37.5%, 67.5%] | 114.8/130 | 0.81 [0.45, 1.28] |
| 75% | 33.9 / 77.7 / 2924 | 1.26 | 2.41 [1.87, 3.07] | 56.2% [40.3%, 68.8%] | 120.2/130 | 0.75 [0.49, 1.04] |
| 100% | 44.3 / 101.7 / 3815 | 1.32 | 2.41 [1.62, 3.71] | 60.3% [45.3%, 74.9%] | 121.7/130 | 0.72 [0.47, 0.99] |

**Inconclusive** under the fixed rule. Full-vs-half MAE improvement was 5.6% [-57.1%, 45.5%]. The fitted non-increasing power curve projects 3.1% [0.2%, 26.8%] improvement from doubling effective training videos.

[Learning curve figure](learning_curve.png) · [Metrics and bootstrap intervals](results.json) · [Slurm allocations](compute_log.txt) · [Frozen run plan](plan.json)

The experiment stops here. No holdout inference or scoring was run.
