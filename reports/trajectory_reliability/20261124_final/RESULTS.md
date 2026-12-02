# TTC/PET reliability implementation and experiments — November 24, 2026

Implemented under `look.md`. The authoritative current methodology remains [RESEARCH_BRIEFING.md](../../../docs/RESEARCH_BRIEFING.md). The [read-only plan](../../trajectory_audit/20261124/PLAN.md) records the preceding diagnosis and literature. This report supersedes neither original observations nor human decisions.

## Production changes

- Expand **Evidence & limitations** for observed point counts, continuous runs, missing frames, longest supported run, velocity-fit counts, typical frame interval, excluded reconstructed observations, and PET cell-boundary rejection evidence. Generic statuses remain machine-readable; detailed explanations are separate from unchanged raw metrics.
- Suspected same-class fragments/duplicates remain flagged. Sustained different-class proxy overlap now also produces a **Possible duplicate / class confusion** flag. Flags never merge, delete, relabel, dismiss or confirm an object or interaction.
- **Exact event** jumps to the selected result. Separate **Show TTC evidence** and **Show PET evidence** buttons select their own frames and show recorded timestamps. The details distinguish the observed TTC evidence time from its predicted future overlap time. Sequential PET may show only the later participant at its entry frame.
- Interaction playback uses the recorded frame timestamp timeline when available, including mismatched nominal FPS/VFR cases. If timestamps are unavailable, exact navigation is disabled and nominal-FPS playback is labelled. The existing three-second context action and bulk Keep/Dismiss/reset are preserved.
- TTC zero is explicitly described as estimated image-footprint overlap, not verified physical collision. Legacy raw numeric values remain unchanged.
- Fresh pixel results carry `pixel_pairing_v2_legacy_metrics`; presentation diagnostics carry `interaction_review_v2`. Old saved records without a version remain labelled as legacy records. Existing states are not migrated or overwritten by the evaluation.

Implementation: [interaction_review.py](../../../cyclescope/service/interaction_review.py), [InteractionMetrics.jsx](../../../cyclescope/frontend/src/InteractionMetrics.jsx), [Review.jsx](../../../cyclescope/frontend/src/Review.jsx), [Stage.jsx](../../../cyclescope/frontend/src/Stage.jsx), [frameTiming.js](../../../cyclescope/frontend/src/frameTiming.js), and the read-only timeline endpoint in [main.py](../../../cyclescope/service/main.py).

## Fourteen-video comparison

The offline tool uses saved tracking observations and existing timestamp caches, validating each cache against its video identity. It writes only a new report directory. It does not run inference, submit jobs, save annotations, or create timestamp caches.

**373 current candidates across 14 Pleasant Hill videos.** All 14 source states remained byte-identical throughout the comparison. The speed and calibrated-metric source hashes also remained unchanged. Thirteen states match the November 23 snapshot and their raw events match it. The remaining video's 22 metric pairs also match that snapshot; its state/review metadata changed since then. The 22-pair pilot's findings were not assumed to apply to the other videos: all 14 were evaluated.

| Result category | Production before | Production after |
|---|---:|---:|
| TTC calculated | 88 | 88 |
| TTC insufficient observations | 164 | 164 |
| TTC no predicted overlap | 40 | 40 |
| TTC no temporal overlap | 81 | 81 |
| Sequential PET calculated | 75 | 75 |
| Simultaneous image occupancy (raw PET zero, separate presentation) | 152 | 152 |
| PET insufficient | 125 | 125 |
| PET no shared occupancy | 21 | 21 |

These are candidate/status counts, **not numbers of validated near misses or detection-accuracy measurements**. The diagnostic stage flagged possible cross-class duplication in 36 candidates; none has been automatically resolved or newly human-validated.

Full per-pair production results, diagnostic evidence and experimental values are in [pairs.json](pairs.json). Aggregates and state hashes are in [summary.json](summary.json). Every changed experimental pair and its before/after values is listed in [changes.json](changes.json).

## Phase 2: PET experiment, not a production default

[interaction_experiments.py](../../../cyclescope/service/interaction_experiments.py) is deliberately not imported by production analysis. `pet_episodes()` enumerates shared-cell passages deterministically, preserving observed boundary support and uncertainty. It groups adjacent-cell records only when actor order and observed runs match and both actors' occupied time spans overlap. Repeated passages with disjoint times remain distinct. A connected component is a provisional image-space passage hypothesis, not a physical conflict area.

Across these candidates, **45,350 cell-passage records become 4,984 provisional episodes**. There are supported sequential records in 139 pairs, but global experimental summaries are 329 uncertain, 20 simultaneous image overlap, 3 sequential, and 21 no shared occupancy. An uncertain episode remains visible even when another episode has supported timing. A supported minimum is reported separately; it is not promoted to the overall PET value when unresolved episodes remain.

This conservative prototype is **not ready to replace the default**. Occupancy at footprint fringes often lacks complete boundaries; connected components can combine long chains of neighboring-cell evidence. Grouping removes repetitive cell records but does not validate the physical conflict geometry. Independent entry/exit and visibility labels are needed to select aggregation semantics. No thresholds were loosened to produce values.

`calibrated_pair_experiment()` fixes sequential-PET eligibility in a separate opt-in path: it evaluates observed in-hull occupancy independently of simultaneous velocity fits, while retaining the legacy `pair_metrics()` result for comparison. It splits missing observed frames and time gaps, and retains existing assumed metric dimensions with explicit provenance. Synthetic metric tests demonstrate a sequential passage where legacy returns no pair but the experimental PET has support. **No real calibrated-footage validation was possible; this path remains offline, and the default calibrated function is unchanged.** Supplying synthetic identity geometry in tests does not calibrate CCTV.

## Phase 3: one-factor-at-a-time experiments

All experiments use the same 373 baseline pairs. Candidate generation is held fixed: these are sensitivity comparisons, not discovery/recall evaluations. The current default geometry, observations and eligibility remain unchanged in production.

| Offline variant | TTC calculated | Raw PET calculated, including image overlap | Changed pair results vs baseline |
|---|---:|---:|---:|
| Baseline | 88 | 227 | 0 |
| Footprint size 75% | 82 | 215 | 121 |
| Footprint size 125% | 91 | 239 | 110 |
| Contact proxy shifted upward 5% of box height | 87 | 227 | 78 |
| Offline timestamp-aware local linear position smoothing | 82 | 223 | 94 |
| Two-consecutive-observation velocity secant | 147 | 227 | 119 |

There are 522 changed pair-variant combinations involving 214 distinct pairs. Differences are numerical/status changes, **not proven improvements**. The contact shift is a sensitivity proxy, not a learned or validated ground-contact estimator. Smoothing is offline/acausal, retains original samples separately and does not fill missing frames. Two-point secants explicitly relax support only inside the isolated experiment; they can be noisy, have no validated uncertainty, and never become production-eligible observations. They do not cross run boundaries or missing frames.

No new tracking model or automatic ID stitching was enabled. Cross-class and fragment flags help identify cases for review. A proper association/reacquisition experiment still requires the complete producing-run detections/scores, run configuration and independently annotated IDs; the inspected saved point rows do not contain the complete low-score detector proposals. Learned representative points likewise require accessible weights/licensing and held-out point/visibility labels. Those experiments cannot be claimed complete from saved point perturbations.

## Validation and remaining limits

Regression coverage includes short/interrupted tracks, missing frames, cross-class duplicate flags without merging, exact metric anchors, zero-as-image-overlap, neighboring cells, repeated passages, sequential passage without simultaneous frames, crossing, following, parallel/unrelated paths, uncertain and supported episodes together, scaling, protected original rows, and a synthetic calibrated sequential case. Existing bulk and speed tests remain part of the full suite.

Validation completed: **268 Python tests passed** across `tests` and
`cyclescope/tests`; frontend production build passed. GET-only mocked browser tests
passed for exact TTC/PET frame navigation with recorded versus nominal timing, both
object boxes, flags and zero-overlap wording. Existing bulk interaction review and
two-click speed/contact correction/persistence browser regressions passed with all
writes mocked. The irregular-PTS helper regression passed. Four pre-existing FastAPI
lifecycle deprecation warnings remain; there were no test failures in the final run.
These software checks do not establish scientific estimator accuracy.

Independent human references are still required to choose a better estimator. Existing assisted examples are diagnostic/regression evidence, not blinded ground truth. No experiment has been promoted. Physical clearance, general scene distances, physically calibrated TTC/PET, or validated near-miss classifications still require actual supporting calibration/geometry evidence. Yellow-line crossing speed remains the existing owner-confirmed distance and two-click workflow; GIS coordinates alone do not establish a homography.

Reproduce into a **new** directory:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. cyclescope/.venv/bin/python \
  -m tools.compare_interaction_reliability --output reports/trajectory_reliability/NEW_RUN
```
