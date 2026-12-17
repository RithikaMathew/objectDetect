# Experimental longitudinal homography

**Recommendation** Keep the saved eight methods in production. Projected Track-Based timing merits further development. Baxter Direction Shift remains more accurate without this adjustment. There is no demonstrated speed coverage gain.

[17 predictions per rider](predictions.csv) · [Metrics by site and subset](summary.csv) · [Reasons for unchanged or missing results](diagnostics.csv) · [Frozen study settings](freeze.json)

### Baxter diagnostic

All errors and signed biases are in mph. Each comparison uses the same returned cyclists before and after. Projected counts reflect how often the geometric adjustment was applied. Other cases retain the recovery-only prediction, including absent speeds.

|Method|Speeds / 38|Projected|MAE before → after|Bias before → after|
|---|---:|---:|---:|---:|
|Track-Based|38|7|2.070 → 1.846|−1.998 → −1.756|
|Direction Shift|38|8|0.575 → 0.642|−0.378 → −0.164|
|Pose|34|3|1.463 → 1.458|−1.238 → −1.167|
|Original Box|25|2|2.355 → 2.336|−2.343 → −2.262|
|Ridge|9|1|1.040 → 1.057|−0.999 → −0.921|
|Logistic|37|1|2.363 → 2.365|2.117 → 2.136|
|ResNet18|38|2|2.171 → 2.147|1.729 → 1.770|
|Line Strip|16|1|1.437 → 1.407|−0.301 → −0.225|

Independent H returned 15/38, MAE 1.173, bias +1.080. Direction Shift on the same 15 averaged 0.662 absolute error. Twelve riders lacked enough unclipped positions in the assumed quadrilateral, six failed duration and five failed continuous sample count. Nine accepted tracks had fewer than two directly measured positions and relied on tracker output (MAE 1.434 versus 0.782 for the other six). Treat this split as exploratory. Baxter used archived image model predictions, saved trajectories and timestamps. No new video inference was performed. There were six 25-foot and 32 48-foot references. Site geometry and prior diagnostic results were known before this experiment. Baxter is a diagnostic sample, not the sealed research holdout.

### Development and reliability

124 speed references from Pleasant Hill, Rinehart and West Orange. The three candidate screens require all of distance, duration and count. The middle screen retained 15 more development riders than the strict screen with nearly identical average error. These results compare different subsets.

|Minimum feet|Seconds|Positions|Accepted|MAE|
|---:|---:|---:|---:|---:|
|8|0.4|8|63|0.694|
|12|0.6|12|52|0.621|
|20|1.0|20|37|0.620|

On 22 development trajectories passing all four shortened-window checks, the first 25%, 50%, 75% and full continuous samples yielded MAEs of 1.250, 0.545, 0.433 and 0.477. This diagnostic used a looser 5 ft, 0.25 s and six-position minimum so short windows could be inspected. This is a fraction of observations and does not guarantee fixed distance or constant speed. It is not a separate validation set.

### Measurement and limits

* The four yellow-line endpoints define a projective quadrilateral for each gate. Assume a flat rectangular strip with normalized width and the saved longitudinal distance. No surveyed check distance, proven right angles or lens calibration is available. A perfect fit at the corners is automatic. Reject if any single endpoint coordinate perturbed by ±2 pixels changes the longitudinal velocity by more than 5%. This test cannot detect systematic scale or endpoint selection errors.
* Use the bottom center of measured boxes and keys, supplemented by saved tracking boxes supported by the trajectory. Exclude display-only interpolation, clipped boxes and positions outside the quadrilateral. Use the longest continuous run with gaps at most 0.25 s. Estimate the median signed velocity over pairs spanning at least a third of that run, using playback timestamps. Reject excessive residuals, half-window velocity differences above 25% and speeds outside 2–40 mph. These are exploratory screens, not calibrated confidence probabilities.
* Independent H uses that physical slope alone. The chosen timing pair is fixed by the study cohort. No manual crossing time or reference speed enters the fit. The visible-interval speed may differ from the manual gate average during acceleration.
* The eight H columns are **postprocessing experiments**. Use the method's existing crossing frames as anchors. Leave direct hits alone. Adjust a recovered hit toward the other anchor plus projected gate travel time. For two recovered hits, use fitted gate intersections for geometry methods or preserve the method's own midpoint for learned methods. Average a recovered time and its constraint equally. Reject adjustments over 0.30 s or outside the permitted extension. Original Box uses detector positions and Direction Shift uses the directional 40% width offset. Pose, Ridge and image classifiers use their own timed hits with a shared box-motion constraint. No raw pose keypoint reprojection or classifier retraining was attempted. No other method's predicted speed is substituted.
* The comparison reads recovery-only snapshots alongside available job state. References are the saved research annotations, including historical tracks. Live edits can change the input paths. The full location view includes historical IDs, while filtered views require matching active tracks. The data are descriptive and evidence of improvement is weak where only one or two riders changed.

### Reproduction

Run `python experiments/projective/study.py dev` or `python experiments/projective/study.py baxter` with the CycleScope virtual environment for a read-only recalculation. Baxter checks the study code and development input digest against the freeze. Exact replay requires unchanged trajectory, camera and timestamp inputs. Save mode uses exclusive file creation. The dashboard reads the saved JSON artifacts and never applies them to Current Speed. The paired subset in summary.csv includes both returned predictions for each method. The homography accepted subset filters by the independent screen, and projected filters to the method's actual intervention. Bias is predicted minus manual. Within-tolerance proportions use returned speeds except within2_all, which uses all references in the subset.
