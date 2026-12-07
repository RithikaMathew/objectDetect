# Fixed-policy support funnel

**Development, exploratory.** This is a replay with the existing fold thresholds. Verified evidence means matched original or confirmed new boxes in both line-local windows. This first stage does not require that a box be close to a usable estimate.

| Site | Reference | Verified evidence at both lines | Both estimates within 2 frames of a box | Edge gate | Track-gap gate | Strict ≤2 accepts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pleasant Hill Path | 11 | 10 | 2 | 2 | 2 | 2 |
| Rinehart Path | 86 | 82 | 20 | 12 | 12 | 12 |
| West Orange Path | 27 | 26 | 8 | 8 | 7 | 7 |
| Total | 124 | 118 | 30 | 22 | 21 | 21 |

The strict two-frame view is a diagnostic. The original branch of the selected policy retains up to eight frames of support distance. The next table shows the policy actually frozen.

| Site | Estimated support using branch rule | Edge gate | Track-gap gate | Accepted | Accepted via original rule outside strict ≤2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pleasant Hill Path | 2 | 2 | 2 | 2 | 0 |
| Rinehart Path | 23 | 14 | 14 | 14 | 2 |
| West Orange Path | 13 | 13 | 11 | 11 | 4 |
| Total | 38 | 29 | 27 | 27 | 6 |

## Timing error by support definition

| Scoring cohort | Crossings | Frame MAE [95% video-bootstrap CI] |
| --- | ---: | ---: |
| All accepted rider crossings | 54 | 1.70 [1.15, 2.33] |
| Accepted crossings with support within ±2 of the reference | 49 | 1.53 [1.01, 2.05] |
| Accepted crossings with support within ±2 of the estimate | 48 | 1.70 [1.09, 2.39] |
| New support judged at the reference frame | 34 | 0.99 [0.58, 1.63] |
| New support judged at the estimated frame | 47 | 1.99 [1.20, 2.85] |
| New estimate-supported cases unavailable in the reference-filtered comparison | 13 | 4.61 [2.80, 6.08] |

With the estimate-frame support definition, accepted-crossing MAE rose by 0.17 frames compared with the reference-filtered accepted subset. Newly supported MAE rose by 1.00 frames because the estimate-based criterion also includes detections that support estimates farther from the reference. On the same 34 crossings, the predicted times and MAE remained identical.

Counts-only planning estimate: 6.78 accepted out of 34 historical holdout reference riders using site rates, versus 7.40 using the pooled rate. No holdout inference or scoring was run.

[Frozen candidate description](FROZEN_CANDIDATE.md) · [Frozen design and hashes](../b2/final_evaluation_design.json)
