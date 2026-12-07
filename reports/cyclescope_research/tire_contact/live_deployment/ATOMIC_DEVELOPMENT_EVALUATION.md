# Atomic speed evaluation on development data

This report uses 124 independent Manual Speed pairs and 250 reference crossings from development videos after the exposure exclusion. Learned-method results reuse saved video-grouped out-of-fold predictions. Track-Based Speed is an unfitted replay on saved tracks, including correction boxes where present. The operational backfill is separate from this evaluation.

| Rank | Method | Speed returned | Within ±2 mph among estimates | Within ±2 mph across all references | Speed MAE / signed bias (mph) | Crossings returned | Frame MAE | Within ±2 frames | No speed |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Before/After Classifier (ResNet18) | 87/124 | 92.0% | 80/124 (64.5%) | 0.94 / +0.45 | 208/250 | 2.52 | 56.7% | 37 |
| 2 | Before/After Classifier (Logistic Regression) | 83/124 | 85.5% | 71/124 (57.3%) | 1.13 / +0.64 | 206/250 | 2.79 | 54.4% | 41 |
| 3 | Ridge Regression Correction | 65/124 | 83.1% | 54/124 (43.5%) | 1.12 / +0.13 | 187/250 | 2.48 | 57.2% | 59 |
| 4 | YOLO11n-Pose | 42/124 | 88.1% | 37/124 (29.8%) | 0.98 / +0.40 | 139/250 | 2.83 | 59.0% | 82 |
| 5 | Direction Shift | 36/124 | 100.0% | 36/124 (29.0%) | 0.53 / -0.46 | 153/250 | 1.51 | 71.9% | 88 |
| 6 | Line-Strip Classifier (Logistic Regression) | 34/124 | 94.1% | 32/124 (25.8%) | 0.82 / +0.27 | 118/250 | 2.81 | 54.2% | 90 |
| 7 | Original Bounding Box | 27/124 | 77.8% | 21/124 (16.9%) | 1.30 / -1.27 | 140/250 | 4.89 | 15.0% | 97 |
| 8 | Track-Based Speed | 4/124 | 100.0% | 4/124 (3.2%) | 0.63 / -0.63 | 96/250 | 4.15 | 13.5% | 120 |

Rank counts riders within ±2 mph across the entire eligible sample, with paired MAE as the tiebreaker. This penalizes missing speeds. It measures useful coverage, not automatic acceptance.

## Workbook comparison by facility

Each entry gives the available benchmark speed mean, the signed difference from that facility’s Excel Validation Speed mean, and the number of method speeds. Workbook observations are facility-level and are not cyclist matches. These means are for the benchmark subset. The website’s all-reviewed table includes additional operational predictions as they become available.

### Pleasant Hill Path · Excel 9.87 mph (n=41)

| Method | Mean mph | Difference from Excel (mph) | n |
| --- | ---: | ---: | ---: |
| Manual Speed | 9.05 | -0.83 | 11 |
| Original Bounding Box | 12.98 | +3.10 | 1 |
| Track-Based Speed | — | — | 0 |
| Direction Shift | 12.01 | +2.14 | 2 |
| Ridge Regression Correction | 9.18 | -0.70 | 6 |
| Before/After Classifier (Logistic Regression) | 10.14 | +0.27 | 8 |
| Before/After Classifier (ResNet18) | 9.57 | -0.30 | 7 |
| Line-Strip Classifier (Logistic Regression) | 7.56 | -2.32 | 2 |
| YOLO11n-Pose | — | — | 0 |

### Rinehart Path · Excel 12.94 mph (n=25)

| Method | Mean mph | Difference from Excel (mph) | n |
| --- | ---: | ---: | ---: |
| Manual Speed | 12.84 | -0.10 | 86 |
| Original Bounding Box | 14.01 | +1.07 | 15 |
| Track-Based Speed | — | — | 0 |
| Direction Shift | 14.07 | +1.13 | 19 |
| Ridge Regression Correction | 13.73 | +0.80 | 37 |
| Before/After Classifier (Logistic Regression) | 13.54 | +0.60 | 52 |
| Before/After Classifier (ResNet18) | 13.26 | +0.32 | 57 |
| Line-Strip Classifier (Logistic Regression) | 12.81 | -0.13 | 24 |
| YOLO11n-Pose | 12.91 | -0.02 | 29 |

### West Orange Path · Excel 10.78 mph (n=25)

| Method | Mean mph | Difference from Excel (mph) | n |
| --- | ---: | ---: | ---: |
| Manual Speed | 10.92 | +0.14 | 27 |
| Original Bounding Box | 9.89 | -0.89 | 11 |
| Track-Based Speed | 9.60 | -1.17 | 4 |
| Direction Shift | 9.27 | -1.51 | 15 |
| Ridge Regression Correction | 11.40 | +0.63 | 22 |
| Before/After Classifier (Logistic Regression) | 12.83 | +2.05 | 23 |
| Before/After Classifier (ResNet18) | 12.15 | +1.37 | 23 |
| Line-Strip Classifier (Logistic Regression) | 9.06 | -1.72 | 8 |
| YOLO11n-Pose | 11.64 | +0.86 | 13 |

## Support, abstentions and runtime

Direction Shift returned 36 valid two-crossing speed proposals, of which 27 passed the frozen automatic acceptance rules. All 36 proposals were within ±2 mph on this sample. The nine rejected proposals remained eligible for human review. This is a difference between proposal coverage and policy acceptance in the same frozen development result.

Track-Based Speed returned 4/99 speeds on tracks without manual correction boxes and 0/25 on tracks with correction boxes. This is descriptive. The two strata differ in track difficulty. The original benchmark exports do not carry full automatic-versus-corrected box provenance for every learned crossing. They have not been relabeled. Current live bundles record their box-source status.

- Track-Based Speed abstentions: 105 · Missing or ambiguous crossing
- Track-Based Speed abstentions: 15 · Add correction boxes or use a track with at least two observed positions.
- Historical methods: no-speed counts appear in the primary table. A saved missing bracket or missing model proposal is distinguishable where a line-level artifact exists. The archived results do not provide an exact per-method reason for every absent pair.

One instrumented CPU run on development video 16f2efafd3, cyclist 12, took 31.04 s for the bundle. These are observed stages rather than averages across the cohort. Shared decoding, model loads, and per-method postprocessing can affect comparisons.

| Stage | Observed time |
| --- | ---: |
| Original Bounding Box geometry | 0.20 ms |
| Track-Based Speed geometry | 0.11 ms |
| Direction Shift geometry | 3.59 ms |
| Direction Shift optional RT-DETR supplement | 30.09 s |
| Ridge Regression Correction | Abstained after Direction Shift changed with redetection |
| Before/After Logistic feature extraction | 3.58 ms |
| ResNet18 model including load | 0.42 s |
| Line-Strip Logistic feature extraction | 5.01 ms |
| YOLO11n-Pose forward and postprocessing | 0.24 s |

All eight methods returned a speed on 2 common riders. This intersection is too small to support a comparative ranking. The primary report retains all eligible riders.

No holdout inference or scoring was run. Existing annotations, saved benchmark records, and frozen holdout artifacts were preserved.
