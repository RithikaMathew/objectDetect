# Development speed methods and Analyze checkpoint

## Review provenance and cyclist warning

Only cyclists are included in the save-time timing and speed warnings and in the repeat sweep. The sweep covered 153 videos, 413 saved cyclist tracks, 214 saved speeds and 163 saved mark pairs. No pair was flagged. The one speed flag was Pleasant Hill Path video `3b65fdaa22`, track 1.

Its 1.71 mph is a coarse automatic box-bottom-centre gate estimate. It has no manual contacts. In saved line-slot order the crossing frames are 33970.847 (Line 1, bracket 33970–33971) and 33672.300 (Line 2, bracket 33672–33689). The Line 2 estimate lies on the line extension outside the marked segment and uses interpolation across a 17-frame detector gap, about 0.57 seconds. The route was flagged outside the marked corridor. The calculation divides the assumed 25 ft by 9.962 seconds, yielding 1.71 mph as an equivalent rate rather than a measured ground-path speed. The timing-only range is 1.71–1.82 mph. The sweep did not change that estimate or exclude it.

West Orange `a1f55e1b49` track 4 and Pleasant Hill `16f2efafd3` track 12 are tagged “re-reviewed with automatic estimate visible” in the registry and in JSON and CSV exports. Their current manual annotations remain available for review and are ineligible as independent reference marks. Both invalid-mark receipts are resolved and both videos are back in Analyze reviewed videos.

Baxter already withholds automatic points at the rider level and logs the manual review. The transition that verifies two independent manual points, records the reveal, and locks the verified pair is not wired end to end. The pre-Baxter plan now requires a per-rider snapshot and reveal receipt, post-reveal lock, explicit amendment and method-copy provenance, and workflow tests before any Baxter evaluation.

## Development comparison

The existing hybrid was refitted using its three outer video folds and inner video-fold validation for the ridge penalty. All three selected alpha 10. The 42-feature residual and its before/after fallback reproduced all 220 saved out-of-fold crossing frames exactly. All ensemble constituents use their original out-of-fold predictions. The CNN uses the fixed seed listed in the design. Mean, median and routing use fixed rules with no fitted weights or tuned acceptance cutoffs. The ensemble requires at least two votes for a proposal. Experimental acceptance uses at least three estimates within a four-frame span and verified observed support at both resulting crossings, with the fixed edge and track-gap checks. These are correlated methods, so agreement is a review signal.

| Method | Crossing proposals / 251 | Frame MAE | Within ±2 frames | Speed proposals / 124 | Speed MAE, mph | Automatically accepted / 124 | Within ±2 mph among accepts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original bounding box | 141 | 4.89 | 14.9% | 27 | 1.30 | — | — |
| Frozen rule-based | 154 | 1.51 | 72.1% | 36 | 0.53 | 27 | 27/27 |
| Hybrid | 220 | 2.57 | 54.1% | 95 | 1.08 | 5 | 5/5 |
| Routed | 228 | 2.33 | 59.2% | 103 | 1.06 | 6 | 6/6 |
| Median ensemble, with line strip | 220 | 2.32 | 66.4% | 96 | 0.90 | 5 | 5/5 |
| Median ensemble, without line strip | 212 | 2.39 | 63.7% | 88 | 0.95 | 10 | 10/10 |
| Mean ensemble, with line strip | 220 | 2.31 | 63.6% | 96 | 0.88 | 5 | 5/5 |
| Mean ensemble, without line strip | 212 | 2.35 | 61.8% | 88 | 0.92 | 9 | 9/9 |

Line-strip votes added eight crossing proposals and eight rider speeds to both ensembles. With the same agreement rule, fewer riders were accepted after adding it. The frozen system had the highest reliable coverage observed in this comparison. Exact 95% precision intervals were 87.2–100% for the frozen system, 54.1–100% for the routed system, and 47.8–100% for the five accepted hybrid and displayed-ensemble riders. These small accepted samples do not establish 90% precision with 95% confidence.

Sensitivity tables use the same 43 shared crossings across all tested approaches. Only three riders had speeds from every constituent and variant. The more useful supplementary website intersection contains 34 riders with speeds from all four candidate policies. On those 34 riders, paired MAE was 0.54 mph frozen, 0.67 hybrid, 0.67 routed and 0.61 ensemble. Primary tables keep the full denominators.

The Before/after classifier (logistic regression, rider-box crop) and Line-strip classifier (logistic regression, line-region crop) are separately identified. The strip uses track-derived windows for identity. The 128 px ResNet18 is the best-performing trained classifier in the earlier CNN comparison. Direction shift led on shared crossings in that earlier comparison.

## Website

The Speed tab now offers experimental Hybrid, Routed and Ensemble for development riders with recorded proposals. Holdout views can still show only saved frozen automatic output. No prediction was copied into a manual mark.

Analyze reviewed videos now includes a development comparison with location, time, segment and video filters. The primary table includes every eligible independent development reference under the filters and shows prediction coverage separately from acceptance, explicit review counts, paired errors and speeds, 95% video-bootstrap intervals and exact accepted precision intervals. The common-rider table is supplementary. The CSV carries both populations and the playback clock. The development rank uses 90% observed accepted precision as an exploratory eligibility rule. A Baxter target requires a separate decision and freeze.

No holdout timing or speed was rescored, and Baxter was not evaluated.

[Development design](design.json) · [Full crossing and rider results](development_results.json) · [Analyze table and intervals](development_analyze_table.csv) · [Speed metrics for all variants](all_experiment_speed_metrics.csv) · [Strict shared speed comparison](strict_shared_speed_metrics.csv) · [Cyclist-only sweep](../speed_review_checkpoint/saved_speed_review_queue.csv)
