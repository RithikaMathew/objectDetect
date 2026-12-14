# Tire-contact timing results — first pilot

The follow-up is available in [Round 2 results](round2/RESULTS.md) and its [plain-language summary](round2/SUMMARY.md).

The development comparison selected **`classifier_a`**. The policy calibrated for 95% within ±2 frames would have skipped **0 of 70 held-out clicks**. Click savings are simulated. Review time was unavailable.

## Labels and split

Assigned line IDs by distance to the saved timing-line coordinates. This reassigned 71 of 323 stored line IDs. Preserved both distances and the original IDs. Excluded 2 marks in a track with two marks assigned to the same line. At the marked frames, 203 boxes existed, 18 were interpolated and 38 were extrapolated using nearby observations. 64 estimates lacked adequate support.

Grouped the 153 reviewed videos by site and mark availability before splitting. 122 videos went to development and 31 to the holdout. 21 held-out videos contributed 70 eligible marks. The pixel models had crops for 20 held-out marks and 85 development marks. Only locally available review video frames contributed pixel crops. The box baselines also used saved tracks from remote-backed videos.

The baseline uses the reviewed track box bottom center and interpolates the signed distance across zero. The smoother applies a local quadratic to contiguous observations. Model A classifies before and after using a padded crop, its gradients and the timing-line geometry. Model B is an 8-epoch YOLO11n Pose pilot trained from scratch with one visible keypoint per marked crop (49 training and 31 validation crops in fold 0, trained on `cpu`). Its held-out inference uses the prespecified fold-0 weights. Both pixel pipelines interpolate when a supported transition exists. Pose prediction abstains on multiple candidate detections, low keypoint confidence, unsupported brackets, repeated up-crossings and abrupt jumps. This does not directly verify front versus rear wheel identity.

The original-snapshot audit recovered four automatic speed pairs with two saved human marks. That audit is separate from the reviewed-box comparison below.

HiPerGator accepted the same pose pilot as Slurm job 54287234 under account and QoS `xilei.zhao`. The job was queued when these results were produced. The reported fold weights came from the completed local CPU pilot.

## Held-out crossing error

| Method | Predictions / eligible | Bias (frames) | MAE (frames) | Median absolute (frames) | ±1 | ±2 | ±3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 40/70 | 5.30 | 5.30 | 4.75 | 7.5% | 10.0% | 35.0% |
| smooth3 | 40/70 | 5.30 | 5.30 | 4.75 | 7.5% | 10.0% | 35.0% |
| smooth5 | 40/70 | 5.27 | 5.27 | 4.76 | 7.5% | 10.0% | 35.0% |
| smooth9 | 41/70 | 5.14 | 5.14 | 4.73 | 7.3% | 12.2% | 34.1% |
| classifier_a | 19/70 | 2.50 | 2.99 | 1.63 | 26.3% | 52.6% | 68.4% |
| pose_b | 0/70 | — | — | — | — | — | — |

Rates use predicted crossings as the denominator. Positive bias means the estimate was later than the click.

### Same pixel-eligible marks

| Method | Predictions / eligible | Bias (frames) | MAE (frames) | Median absolute (frames) | ±1 | ±2 | ±3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| smooth9 | 14/20 | 6.30 | 6.30 | 4.75 | 0.0% | 7.1% | 21.4% |
| classifier_a | 19/20 | 2.50 | 2.99 | 1.63 | 26.3% | 52.6% | 68.4% |
| pose_b | 0/20 | — | — | — | — | — | — |

Per-site and per-line metrics are in [heldout_results.json](heldout_results.json). The [crossing CSV](heldout_crossings.csv) gives the prediction for each method and mark.

## Review triage

| Development target | Accepted and within ±2 | Accepted and outside ±2 | Rejected and within ±2 | Rejected and outside ±2 | No prediction | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 90% | 0 | 0 | 10 | 9 | 51 | 0.0% |
| 95% | 0 | 0 | 10 | 9 | 51 | 0.0% |
| 99% | 0 | 0 | 10 | 9 | 51 | 0.0% |

No threshold reached the 95% development target with at least ten accepted marks. The 95% policy therefore sends every crossing to review. Its hybrid speed exactly reproduces the manual reference by construction.

## Held-out rider speed

Speed uses the saved physical gate distance divided by the absolute timestamp difference between two crossings. Sub-frame timestamps are interpolated from adjacent PTS. Both points use the same clock basis. Pixels locate the crossing. The distance in feet comes from the gate calibration.

| Method | Matched riders | MAE (mph) | Median absolute (mph) | Bias (mph) | RMSE (mph) | ±1 mph | ±2 mph |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| box | 8 | 1.76 | 1.98 | -1.76 | 1.91 | 12.5% | 50.0% |
| smooth3 | 8 | 1.76 | 1.98 | -1.76 | 1.91 | 12.5% | 50.0% |
| smooth5 | 8 | 1.74 | 1.99 | -1.74 | 1.90 | 12.5% | 50.0% |
| smooth9 | 9 | 1.63 | 1.89 | -1.63 | 1.81 | 22.2% | 55.6% |
| classifier_a | 6 | 0.38 | 0.36 | 0.24 | 0.44 | 100.0% | 100.0% |
| pose_b | 0 | — | — | — | — | — | — |
| Hybrid 95% policy | 34 | 0.00 | 0.00 | 0.00 | 0.00 | 100.0% | 100.0% |

Per-site rider metrics and video-bootstrap intervals for the selected method are in the results JSON. See the [rider speed plots](rider_speed_validation.png), [error histogram](frame_error_histogram.png) and [risk–coverage curve](risk_coverage.png).

## Workbook speed distributions

| Site | Workbook N / mean / median | Manual N / mean / median | Automatic N / mean / median | Hybrid N / mean / median |
| --- | --- | --- | --- | --- | --- |
| Pleasant Hill Path | 41 / 9.87 / 8.97 | 1 / 21.29 / 21.29 | 0 / — / — | 1 / 21.29 / 21.29 |
| Rinehart Path | 25 / 12.94 / 13.55 | 28 / 14.44 / 14.44 | 2 / 13.38 / 13.38 | 28 / 14.44 / 14.44 |
| West Orange Path | 25 / 10.78 / 9.55 | 5 / 8.61 / 8.23 | 4 / 8.50 / 8.06 | 5 / 8.61 / 8.23 |

The workbook speed records lack recording windows. The [distribution plot](excel_speed_distributions.png) compares sites descriptively. A time-matched confidence interval and equivalence test require the workbook recording windows.

## Scope

The test measures agreement with one reviewer across held-out videos from the same three camera sites. Candidate timing starts from reviewed tracks and is conditional on an annotated crossing. The experiment does not measure missed riders or false crossing alerts on unmarked tracks. Rithika later confirmed that she marked crossings independently without seeing automatic predictions. Repeat annotation and independently measured physical speeds were unavailable. Results measure agreement with the saved marks and cannot establish accuracy relative to physical ground truth or a human noise floor.
