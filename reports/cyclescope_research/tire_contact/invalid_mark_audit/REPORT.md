# Invalid speed mark reconciliation

The latest audit action that cleared both crossing slots was on West Orange Path video `a1f55e1b49` (clip 40/52), track 4, on December 2, 2026 at 5:06:55 p.m. Eastern. The two clicks share frame 16485. The timing kernel rejects a zero elapsed time, so no pair speed was saved for these clicks. The later 13.78 mph estimate combines a replacement manual click and a separate automatic crossing. The replacement is mark 226 in the development ledger. It shares the frame with the removed clicks and has different coordinates.

| Site and video | Track | Saved line slot | Frame | Point (px) | Historical pair speed |
| --- | ---: | ---: | ---: | --- | ---: |
| West Orange Path · `a1f55e1b49` | 4 | 1 | 16485 | (99.9965, 279.0330) | Unavailable |
| West Orange Path · `a1f55e1b49` | 4 | 2 | 16485 | (76.9965, 315.3385) | Unavailable |
| Pleasant Hill Path · `16f2efafd3` | 12 | 1 | 72346 | (131.0, 285.0) | 85.14 mph |
| Pleasant Hill Path · `16f2efafd3` | 12 | 2 | 72352 | (125.0, 299.2734) | 85.14 mph |

The last two rows are the separate Pleasant Hill same-stripe pair. Both points were assigned to physical Line 1. Round 3 already excluded those marks (IDs 37 and 38). They remained in the legacy website calculation and Phase 0 descriptive rider table, so the registry records them separately. The production calculation can now offer an automatic coarse estimate for that track, 10.06 mph. Both videos require re-review and are omitted from Analyze reviewed videos until resolved.

| Population or statistic | Previous | After reconciliation |
| --- | ---: | ---: |
| Frozen current mark ledger | 323 | 323 |
| Frozen development marks before eligibility exclusions | 253 | 253 |
| Eligible development marks | 251 | 251 |
| Eligible holdout marks across 21 scored videos | 70 | 70 |
| Round 3 development riders with two usable reference crossings | 124 | 124 |
| Phase 0 development riders with a manual speed | 125 | 124 |
| Phase 0 development mean reference speed | 12.67 mph | 12.08 mph |
| Phase 0 development median reference speed | 12.02 mph | 12.02 mph |

The removed West Orange clicks were historical in the original ground-truth export. They did not enter any frozen current-reference or model-scoring denominator. The Pleasant Hill pair did enter the Phase 0 current mark and rider summaries, before Round 3 applied physical-line eligibility. Neither affected video belongs to the holdout. The 70 refers to eligible crossing marks, not riders or videos.

The active website filters apply to the live gate-speed calculation, per-video and location review summaries, compact and full review payloads, current archive comparisons, and JSON and CSV speed exports. Historical audit entries remain in their audit fields. Other speed sources such as independent timing studies, workbook speeds, standalone trajectory estimates, and explicit speed overrides do not use these contact marks. The research exporter flags excluded audit points, and development summaries use the eligible ledger and saved predictions. The frozen historical tables, models, and inference outputs are preserved.

The X clears after finishing the video review with a valid replacement pair on distinct physical lines, or after explicitly resolving the invalid mark review without replacement. The resolution is saved per registry entry in the video state. The historical contact stays excluded in both cases.

[Registry](../../../../cyclescope/config/invalid_marks.json) · [Corrected development ledger](development_ground_truth.csv) · [Corrected development rider table](development_rider_tracks.csv) · [Round 3 timing summary](development_timing_summary.csv) · [Development speed pairs](development_speed_pairs.csv) · [Comparison totals](summary.json)
