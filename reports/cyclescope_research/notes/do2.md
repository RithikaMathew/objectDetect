# Round 3 update (supersedes earlier round 3 prompts)

Read `ROUND3.md` (Gate B0), `RESULTS.md`, `GATE_A.md`, the split manifests and frozen parameters first. Stay on `research/tire-contact-timing`. Do not change app code, saved review states, original snapshots or the split.

## Goal

Find out what limits timing accuracy and automatic acceptance on the existing 323 marks, before collecting new annotations: training data, architecture, training strategy, image resolution, temporal information, or confidence estimation.

## Rules

- **Holdout stays sealed.** No holdout labels, crops, predictions or metrics. Keep the loader guard and log it for every run. A final holdout evaluation is a separate decision for Rithika, after everything is frozen.
- Development only: video-grouped cross-validation inside the 122 development videos, same folds for every experiment. Label every number "development, exploratory".
- Official outcome for a mark with no usable box is **"no proposal, goes to human review"**. Always show the full denominator (251 eligible development marks). Click-based recoveries are labeled side analyses only.
- Never use the click or any crossing label as an input at test time. It may be used only for scoring, or for clearly labeled training and diagnostics.
- Report bootstrap intervals over videos. Convex models are deterministic, so for them measure variability by resampling training videos and bootstrapping validation videos. Use multiple seeds only for neural models.
- Log runs (config, git hash, data hash), use Slurm arrays for sweeps, and write to `reports/cyclescope_research/tire_contact/round3/`.

## What Gate B0 found (for context)

- 59 eligible development marks had no crop: 46 had no supported box near the click, 10 had a box but no crossing anchor, 3 had a gap too long to interpolate. None were manual-keyframe-only, old-ID or decode problems.
- The detector found nothing near the click for 51 of 61 marks it was tried on, and only 9 were recovered by click-guided detection plus local tracking.
- Missing marks lean toward image-right travel and Pleasant Hill. The direction shift answered 1 of 59 of them, so its good results describe the easier marks only.
- Line strip (114/251, 2.70 frames MAE) is complementary to direction shift (150/251, 1.56), not better.

## Task 1: Trajectory model for marks without a box

1. Distribution of the distance in frames from each missing mark to the nearest observed box before and after it, by site and reason.
2. For each track, fit a robust trajectory of box bottom-centre and box size against time using all detected boxes on that track (polynomial order 1 and 2, and/or a Kalman/RTS smoother). Evaluate it at frames without a box, and solve for the line crossing from the fitted path. Use detected boxes only. Record for each mark: both-sided (interpolation) or one-sided (extrapolation), gap length, fit residual, prediction-interval width at the line.
3. Backtest on marks that do have boxes: hide boxes within 5, 10, 20 and 30 frames of the crossing (both-sided and one-sided separately), refit, and report projected-box error (pixels and fraction of box size) and crossing-frame error, with and without the direction shift on the fitted path. Choose polynomial order and gap limits on development folds only. Compare with the existing smooth9 baseline.
4. Apply it to the missing marks within the chosen limits. Run direction_shift, classifier_a, pose_b and line_strip on the fitted trajectory and report predicted/eligible counts, frame MAE and speed error with intervals, and error against gap length. Report union coverage of all methods before and after.
5. Fix the 10 "box available, missing crossing anchor" marks using line geometry and travel direction (no click). Test whether a longer interpolation limit (justified by the backtest) recovers the 3 gap marks.
6. Diagnose the 51 "no detection near click" marks: image position and expected rider size, brightness or time of day, direction, site. Re-run detection at the marked frame with a lower threshold, tiled inference, and other detector checkpoints from earlier comparisons. Say whether small or distant riders, darkness, occlusion or tracker loss explains it.

**Gate B0b:** report and wait.

## Task 2: Hybrid residual model

Use the direction-shifted crossing (from the fitted trajectory where needed) as a prior, and train a model to predict a residual correction on top of it from the crops, box geometry, direction, speed and box size. Compare direction_shift, classifier_a, pose_b, line_strip and the hybrid on all 251 eligible marks (with predicted counts) and on the marks every method predicts. Where no box exists, say how the hybrid falls back.

## Task 3: Agreement-based triage and oracle ceiling

1. Compute disagreement among available predictions (max pairwise gap in frames, standard deviation, number within ±2 frames of the median). Also compute alternative signals: classifier margin and 0.1 to 0.9 transition width, deep-ensemble or test-time-augmentation spread, bracket width, track gaps, trajectory fit residual and interval width.
2. For each signal report AUROC for errors over 2 frames, Spearman correlation with absolute error, and the full risk-coverage curve with its area.
3. **Oracle triage:** coverage if rejecting by the true error. If the oracle ceiling is high but real scores get almost nothing, confidence estimation is the bottleneck. If the ceiling is low, accuracy is.
4. Accept/reject tables at the within_2_frames, within_3_frames and within_1_mph criteria and 70, 80, 90, 95, 99% targets, with at least ten accepted marks. Thresholds from development folds only. Calibration check (reliability diagram, ECE, temperature scaling).

**Gate B1:** report and wait.

## Task 4: Learning curves (is training data the limit?)

1. Methods: classifier_a, pose_b, the hybrid, line_strip. For each outer development fold, train on 10, 25, 50, 75, 100% of that fold's training videos (subsample by video), at least 5 random subsets per size below 100%.
2. Fair budget: equalize gradient steps across sizes, or early-stop on an inner validation split. State which and keep it fixed.
3. Report training and validation error at each size. Plot frame MAE, share within ±2, coverage and speed MAE against training videos, marks and crops, overall and per site, with bootstrap bands. Run it on two populations: (a) all 251 eligible marks with "no proposal" counted, and (b) only marks that have a box, so coverage changes are not mixed with accuracy changes.
4. Fit a saturating curve (error = a + b x n^(-c)) and report the predicted change from doubling the data with an interval.
5. Pre-specified reading (write it in the report before showing plots):
   - **Data-limited:** MAE falls by more than 15% from 50% to 100% of the data, the interval excludes zero, and the fit predicts at least another 10% gain from doubling.
   - **Plateau:** MAE falls by less than 5%, interval includes zero.
   - Otherwise "inconclusive", and say what would settle it.
   - Large train/validation gap suggests variance, overfitting or too little data. Both high and close suggests the model, resolution or available information is the limit.
6. A plateau can also come from click-to-click noise, which has not been measured. Say so and do not conclude "as good as possible".

**Gate B2:** report and wait.

## Task 5: Cheap one-factor diagnostics (only after Gate B2)

- **Architecture:** small CNN vs pretrained ResNet18/EfficientNet-B0/ConvNeXt-tiny, with and without the line-geometry channel; YOLO11n vs s (pretrained).
- **Training strategy:** pretrained vs scratch, augmentation on/off, ignore band of ±2 vs none vs ±4, label smoothing, soft-label or ordinal regression of signed distance to the line, multi-task.
- **Resolution:** crop size 64, 96, 128, 192, 256 and padding factor; error against box size.
- **Temporal information:** single frame vs stacked frames vs a small temporal model over per-frame outputs; threshold at 0.5 vs a monotone fit for sub-frame crossing.
- **Error breakdown:** by site, line, direction, speed, box size, glare or edge cases, track support, annotation type.
- **Rough click-noise proxy (optional):** spread between successive saved positions of the same crossing, reported only as a rough indication.

## Final outputs

`ROUND3.md` updated with: one table of all methods on the same development marks, learning-curve figures, oracle-vs-actual triage figure, the diagnostics table with effect sizes and variability, and a one-page plain-language summary of what limits performance, what is still uncertain, and the cheapest next step. Prepare, but do not run, a frozen configuration and script for one final holdout evaluation, listing exactly which choices are frozen. Wait for Rithika before any holdout access.

# Round 3 addendum (after Gates B0b and B1)

Same rules as `claude_code_round3_update.md`: holdout sealed, development folds only, click never an input at test time, "no usable box" means human review, intervals bootstrap over videos. Continue to Task 4 (learning curves) and Task 5, with the additions below. Stop at Gate B2 as before.

## What Gates B0b and B1 showed

- Fitted trajectories raised official coverage from 189 to 228 of 251 marks, but the recovered marks are much less accurate (direction_shift MAE 6.71 frames, 17.9% within +/-2, on the 59 previously missing marks). Most fits are backward extrapolation from boxes found only after the line (33 of 39), with gaps of roughly 13 to 30 frames.
- 26 of the 51 detector misses were within 24 px of the image edge, and 45 of 51 were image-right travel.
- Hybrid residual: no clear timing gain over direction_shift (-0.09 frames, CI [-0.51, 0.29]); speed gain is borderline (-0.60 mph, CI [-1.52, -0.05]).
- Only 119 of 251 hybrid proposals are within +/-2 frames, so even a perfect ranking accepts at most 125 of 251 (49.8%) at 95% precision. The real signals reach AUROC 0.62 to 0.66 and accept 0 at 95%. So both accuracy and ranking limit acceptance.
- Frame-level probabilities are calibrated (ECE 0.02) but that does not translate into crossing-time confidence.
- The speed criterion is more forgiving: within +/-1 mph at 90% target accepted 26.6% of marks at 87.9% precision.

## Additions

1. **Speed-first triage.** Speed is what the study uses, so define acceptance on rider speed as well as per-crossing frames. Report accept/reject tables for within +/-1, +/-1.5 and +/-2 mph at 70 to 95% targets, using only riders with two automatic crossings. Also report group-level agreement on development data: mean and median speed (automatic or hybrid vs fully human) with bootstrap intervals, and bias against rider speed.
2. **Group-level correction.** Simulate a prediction-powered-style estimate on development data: review a random sample of k riders (k from 10 to 100), estimate the mean automatic-minus-human speed error from that sample, correct the automatic mean for the rest, and report the corrected estimate's error and interval width against k. Compare random review with uncertainty-ranked review.
3. **Combined uncertainty score.** Fit a small model (logistic regression or gradient boosting, nested video-grouped CV) combining the existing signals (classifier margin, agreement measures, track gap, support type, gap length, trajectory interval, distance to image edge) to predict error over 2 frames and over 1 mph. Report AUROC, AURC and accepted coverage next to the best single signal and the oracle.
4. **Image-edge geometry.** For each site, line and travel direction, report the distance from each timing line to the nearest image edge, how many riders are partly clipped when crossing, and how error and missing-box rate change with distance to the edge. Say whether the misses are a camera-geometry limit.
5. **Low-confidence review queue.** For marks with only fitted support, report how many fall into a separate queue and the expected error by gap length, so a reviewer can be shown the right ones. Note whether pre-filling reviewer clicks with a suggestion could anchor them. Do not pre-fill anything in the app.
6. **Click-noise proxy.** Using the audit history, report the spread between successive saved positions of the same crossing, as a rough indicator of how consistent the marks are. Report it as a rough lower bound only. State what share of the remaining error could plausibly come from click noise.
7. In the learning curves, report both population (a) all 251 eligible marks with "no proposal" counted and (b) marks with a detected box. Add the speed-within-1-mph accept coverage as a learning-curve outcome next to frame MAE.

## Final report additions

Update `ROUND3.md` with these results and a plain-language page: what limits performance (accuracy vs ranking vs visibility vs edge geometry vs data), what the best honest operating point is, and the cheapest next step. Still prepare, but do not run, the frozen configuration for one final holdout evaluation.

# Round 3 final steps (after Gate B2)

Same rules as before: holdout sealed, development folds only, click never an input at test time, "no usable box" means human review, bootstrap intervals over videos. Do not run the final holdout evaluation. Stop at Gate C.

## Where we are

All four methods plateau on the learning curves (50% to 100% of training data changes validation MAE by 0 to 4%, intervals include zero). Train and validation errors are both high and close (about 1.6 to 2.6 vs 2.6 to 2.9 frames), so extra data of the same kind is unlikely to be the main fix. Timing error roughly doubles near the image edge (hybrid MAE 3.94 frames within 24 px of an edge vs 2.05 at 96 px or more). Rinehart's line 1 is only 8 px from the image edge. The automatic group mean speed is close to the human mean (bias 0.19 mph, CI [-0.13, 0.59]). The best speed policy accepted 64 of 95 riders at a 90% target and +/-2 mph tolerance. Click-to-click noise is still unmeasured (one revision in the audit history).

## 1. Click-noise measurement (optional, needs Rithika, about 30 to 40 minutes)

Prepare a standalone re-marking tool (a small script or HTML page, not the app) with 30 development crossings, stratified by site and by line-to-edge distance (include some within 48 px of the edge), shuffled, with no model suggestions and no earlier marks shown. It should record frame and point per crossing, and the reviewer re-marks them blind, ideally a few days after the original marking. Then report the mean and median absolute frame difference, SD, share within +/-1 and +/-2 frames, and the corresponding speed difference for riders with both crossings re-marked. Compare the models' error with this repeat-click difference. Say clearly what share of the remaining model error could be click noise. If Rithika does not do this, state in the report that the noise floor is unmeasured.

## 2. Lean one-factor diagnostics (development only)

Skip the architecture and training-strategy sweeps unless the first two show a gain.
- Crop size and padding (for example 96, 128, 192, 256) for classifier_a and the hybrid.
- Temporal stacking (t-1, t, t+1, or a small window) versus a single frame.
Stratify every result by line-to-edge or click-to-edge distance (under 48 px vs 48 px or more) and compare with direction_shift. Report seed or resample variability. Stop and say so if no change beats that variability.

## 3. Choose one final candidate system

Compare, on development folds at +/-2 mph and a 90% target: (a) direction_shift plus the best simple triage signal (track_gap) and (b) hybrid plus the combined score. Report coverage over all 124 reference riders (not only the 95 with two crossings), precision with interval, and the mean, median and 85th percentile speed against the human values. Pre-specify the operating point and route marks within 48 px of an image edge, and fitted-only marks, to manual review. Recommend one system with a plain explanation. Note that a simpler system that is nearly as good is preferable.

## 4. Group-level speed statement

Report mean and median speed (automatic or hybrid vs human) with a random-sample reviewer correction and interval at several review sizes. Do not use the uncertainty-ranked sample for inference. Say that the corrected interval adds a defensible uncertainty statement even when the uncorrected mean is already close.

## 5. Freeze

Save the frozen artifacts (models, thresholds, configuration, hashes, the chosen system and operating point) and update `final_evaluation_design.json`. List exactly which tables will be reported after the single holdout evaluation. Do not run it. Wait for Rithika's authorization.

**Gate C:** report items 1 to 5 and stop.