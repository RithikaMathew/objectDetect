# Independent homography · 39 rejected cyclists

**Recommendation.** Use full evidence and strict segment selection as the primary experimental result. Show shorter fits separately for review. Preserve the frozen study. Improvements on the matched sample do not establish accuracy on difficult newly recovered cyclists.

The original study returned 123 of 162 speeds. The same predictions were reproduced to within 0.0000001 mph. Every method here uses the same full-width strip between the two longitudinal gates. The speed reference is used only for scoring. Development covers three paths. Baxter is diagnostic. These are exploratory comparisons without a formal equivalence test. No reserved test videos entered extraction.

## Why the original fit failed

The first failing check was fewer than 12 continuous samples for 12 cyclists, excessive residual for 9, duration below 0.60 seconds for 8, displacement below 12 feet for 5, fewer than three unclipped positions within the gates for 3, fewer than three input positions for 1, and excessive half-to-half velocity variation for 1. Failure counts are mutually exclusive. Fixing one failure may expose another.

All 14 explicit manual keyframes among the missing cyclists were present in the frozen input. That input admitted tracker boxes only when they coincided with a support frame and were absent from the display estimate map. A saved tracker frame could therefore disappear even when its motion was usable. The replay also omitted display interpolation. Restoring verified detector and tracker evidence recovered four missing riders. Adding supported interpolation to the longest-segment fit recovered ten in total but lost three previously accepted riders. Segment search recovered all three.

### Why the two previous reports differed

- **Pleasant Hill 54b848d73d #26.** The rectangle returned 6.830 mph against 6.722 manual. Widening the strip expanded the selected segment from 50 samples over 2.20 seconds to 65 over 2.87 seconds. Its 90th percentile absolute distance residual rose above the 1.20 ft cap to 1.422 ft. The strict full-evidence search returned 6.801 mph. Rinehart ca55ae466b #3 also went from an accepted rectangle fit to a failed 1.316 ft residual. The wider area can change the fitted motion even when it adds valid positions.
- **Baxter.** The earlier 36/38 used the Evidence Audit trajectory. The 33/38 replay used frozen support. With the same width and original reliability tests, restoring tracker evidence reproduces the three extra speeds. For 14d0230408 #4 the selected sample grows from 8 to 35, for 49f2107574 #2 from 14 to 46, and for c842626de9 #7 from 11 to 42 after removing 188 stalled positions. The other two failures were unstable fits. Searching supported windows recovered them, but ba1184962b #113 returned 23.40 versus 19.23 mph. Flag this short-window estimate for review.

## Experiments

Coverage counts returned speeds. MAE uses all returned speeds in mph. Matched values use the intersection with the frozen full-width baseline for that row. New MAE uses only the original missing cyclists recovered by that variant. Comparisons are pooled by rider. See [all predictions](all.csv), [39 failures](missing.csv) and [summary](summary.csv).

- **edge** is the frozen replay. **audit** is the earlier saved Evidence Audit edge-strip result. **window_only** and **threshold_only** change only segment selection or minimum support on the frozen path.
- **anchors** uses explicit human corrections first, then verified detector observations aligned to recorded box geometry within two pixels, then saved tracker samples. Counts are unique frames after precedence. No tracker or detector was retrained or rerun. Raw coasts without observation or tracker support and unbounded predicted continuations are excluded. Terminal boundary stalls are screened by the existing stagnant-motion guard. Manual keyframes are protected from stall removal.
- **complete** also uses bracketed display and manual-path interpolation. Endpoints must be at most 0.50 seconds apart, with overlapping boxes beyond 0.25 seconds. Use saved geometry within 15% of the interpolated width (10 px minimum scale), otherwise interpolate by timestamp. No gap filling at removed stalls. Frames touching the one-pixel image margin, malformed boxes and positions beyond the two gates are screened. Split time gaps above 0.25 seconds or nonincreasing timestamps. Sample up to 90 points per fit. Interpolated fits need at least half the minimum sample count in anchors (minimum four), spanning 70% of the fit, with anchor velocity within 10%.
- **segments** tries the longest continuous interval first, then other intervals and their first, middle and last 85%, 70% and 55% windows, longest first. First valid window wins. Strict requirements are 12 samples, 0.60 s, 12 ft, speed 2–40 mph, P90 residual at most the smaller of 1.2 ft and 8% displacement, half-slope deviation at most 25%, and speed change at most 5% under two-pixel calibration perturbations.
- **smooth** tests a three-sample median on detrended residuals, keeping manual points fixed and limiting speed change to 5%. **short** uses 8 positions, 0.4 s and 8 ft. **loose** uses 6 positions, 0.3 s and 6 ft, 1.5 times the residual cap and 40% half-slope deviation. All retain direction-independent speed bounds and endpoint sensitivity.
- **tiered** takes strict segments first, then short, then loose. The last two tiers are review candidates. **recovery** and **review** preserve every original returned speed, filling gaps only through short and loose respectively, including the smoothing trial. All variants remain isolated.

### Combined

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|123/162|0.736|123|0.736 → 0.736|0|—|
|audit|126/162|0.749|122|0.737 → 0.734|4|1.202|
|window_only|131/162|0.763|123|0.736 → 0.736|8|1.183|
|threshold_only|134/162|0.779|123|0.736 → 0.736|11|1.263|
|anchors|127/162|0.736|123|0.736 → 0.721|4|1.202|
|complete|130/162|0.677|120|0.708 → 0.685|10|0.584|
|segments|140/162|0.732|123|0.736 → 0.715|17|0.857|
|smooth|140/162|0.733|123|0.736 → 0.713|17|0.880|
|short|149/162|0.757|123|0.736 → 0.715|26|0.958|
|loose|151/162|0.745|123|0.736 → 0.702|28|0.934|
|tiered|151/162|0.757|123|0.736 → 0.715|28|0.941|
|recovery|149/162|0.775|123|0.736 → 0.736|26|0.958|
|review|151/162|0.774|123|0.736 → 0.736|28|0.941|

### Development

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|90/124|0.730|90|0.730 → 0.730|0|—|
|audit|90/124|0.740|89|0.731 → 0.729|1|1.703|
|window_only|96/124|0.728|90|0.730 → 0.730|6|0.693|
|threshold_only|100/124|0.777|90|0.730 → 0.730|10|1.200|
|anchors|91/124|0.739|90|0.730 → 0.728|1|1.703|
|complete|94/124|0.656|87|0.690 → 0.678|7|0.390|
|segments|102/124|0.694|90|0.730 → 0.719|12|0.513|
|smooth|102/124|0.699|90|0.730 → 0.719|12|0.551|
|short|111/124|0.731|90|0.730 → 0.719|21|0.785|
|loose|113/124|0.719|90|0.730 → 0.701|23|0.792|
|tiered|113/124|0.731|90|0.730 → 0.719|23|0.780|
|recovery|111/124|0.740|90|0.730 → 0.730|21|0.785|
|review|113/124|0.740|90|0.730 → 0.730|23|0.780|

### Pleasant Hill Path

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|6/11|0.652|6|0.652 → 0.652|0|—|
|audit|5/11|0.630|5|0.659 → 0.630|0|—|
|window_only|7/11|0.573|6|0.652 → 0.652|1|0.100|
|threshold_only|8/11|0.908|6|0.652 → 0.652|2|1.675|
|anchors|6/11|0.628|6|0.652 → 0.628|0|—|
|complete|7/11|0.327|5|0.348 → 0.310|2|0.370|
|segments|9/11|0.488|6|0.652 → 0.595|3|0.273|
|smooth|9/11|0.486|6|0.652 → 0.590|3|0.277|
|short|10/11|0.675|6|0.652 → 0.595|4|0.795|
|loose|10/11|0.545|6|0.652 → 0.372|4|0.804|
|tiered|10/11|0.675|6|0.652 → 0.595|4|0.795|
|recovery|10/11|0.709|6|0.652 → 0.652|4|0.795|
|review|10/11|0.709|6|0.652 → 0.652|4|0.795|

### Rinehart Path

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|67/86|0.786|67|0.786 → 0.786|0|—|
|audit|68/86|0.799|67|0.786 → 0.786|1|1.703|
|window_only|72/86|0.788|67|0.786 → 0.786|5|0.812|
|threshold_only|72/86|0.791|67|0.786 → 0.786|5|0.863|
|anchors|68/86|0.799|67|0.786 → 0.786|1|1.703|
|complete|69/86|0.711|65|0.757 → 0.743|4|0.189|
|segments|75/86|0.748|67|0.786 → 0.776|8|0.513|
|smooth|75/86|0.754|67|0.786 → 0.776|8|0.568|
|short|80/86|0.743|67|0.786 → 0.776|13|0.575|
|loose|80/86|0.743|67|0.786 → 0.772|13|0.595|
|tiered|80/86|0.743|67|0.786 → 0.776|13|0.575|
|recovery|80/86|0.752|67|0.786 → 0.786|13|0.575|
|review|80/86|0.752|67|0.786 → 0.786|13|0.575|

### West Orange Path

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|17/27|0.536|17|0.536 → 0.536|0|—|
|audit|17/27|0.536|17|0.536 → 0.536|0|—|
|window_only|17/27|0.536|17|0.536 → 0.536|0|—|
|threshold_only|20/27|0.672|17|0.536 → 0.536|3|1.446|
|anchors|17/27|0.536|17|0.536 → 0.536|0|—|
|complete|18/27|0.576|17|0.536 → 0.537|1|1.237|
|segments|18/27|0.576|17|0.536 → 0.537|1|1.237|
|smooth|18/27|0.577|17|0.536 → 0.538|1|1.237|
|short|21/27|0.713|17|0.536 → 0.537|4|1.458|
|loose|23/27|0.713|17|0.536 → 0.537|6|1.213|
|tiered|23/27|0.713|17|0.536 → 0.537|6|1.213|
|recovery|21/27|0.712|17|0.536 → 0.536|4|1.458|
|review|23/27|0.713|17|0.536 → 0.536|6|1.213|

### Baxter

|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|
|---|---:|---:|---:|---:|---:|---:|
|edge|33/38|0.753|33|0.753 → 0.753|0|—|
|audit|36/38|0.771|33|0.753 → 0.748|3|1.036|
|window_only|35/38|0.862|33|0.753 → 0.753|2|2.651|
|threshold_only|34/38|0.787|33|0.753 → 0.753|1|1.893|
|anchors|36/38|0.729|33|0.753 → 0.701|3|1.036|
|complete|36/38|0.733|33|0.753 → 0.705|3|1.036|
|segments|38/38|0.834|33|0.753 → 0.705|5|1.682|
|smooth|38/38|0.825|33|0.753 → 0.697|5|1.671|
|short|38/38|0.834|33|0.753 → 0.705|5|1.682|
|loose|38/38|0.821|33|0.753 → 0.705|5|1.588|
|tiered|38/38|0.834|33|0.753 → 0.705|5|1.682|
|recovery|38/38|0.876|33|0.753 → 0.753|5|1.682|
|review|38/38|0.876|33|0.753 → 0.753|5|1.682|

## Individual rejection ledger

D/M/T gives available detector, manual and tracker positions after resolving overlaps, before reliability screening. Frozen D/M/T shows what entered the previous replay. Outside counts all frozen positions beyond the longitudinal gates. Clip counts additional invalid or clipped boxes inside. Usable → fit gives eligible positions and the selected continuous sample. Feet and seconds describe that original fit even if too short to estimate speed. Added counts bracketed positions before spatial filtering. The last column gives the experimental speed in mph and tier or the remaining first failure on the longest interval after all attempted windows failed.

Other methods use recovery-only speeds without homography. DS = Direction Shift, TB = Track-Based, P = Pose, B = Original Bounding Box, R = Ridge, L = Logistic, N = ResNet18, S = Line-Strip. A dash means none. Exact predictions for all eight are in missing.csv.

### Pleasant Hill Path

|Video · ID|D/M/T|Frozen D/M/T|Outside|Clip|Usable → fit|ft|s|First failure|Other speeds|Added|Candidate or remaining issue|
|---|---|---|---:|---:|---|---:|---:|---|---|---:|---|
|16f2efafd3 · 4562|0/1/0|0/1/0|0|0|1 → 1|0.000|0.000|1 raw positions < 3|—|0|1 < 6 positions|
|54b848d73d · 26|118/0/0|118/0/0|53|0|65 → 65|24.669|2.870|P90 residual 1.4216 > 1.2000 ft|DS TB P B R L N S|39|6.801 segments|
|fb2a07a08f · 3|43/0/0|43/0/0|5|0|38 → 25|11.793|0.901|11.793 < 12 ft|DS TB P B R L N S|14|8.528 segments|
|fb2a07a08f · 21|40/0/0|40/0/0|7|0|33 → 31|15.647|1.235|half slope deviation 30.72% > 25%|DS TB P B R L N S|27|8.560 segments|
|fb2a07a08f · 43|23/0/0|23/0/0|10|0|13 → 13|8.400|0.434|0.4338 < 0.6 s|DS TB P B R L N S|6|13.119 short|

### Rinehart Path

|Video · ID|D/M/T|Frozen D/M/T|Outside|Clip|Usable → fit|ft|s|First failure|Other speeds|Added|Candidate or remaining issue|
|---|---|---|---:|---:|---|---:|---:|---|---|---:|---|
|4796df1516 · 1|19/0/0|19/0/0|3|0|16 → 10|4.764|0.400|10 < 12 positions|DS TB P B R L N S|26|9.339 segments|
|48ab20c30b · 3|8/0/0|8/0/0|0|0|8 → 8|11.230|0.400|8 < 12 positions|DS TB P R L N S|5|18.832 short|
|48ab20c30b · 4|57/0/0|57/0/0|10|0|47 → 26|11.907|1.068|11.907 < 12 ft|DS TB P B R L N S|23|7.796 segments|
|48ab20c30b · 5|30/0/0|30/0/0|15|0|15 → 15|3.302|0.500|0.5005 < 0.6 s|DS P R L N S|3|3.302 < 6 ft|
|4b07d88cec · 3|66/0/0|66/0/0|11|2|53 → 53|28.093|1.902|P90 residual 1.5377 > 1.2000 ft|DS TB P B R L N S|7|11.040 segments|
|51796bbea4 · 1|26/0/0|26/0/0|6|0|20 → 17|9.113|0.567|0.5672 < 0.6 s|DS TB P B R L N S|9|11.326 short|
|64c1071e31 · 1|9/0/0|9/0/0|0|0|9 → 8|3.678|0.267|8 < 12 positions|DS TB P B R L N S|1|0.2669 < 0.3 s|
|64c1071e31 · 467|0/3/43|0/3/9|9|1|2 → 1|0.000|0.000|2 in bounds and unclipped < 3|DS TB P R L N S|8|11.228 segments|
|8d8a7f7ee1 · 3|8/0/0|8/0/0|7|0|1 → 1|0.000|0.000|1 in bounds and unclipped < 3|DS TB P R L S|2|1 < 6 positions|
|93309a5d80 · 11|12/0/0|12/0/0|3|0|9 → 8|12.670|0.500|8 < 12 positions|DS TB P B R L N S|8|16.418 short|
|9dca3bbe47 · 3|25/0/0|25/0/0|13|0|12 → 8|4.925|0.267|8 < 12 positions|DS TB P B R L N S|4|0.2669 < 0.3 s|
|b13b4a833d · 4|22/0/0|22/0/0|11|0|11 → 9|2.062|0.267|9 < 12 positions|DS TB P B R L N S|7|0.2669 < 0.3 s|
|b13b4a833d · 6|47/0/0|47/0/0|11|0|36 → 36|27.327|1.468|P90 residual 1.3530 > 1.2000 ft|DS TB P B R L N S|9|14.133 segments|
|b13b4a833d · 490|0/2/33|0/2/33|11|4|20 → 16|12.925|0.501|0.5005 < 0.6 s|DS TB P R L N S|0|17.588 short|
|ca55ae466b · 3|39/0/0|39/0/0|4|0|35 → 35|28.826|1.134|P90 residual 1.3156 > 1.2000 ft|DS TB P B R L N S|0|18.551 segments|
|e4a6197bd6 · 1|29/0/0|29/0/0|0|0|29 → 29|26.382|1.235|P90 residual 1.2387 > 1.2000 ft|DS TB P B R L N S|9|16.397 segments|
|e7bbe8c614 · 81|0/2/67|0/2/67|10|0|59 → 59|28.781|2.135|P90 residual 2.7633 > 1.2000 ft|DS TB P R L N S|6|10.594 segments|
|eaa6b9cbc7 · 4|11/0/0|11/0/0|2|0|9 → 5|1.259|0.167|5 < 12 positions|DS TB P B R L N S|12|5.832 < 6 ft|
|f86a103d27 · 3|53/0/0|53/0/0|16|2|35 → 18|12.536|0.834|P90 residual 1.4032 > 1.0028 ft|DS TB P B R L N S|6|12.217 short|

### West Orange Path

|Video · ID|D/M/T|Frozen D/M/T|Outside|Clip|Usable → fit|ft|s|First failure|Other speeds|Added|Candidate or remaining issue|
|---|---|---|---:|---:|---|---:|---:|---|---|---:|---|
|088a64a5b9 · 22|42/0/0|42/0/0|11|0|31 → 17|5.906|0.534|0.5339 < 0.6 s|DS TB P B R L N S|9|7.962 short|
|106f56e8a1 · 11|110/0/0|72/0/0|17|0|55 → 55|8.522|1.902|8.522 < 12 ft|DS TB P R L N S|2|P90 residual 1.5530 > 1.0226 ft|
|16f958a74b · 1|11/0/0|11/0/0|4|0|7 → 7|6.456|0.334|7 < 12 positions|DS TB P B R L N S|6|13.247 loose|
|16f958a74b · 4|21/0/0|21/0/0|14|0|7 → 7|4.663|0.300|7 < 12 positions|DS TB P B R L N S|3|4.663 < 6 ft|
|2c2200c4c0 · 9|36/0/0|36/0/0|17|0|19 → 18|10.379|0.767|10.379 < 12 ft|DS TB P B R L N S|18|9.345 segments|
|581af49912 · 13|48/0/0|48/0/0|17|0|31 → 15|11.705|0.734|11.705 < 12 ft|DS TB P B R L N S|10|11.259 short|
|83fd17b4cc · 1|13/0/0|13/0/0|0|0|13 → 12|6.728|0.434|0.4338 < 0.6 s|DS TB P B R L N S|2|10.537 loose|
|9fbf299e62 · 14|18/0/0|18/0/0|3|0|15 → 14|11.614|0.434|0.4338 < 0.6 s|DS TB P B R L N S|0|18.875 short|
|bfbd4f0f1e · 1|23/0/0|23/0/0|13|0|10 → 10|4.272|0.300|10 < 12 positions|DS TB P B R L N S|0|4.272 < 6 ft|
|bfbd4f0f1e · 4|9/0/0|9/0/0|7|0|2 → 2|0.301|0.033|2 in bounds and unclipped < 3|DS TB P R L N S|11|3.607 < 6 ft|

### Baxter

|Video · ID|D/M/T|Frozen D/M/T|Outside|Clip|Usable → fit|ft|s|First failure|Other speeds|Added|Candidate or remaining issue|
|---|---|---|---:|---:|---|---:|---:|---|---|---:|---|
|14d0230408 · 4|0/1/44|0/1/14|1|2|12 → 8|9.483|0.267|8 < 12 positions|DS TB P B L N|0|26.297 segments|
|14d0230408 · 5|48/0/0|48/0/0|2|0|46 → 46|45.392|1.501|P90 residual 1.5658 > 1.2000 ft|DS TB P B R L N S|1|23.422 segments|
|49f2107574 · 2|0/1/58|0/1/17|1|3|14 → 14|12.034|0.434|0.4338 < 0.6 s|DS TB P B L N S|0|21.431 segments|
|ba1184962b · 113|0/3/65|0/3/65|11|9|48 → 48|44.872|1.702|P90 residual 2.2470 > 1.2000 ft|DS TB P N S|0|23.403 segments|
|c842626de9 · 7|0/1/238|0/1/13|1|2|11 → 11|9.865|0.334|11 < 12 positions|DS TB B L N S|0|22.928 segments|

