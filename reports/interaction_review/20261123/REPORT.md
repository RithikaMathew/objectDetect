# Interaction review implementation — November 23, 2026

## Source and design

Fresh CPU-only read of the same 14 saved Pleasant Hill job states used in the
November22 audit. `baseline.json` stores the immediately preceding raw candidate
results and source state SHA-256; `after.json` stores the same results with derived
review diagnostics. No inference, annotation writes, identity merges or threshold
changes. Existing decoded PTS caches were reused. No HiPerGator submission.

Reproduce the comparison from repository root:

```sh
PYTHONPATH=. cyclescope/.venv/bin/python tools/audit_interaction_review.py \
  --baseline reports/interaction_review/20261123/baseline.json \
  --output reports/interaction_review/20261123
```

The audit refuses changed annotation sources and requires every original event
field, raw TTC/PET dictionary, candidate ID, timestamp, status and decision to match
exactly after removing the new `review_diagnostics` field. Current source hashes
are checked before/after each video. Later human edits require a new baseline;
they must not be undone to reproduce this run.

## Findings and presentation

373 candidates across14 videos; all original event fields match exactly.
The227 raw calculated PET results comprise:

| Derived category | Candidates |
|---|---:|
| Simultaneous image overlap |152|
| Sequential PET |75|
| Insufficient entry/exit data |125|
| No shared occupancy |21|

The88 calculated TTC values and all227 numeric raw PET values remain unchanged.
08:00 (job16f2efafd3):22 candidates;14 simultaneous overlap,2 sequential PET,
6 insufficient-data PET. Person3 / vehicles1249–1259 remain excluded.

UI shows simultaneous overlap separately from sequential PET, and retains raw
zero/status/interval in collapsed provenance. Only `simultaneous_occupancy=True`
triggers this presentation, not a numeric-zero check. Selected shared-cell overlap
spans use observed occupancy runs. Entry/exit sampling bounds are shown only when
observed continuous neighbors exist; otherwise full duration is unknown/truncated.
An observed single instant is not a claim of zero duration. These bounds exclude
perspective, occlusion, footprint and annotation errors. They are not confidence
intervals or full-object overlap durations.

## Review flags (unvalidated screening heuristics)

-114 candidates have possible end/start fragmentation: same class, non-overlapping
  observed tracks, gap≤0.5s, separation≤one mean observed box width.
-4 candidates have possible duplicate-ID evidence among same-subject temporal
  neighbors: same-class IDs, at least3 common observed frames with image-proxy
  IoU≥0.8. This may also be occlusion or distinct nearby vehicles.
-221 candidates have≥3 vehicle IDs paired with the same subject within±2s. These
  are temporal neighborhoods, not collapsed events, lanes or confirmed duplicates.
-0 candidates meet the low-image-motion flag:≥10 samples in one continuous run,
  span≥1s in a±1s window, position extent≤10% median box width. This does not prove
  no stopped/queued vehicles exist; short/discontinuous tracks may be unassessable.

Counts overlap. All original IDs, pairs and decisions remain intact. Flags do not
merge tracks, identify a leading vehicle or assert physical proximity. No trained
appearance matcher is used; class/proxy/identity errors still require human review.

## Scale tests and their limits

Synthetic fixtures cover crossing, parallel movement, sequential passage,
simultaneous overlap, missing/discontinuous observations and no conflict.
Uniform factors0.5,0.75,1.25,1.5 preserve pixel metric statuses, eligibility and
calculated times when positions, footprints, region and cell size scale together
(tolerance1e-6s). Axis factors0.8/1.2 preserve the continuous swept-rectangle TTC
when the full geometry is transformed consistently. This is axis scaling, not a
general projective or arbitrary rotated-footprint validation.

Existing calibrated collision/PET kernels preserve timing when coordinates,
footprint dimensions and grid scale consistently (1e-9s tolerance). Conversely,
the full calibrated `pair_metrics` mapping-only scale experiment changes TTC
because physical footprint dimensions remain fixed. A fixed8px grid can change
shared-cell membership after scaling. Both are explicitly tested sensitivities,
not failures to be corrected by modifying the metric implementation. RTTC is not
implemented/tested; no universal invariance or physical validity claim follows.

## Scope and remaining work

Two-click gate speed code, calibrated interaction code, monitoring strip,8px grid,
footprint definitions,5s horizon and observation-continuity rules are unchanged.
Calibration UI explains that GIS study points cannot supply camera pose, road
widths, matched landmarks or a homography, and degrees are not ground metres.

Optional conflict polygons, aerial landmark fitting/holdout studies, independent
near-miss definitions and blinded candidate-sampling annotations remain future
research. They require real matched geometry or a prospective labeling protocol;
no measurements or independent labels have been invented. Borrowed severity
thresholds have not been enabled. Confirm/reject interaction wording no longer
implies that a metric candidate already satisfies a near-miss definition. Existing
stored confirmation decisions retain their original values.

## Verification

218 Python tests passed (four existing FastAPI lifespan deprecation warnings).
Vite production build passed. Synthetic browser checks cover true simultaneous
provenance versus numeric-zero sequential results, truncated durations and ID flags.
Live GET-only08:00 checks show22 candidates,14 overlap labels,2 sequential PET results,
review flags, correct frame72385 /PTS2415.248578 jump and Refresh behavior, with no
production annotation writes. The pixel calculation file changes only by appending
the diagnostic call after existing events are constructed; calibrated and gate-speed
calculation files are unchanged.
