Please investigate and resolve the remaining speed methodology failures rather than simply documenting why they failed.

For example, the Pleasant Hill Review Queue still shows 19 cyclists under Missing second crossing, even though all 19 already have a Current Speed. This suggests that usable crossing information exists but some methodologies are unable to utilize it.

My main concern is that if other methodologies successfully identify both crossing points for the same cyclist, we should investigate why the remaining methodologies cannot recover them from the same video and tracking evidence.

Please address the following:

- **Shared detection data:** Ensure all applicable methodologies have access to the same available bounding boxes, corrected boxes, recovered detections, video frames, and trajectory information.
- **Missing bounding boxes:** If boxes are missing near a crossing, attempt bounded trajectory interpolation, redetection, or another reliable recovery technique rather than immediately returning no prediction.
- **Existing manual crossing marks:** If I have already marked a crossing, make that information available for assisted speed recovery where appropriate. I should not have to repeatedly annotate the same crossing for different methodologies.
- **Crossing recovery:** If another methodology successfully identifies both crossings, use its crossing locations and approximate timing to help the failing methodology locate the relevant video frames and independently recover its prediction.
- **Classifier failures:** Investigate whether incorrect crossing windows, insufficient crops, background interference, or overly restrictive transition rules are causing failures.
- **Ridge Regression:** Improve compatibility with recovered Direction Shift estimates and inferred tracking information.
- **YOLO11n-Pose:** Investigate whether missing tire-contact points can be recovered using nearby frames and reliable trajectory interpolation.

Please investigate all 19 Pleasant Hill cyclists listed in the current Review Queue and apply the findings across Rinehart and West Orange as well.

Also:

1. Identify the remaining five cyclists out of 160 for whom no automatic methodology returned a speed.
2. Determine how many of the 155 cyclists with automatic speeds actually pass reliability checks.
3. Investigate the 100 Line-Strip failures and 67 Ridge Regression failures.
4. Report updated crossing coverage, speed coverage, accuracy, MAE, and remaining failure reasons for all eight methodologies.

My goal is to maximize coverage for each methodology individually, not just obtain one Current Speed per cyclist. I understand that some cyclists may genuinely have no measurable speed, but when other methodologies have successfully identified both crossings, I want every reasonable recovery option investigated before declaring failure.

Do not simply copy another methodology's final speed. Preserve each methodology's distinct calculation approach.

Clearly distinguish original automatic predictions, recovered automatic predictions, and manually assisted predictions. Manual crossing marks must not be used as inputs when independently evaluating automatic accuracy against those same marks.

Preserve the original research baselines, existing annotations, and reserved holdout results. Evaluate improvements using video-grouped development data and report before-and-after results.

I am trying to get 100% coverage for all methods.