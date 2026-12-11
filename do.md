The completed holdout results look good. Please preserve them without modifying any model configurations.

I would like to investigate the following:

1. Why did all eight methodologies fail to calculate a speed for the Pleasant Hill holdout cyclist?
2. Why do all methods with available speeds overestimate the Excel mean at Rinehart and underestimate it at West Orange?
3. Verify the physical gate distances and timestamp calculations at both locations.
4. Identify why eight speed-eligible cyclists had no matched detector track.
5. Report both end-to-end coverage and coverage conditional on having a matched detector cyclist.
6. Investigate why supplemental detection takes approximately 26 seconds per cyclist and whether it can be optimized without changing predictions.

Display the completed holdout results separately from the development and historical results on the website. Use Excel as the primary facility-level speed reference and manual annotations for crossing-frame accuracy.

Keep Baxter separate. Do not retrain, tune, or overwrite the frozen holdout results.