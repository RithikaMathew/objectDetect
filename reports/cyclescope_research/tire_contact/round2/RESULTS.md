# Tire-contact timing — round 2 results

The development folds selected **classifier_a**. The 95% review target would accept **0 of 70 final holdout marks**.

## Physical line IDs and coverage

Line 1 is the left physical stripe and Line 2 is the right. The calibrated vertical span defines left and right. Each click goes to the nearest stripe by perpendicular pixel distance, subject to a 28 px distance limit and a 6 px separation margin. Crossing order is the order of the saved frame indices within the track. The original stored IDs, clicks and frames remain in the research records and the app.

The coordinate rule assigned all 323 marks and changed 96 stored IDs under the left/right convention. Pleasant Hill’s two saved geometry line names were ordered right-to-left, so the final physical IDs differ from the Gate A geometry labels there. One track has two clicks on the same stripe. Its two marks are the entire [line review queue](line_review_queue.csv). A visual audit is optional for unambiguous line identity. Visual review can still help judge tire contact in glare or at an image edge.

Crop coverage rose from 105 to 253 marks after reading existing HiPerGator playback clips. A crop at the exact click frame exists for 243 marks. The 20-frame alignment sample had no discrepancy greater than half a frame. No playback clip was re-encoded or transferred. See [Gate A](GATE_A.md) for the site table and audit sheets.

## Exploratory development

The scratch pose pilot produced zero detections at confidence ≥0.05 across 3,705 development crops. No candidates reached keypoint confidence, bracket or jump filtering. [Pilot diagnostics](pilot_diagnostics.json)

HiPerGator job 54289037 fine-tuned the pretrained YOLO11n Pose checkpoint for 60 epochs in each of three video-grouped folds. The transfer model learns one front-tire keypoint. The final pose checkpoint refits on development labels only. The before/after classifier refit used 7,214 development crops after excluding frames within ±2 of each click. Model selection used capped absolute frame error with a 24-frame penalty for a missing proposal. All thresholds and model choices were frozen using development videos. [Ultralytics YOLO11](https://docs.ultralytics.com/models/yolo11)

Out-of-fold pose motion within ±3 frames tracked the box’s direction and displacement in 147 cases. Motion differed from the tracked box in 24 cases. 21 lacked supported points on both sides. This check uses tracked motion as a proxy. It cannot establish the identity of the front tire off the marked frame.

A small [optional extra-label sheet](pose_extra_labels.jpg) and [coordinate template](pose_extra_labels.csv) cover selected development tracks with doubtful motion. Those proposed labels did not enter this experiment.

### All eligible development marks

| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 141/251 | 4.85 | 4.89 [4.32, 5.51] | 14.9% | 27 | 1.30 [0.99, 1.63] |
| smooth9 | 152/251 | 5.13 | 5.17 [4.59, 5.78] | 13.8% | 33 | 1.16 [0.88, 1.46] |
| global_shift | 141/251 | 0.03 | 2.44 [2.03, 2.89] | 59.6% | 27 | 1.30 [0.99, 1.63] |
| site_shift | 141/251 | 0.21 | 2.54 [2.08, 3.05] | 56.7% | 27 | 1.30 [0.99, 1.63] |
| direction_shift | 150/251 | -0.25 | 1.56 [1.29, 1.82] | 70.0% | 32 | 0.78 [0.52, 1.05] |
| classifier_a | 179/251 | 1.11 | 2.27 [1.94, 2.66] | 58.7% | 57 | 0.83 [0.59, 1.10] |
| pose_b | 126/251 | 1.36 | 2.60 [2.04, 3.28] | 60.3% | 32 | 0.84 [0.51, 1.32] |

### Development marks predicted by every method (N=90)

| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 90/90 | 4.54 | 4.58 [4.12, 5.03] | 14.4% | 12 | 1.29 [0.83, 1.88] |
| smooth9 | 90/90 | 4.54 | 4.58 [4.13, 5.02] | 14.4% | 12 | 1.30 [0.83, 1.91] |
| global_shift | 90/90 | -0.29 | 1.99 [1.64, 2.33] | 62.2% | 12 | 1.29 [0.83, 1.88] |
| site_shift | 90/90 | -0.17 | 2.10 [1.73, 2.49] | 58.9% | 12 | 1.29 [0.83, 1.88] |
| direction_shift | 90/90 | -0.52 | 1.37 [1.04, 1.76] | 74.4% | 12 | 0.56 [0.36, 0.82] |
| classifier_a | 90/90 | 0.95 | 1.96 [1.55, 2.55] | 66.7% | 12 | 0.74 [0.43, 1.14] |
| pose_b | 90/90 | 1.27 | 2.41 [1.78, 3.22] | 62.2% | 12 | 1.11 [0.42, 2.25] |

## Final holdout

Holdout videos retained their original split assignment. The pilot evaluated them once and this round evaluated them once more. Confidence intervals bootstrap whole videos. Rider counts vary with the availability of both predicted crossings.

### All eligible holdout marks

| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 40/70 | 5.30 | 5.30 [4.13, 6.41] | 10.0% | 8 | 1.76 [1.21, 2.31] |
| smooth9 | 41/70 | 5.14 | 5.14 [4.02, 6.22] | 12.2% | 9 | 1.63 [1.10, 2.18] |
| global_shift | 40/70 | 0.45 | 2.69 [2.20, 3.33] | 45.0% | 8 | 1.76 [1.21, 2.31] |
| site_shift | 40/70 | 0.68 | 2.70 [2.20, 3.29] | 47.5% | 8 | 1.76 [1.21, 2.31] |
| direction_shift | 39/70 | -0.39 | 1.52 [1.17, 1.89] | 71.8% | 8 | 1.06 [0.43, 1.57] |
| classifier_a | 58/70 | 1.04 | 2.41 [1.69, 3.47] | 62.1% | 22 | 0.87 [0.62, 1.13] |
| pose_b | 48/70 | 1.08 | 2.16 [1.58, 2.77] | 60.4% | 16 | 0.75 [0.38, 1.14] |

### Same pixel-eligible holdout marks (N=61)

| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 40/61 | 5.30 | 5.30 [4.13, 6.41] | 10.0% | 8 | 1.76 [1.21, 2.31] |
| smooth9 | 41/61 | 5.14 | 5.14 [4.02, 6.22] | 12.2% | 9 | 1.63 [1.10, 2.18] |
| global_shift | 40/61 | 0.45 | 2.69 [2.20, 3.33] | 45.0% | 8 | 1.76 [1.21, 2.31] |
| site_shift | 40/61 | 0.68 | 2.70 [2.20, 3.29] | 47.5% | 8 | 1.76 [1.21, 2.31] |
| direction_shift | 39/61 | -0.39 | 1.52 [1.17, 1.89] | 71.8% | 8 | 1.06 [0.43, 1.57] |
| classifier_a | 58/61 | 1.04 | 2.41 [1.69, 3.47] | 62.1% | 22 | 0.87 [0.62, 1.13] |
| pose_b | 48/61 | 1.08 | 2.16 [1.58, 2.77] | 60.4% | 16 | 0.75 [0.38, 1.14] |

### Holdout marks predicted by every method (N=29)

| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 29/29 | 5.40 | 5.40 [4.20, 6.38] | 3.4% | 4 | 1.23 [0.38, 2.12] |
| smooth9 | 29/29 | 5.35 | 5.35 [4.16, 6.34] | 3.4% | 4 | 1.22 [0.38, 2.18] |
| global_shift | 29/29 | 0.55 | 2.35 [1.71, 2.86] | 51.7% | 4 | 1.23 [0.38, 2.12] |
| site_shift | 29/29 | 0.71 | 2.43 [1.77, 2.99] | 55.2% | 4 | 1.23 [0.38, 2.12] |
| direction_shift | 29/29 | 0.01 | 1.36 [1.00, 1.77] | 75.9% | 4 | 0.72 [0.12, 1.99] |
| classifier_a | 29/29 | 1.12 | 1.39 [1.01, 1.76] | 72.4% | 4 | 0.37 [0.06, 0.65] |
| pose_b | 29/29 | 1.11 | 1.92 [1.33, 2.57] | 69.0% | 4 | 0.45 [0.17, 0.85] |

Full speed metrics include median absolute error, bias, RMSE and agreement within ±1 and ±2 mph. See [final metrics by site and line](final_results.json), [per-crossing predictions](final_crossings.csv), and [rider pairs](final_rider_pairs.csv). Speed comes from the saved distance in feet divided by elapsed PTS between crossings.

## Review triage

| Correctness criterion | Development target | Dev accepted | Final accepted correct | Final accepted wrong | Final rejected correct | Final rejected wrong | Final no proposal | Final coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| within_2_frames | 70% | — | 0 | 0 | 36 | 22 | 12 | 0.0% |
| within_2_frames | 80% | — | 0 | 0 | 36 | 22 | 12 | 0.0% |
| within_2_frames | 90% | — | 0 | 0 | 36 | 22 | 12 | 0.0% |
| within_2_frames | 95% | — | 0 | 0 | 36 | 22 | 12 | 0.0% |
| within_2_frames | 99% | — | 0 | 0 | 36 | 22 | 12 | 0.0% |
| within_3_frames | 70% | 179 | 42 | 16 | 0 | 0 | 12 | 82.9% |
| within_3_frames | 80% | 126 | 29 | 9 | 13 | 7 | 12 | 54.3% |
| within_3_frames | 90% | — | 0 | 0 | 42 | 16 | 12 | 0.0% |
| within_3_frames | 95% | — | 0 | 0 | 42 | 16 | 12 | 0.0% |
| within_3_frames | 99% | — | 0 | 0 | 42 | 16 | 12 | 0.0% |
| within_1_mph | 70% | 57 | 16 | 6 | 0 | 0 | 12 | 64.7% |
| within_1_mph | 80% | — | 0 | 0 | 16 | 6 | 12 | 0.0% |
| within_1_mph | 90% | — | 0 | 0 | 16 | 6 | 12 | 0.0% |
| within_1_mph | 95% | — | 0 | 0 | 16 | 6 | 12 | 0.0% |
| within_1_mph | 99% | — | 0 | 0 | 16 | 6 | 12 | 0.0% |

The speed criterion accepts a rider only when both crossings pass the threshold. Threshold selection required at least ten accepted development marks or rider pairs, depending on criterion. A dash indicates that no threshold qualified.

For the ±2-frame criterion, the most precise development threshold with at least ten accepted marks reached 64.4% precision at 40.2% coverage (101/251).

Hybrid speed at the 95% frame target is **not applicable**. No paired rider speed used an accepted automatic crossing.

[Frame histograms](frame_error_histogram.png) · [Speed scatter, Bland–Altman and error versus speed](rider_speed_validation.png) · [Risk versus coverage](risk_coverage.png) · [Workbook distributions](excel_speed_distributions.png)

## Limits

Rithika confirmed that she marked crossings independently without seeing automatic predictions. There was one reviewer and no measurement of repeat marking variability or independent physical speed. The model comparison concerns annotated crossings and reviewed tracks at the same three camera sites. It cannot establish end-to-end rider recall, speed accuracy against physical ground truth, or transfer to an unseen camera. The workbook has no recording windows, so its speed distributions are descriptive and no time-matched equivalence test was possible.
