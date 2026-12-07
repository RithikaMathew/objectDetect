# Speed review and method comparison checkpoint

## Save-time checks and sweep

The original sweep below included motor vehicles. It has been superseded by the [cyclist-only checkpoint](../speed_method_comparison/REPORT.md).

The location-results test fails on the base branch at commit `e23123e` and on the working tree. It expects an empty count object where both versions return a cyclist count of zero. The test was left unchanged.

The Speed tab warns after saving if both manual clicks clearly match the same physical line, if the elapsed time is zero or below 0.10 s, or if the pair or entered speed is outside 3–35 mph. The checks still save the points or override. The physical-line check uses distance to the extended lines, with a 28 px maximum and a 6 px margin over the other line. The elapsed-time check uses saved playback PTS when available and otherwise saved FPS.

[Saved speed review queue](saved_speed_review_queue.csv) covers all 153 videos, 7,202 displayed or entered saved speeds, and 163 currently saved pairs, including retained marks on inactive tracks. No pair triggered the checks. There were 1,374 flagged speeds in 38 videos. One flagged cyclist was Pleasant Hill Path `3b65fdaa22`, track 1, an automatic coarse estimate of 1.71 mph. The other flags were 1,360 cars, 10 motorcycles, and 3 trucks. The 3–35 mph range is a cycling plausibility check, so those vehicle flags should be interpreted by class. The sweep changed no review states and caused no exclusions.

West Orange `a1f55e1b49`, track 4, originally displayed a mixed estimate of 13.7844 mph built from one manual click and one automatic crossing. The original and corrected development rider tables leave its human speed empty. It is absent from all saved development reference-pair exports. During re-review the owner saved two new manual clicks, at frames 16443 and 16486. Their separate current manual speed is 13.7811 mph. The website comparison labels these as current marks that differ from the frozen development reference.

## Step 2 · Development recovery on the 59 missing original crops

The development baseline denominator remains 251 eligible marks. The final authorized holdout report's 70 means 70 eligible crossing marks from 21 videos. Its primary crossing table includes all 70, with 41 proposals. Common-proposal tables are supplementary. Development proposals use three video-grouped outer folds, stratified by site and whether the video had marks. The holdout was neither rerun nor used to select a method.

| Source on the missing stratum | Predicted / 59 | Frame MAE | Within ±2 frames |
| --- | ---: | ---: | ---: |
| Original bounding box | 0/59 | — | — |
| Original direction shift | 1/59 | 11.06 | 0.0% |
| Detected-box trajectory | 39/59 | 6.71 | 17.9% |
| Line-strip classifier (logistic regression, line-region crop) | 17/59 | 3.94 | 47.1% |
| Earlier checkpoint redetection | 2/59 | 3.50 | 50.0% |
| Lower-confidence redetection | 4/59 | 4.02 | 25.0% |
| Tiled redetection | 1/59 | 1.39 | 100.0% |
| Alternative tracker redetection | 3/59 | 2.59 | 33.3% |
| Recovery union | 41/59 | 6.62 | 17.1% |

The union is a descriptive replay using the saved same-fold proposals, with lower-confidence proposals first, then trajectory, then strip. Its 37/54 paired speeds had 3.27 mph MAE when the other crossing could use direction shift. The 54-rider denominator includes riders with at least one missing-crop reference mark. The existing frozen development policy accepted 2 of those 54 riders. The union did not change that policy. Eighteen crossings still route to review with no proposal: 13 Rinehart, four Pleasant Hill, and one West Orange. The trajectory proposals can also require review even when they supply a frame.

The line-strip model uses box-free pixels at the line, with rider identity and a passage window from the existing track. This does not establish trackless rider attribution in crowded strips. The earlier click-seeded redetection diagnostic is not an independent timing result. The redetection rows here replay the saved association results that used track and detector support without selecting a rider by the click.

[Recovery metrics and paired-speed denominators](missing_crop_recovery.csv) · [Per-crossing routing list](missing_crop_cases.csv)

## Step 3 · Website

Open Speed in the video workspace, then choose a rider and method above the player. The registry supplies Manual, Frozen rule-based system, and Original bounding box (development research baseline). Displays include fractional crossing frames and overlays, per-line and speed differences, elapsed time and clock, gate distance and provenance, and reliability reasons. A partial method can display its available crossing without inventing a speed. Where the frozen run stored frames without image coordinates, the interface labels any displayed point as a track-based projection and leaves coordinates unavailable if support is insufficient. Those projections do not change the saved predictions or their scores.

Development uses the saved fold proposals. The holdout can display only the previously recorded frozen automatic output. Manual marks are stored separately. Baxter keeps automatic points withheld and logs the opening of cyclist speed review and manual saves. There are no new Baxter method predictions at this checkpoint, so no reveal is available.

The comparison uses one clock across all displayed complete pairs, preferring playback PTS. When one complete pair lacks PTS, the comparison uses saved FPS for every displayed pair. The existing gate-speed display continues to use saved FPS, including its manual contact speeds.

Hybrid, ensemble, aggregate Analyze comparison, and Baxter evaluation belong to later checkpoints. No new holdout scoring or Baxter evaluation was run.
