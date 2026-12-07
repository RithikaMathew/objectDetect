# Development audit of incomplete speed methods

The evaluation used 124 eligible development Manual Speed pairs and 250 labeled crossings at Pleasant Hill Path, Rinehart Path, and West Orange Path. Learned-model comparisons used video-grouped out-of-fold predictions. The estimator inputs were video crops, track data, gate geometry, and previously saved detector results. Human marks were used for fitting within the training folds and for scoring on validation folds. The previously exposed Pleasant Hill cyclist #12 was a separate troubleshooting case. No holdout was processed.

| Method and comparison | Crossings / 250 | Crossing MAE (frames) | Speeds / 124 | Speed MAE (mph) | Within ±2 mph among returned speeds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original Bounding Box | 140 | 4.89 | 27 | 1.30 | 21/27 |
| Original box plus supplemental detections where an adjacent bracket was recovered | 158 | 4.73 | 42 | 1.28 | 32/42 |
| Archived Ridge Regression Correction | 187 | 2.48 | 65 | 1.12 | 54/65 |
| Archived Ridge plus candidate corrections for redetected priors | 190 | 2.51 | 68 | 1.15 | 56/68 |
| Line-Strip, strict replay on saved crops | 123 | 3.01 | 36 | 0.79 | 34/36 |
| Line-Strip, add monotone fits for previously rejected probability traces | 126 | 3.07 | 36 | 0.79 | 34/36 |

The strict strip replay uses the saved crop folds and exact transition rule. Its 123 crossings differ from the 118 archived website results because the historical publication also applied a crop-support mask and combined historical sources. Compare the two strip replay rows directly. The 36 speeds in the replay do not replace the 34 published historical results.

## Original Bounding Box

The candidate reuses confirmed low-confidence RT-DETR assignments and adds a point only where two adjacent detections uniquely bracket a crossing within the existing window. It uses the bottom center of each box and keeps the original point whenever one already exists. It added 18 crossings and 15 speed pairs. Four additional speed pairs were outside ±2 mph. Rinehart and Pleasant Hill gained coverage, and West Orange gained three pairs while MAE rose from 0.92 to 1.05 mph. The saved experimental cues are shown for review separately from the Original Bounding Box output. They do not change its historical baseline, speed, or accuracy metrics.

For cyclist #12, RT-DETR confirmed 24 supplemental detections near the missing crossing, but none formed a unique adjacent crossing bracket there. The opposite line has an original bracket near frame 72397.16. A strict box speed therefore remains unavailable for this rider.

## Ridge Regression Correction

The live model abstains when its saved Direction Shift prior came from redetection. The candidate was trained using the actual saved frozen priors, the existing crop descriptors and an indicator for redetection. Prior-speed terms were masked consistently in training and validation for this experiment. Ridge was fit to the manual-minus-prior frame residual with alpha 10 on the other video folds. Redetected priors were identified by reproducing the saved supplemental crossing frame from the saved detections.

For the 18 redetected crossings with usable crops, applying the candidate changed crossing MAE from 2.09 to 2.70 frames. Nine speed pairs stayed within ±2 mph and paired speed MAE changed from 0.61 to 0.53 mph. Inserting only new redetected predictions into the archived Ridge result raised speed coverage from 65 to 68 and worsened both crossing and speed MAE on the resulting available sample. The retrained candidate was not deployed. Cyclist #12 remains outside the current live model's required prior domain.

## Line-Strip Classifier

The candidate only relaxed the transition rule for probability traces that began below 0.5 and ended above 0.5. It fit a monotone trace and still required a locally supported threshold crossing. The three extra crossings added zero complete speed pairs and increased frame MAE. Of the remaining rejected traces in this replay, 123 failed the endpoint check. The relaxed rule was not deployed.

For cyclist #12, both 49-frame windows decoded completely and both affine strips were entirely in bounds. Visual inspection confirmed that the strip includes the roadway and other moving objects. Around the later crossing it includes another nearby cyclist; the strip itself has no rider-specific mask. Median start/end probabilities were 0.98/0.55 on physical line 1 and 0.17/0.18 on physical line 2. Re-centering around the redetected Direction Shift frames did not recover either crossing. Widening to 81 frames recovered no crossing under the strict rule. The relaxed rule proposed frame 72425.29 for physical line 2, about 31 frames after the other methods' crossing near 72394, and still returned no point for physical line 1.

Per-site metrics and the experimental cues are in [atomic_failure_audit.json](atomic_failure_audit.json). The guarded development replay is [audit_atomic_failures.py](audit_atomic_failures.py).
