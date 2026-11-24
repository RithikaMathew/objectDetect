# CycleScope research briefing — November 23, 2026

This is the single research overview to share with Claude or a collaborator.
It covers the current implementation, assumptions, human review, results and open
questions. [HANDOFF.md](../HANDOFF.md) is the operational change log, with exact
report paths. [The task file](../CURSOR_TASKS_CYCLESCOPE_v2.md) contains proposed
research protocols, some superseded by later owner instructions; it is not a list
of completed features. The dated historical material below preserves earlier
experiments and must not override this current overview.

## Current system and workflow

CycleScope is a React/Vite frontend with a FastAPI service that invokes the
repository's existing RT-DETR/X-CLIP pipeline. The retired standalone backend is
not the scientific reference. Main detection uses the fine-tuned `rtdetr_v3`
checkpoint, not YOLO detection, although it uses the Ultralytics ecosystem and
ByteTrack. Model classes are bus, car, cyclist, other_vehicle, person and truck.
X-CLIP (`microsoft/xclip-base-patch32`) supplies temporal bicyclist/pedestrian crop
classification and combines with existing detector/motion/static rules. It is not
the website chatbot. The reference profile includes full-frame and overlapping
slice detection; temporal classification and tracking add runtime compared with a
single detector pass. No controlled speed/accuracy superiority is claimed.

1. Select/upload a recording and a time range. HiPerGator is the default processing
   target; interactive SSH/Duo authentication may be needed. Submitted Slurm jobs
   run remotely, but local upload/download and app availability still depend on the
   local service. Confirm submission before disconnecting a laptop.
2. Review saved cyclist/person proposals, correct classes, remove false positives,
   add missed objects and resolve split identities using Keep ID / Merge. Detector
   class and reviewed class are separate provenance. Merging manual and model tracks
   is supported; corrected IDs must represent the same physical object.
3. Manual missing-object propagation uses OpenCV sparse Lucas–Kanade optical flow,
   forward/backward checks and RANSAC affine motion, not another trained detector.
   It stops when uncertain. Its generated boxes are proposals, not human-observed
   tire measurements; playing an interpolated box does not establish metric support.
4. Review full relevant footage before declaring a class complete. Reviewing only
   displayed proposals cannot reveal all missed objects. Individual review actions
   and completion states support the quality workflow below.
5. For speeds, reuse a saved gate only for the same unchanged camera view, or draw
   two yellow-line segments and enter the corresponding workbook distance. Mark
   one crossing frame/contact at each line when automatic evidence is inadequate.
6. Review interaction candidates independently of their metric values. A candidate
   is not a verified near miss; wrong classes and fragmented IDs need correction.

Video library groups recordings by location with completion/pending summaries.
Objects have separate speed and ID-merge controls, class multi-select, stable list
height, and persistent saved contact dots/colored line overlays while editing.
Independent-label research data remains stored, but its tab is removed from normal
review. Red interaction connectors and video speed overlays are removed from the
normal playback workflow; speed availability/reasons belong in the object list.

## Yellow-line crossing speeds: current two-click method

Implementation: [`gate_speed.py`](../cyclescope/service/gate_speed.py) and
[`SpeedEditor.jsx`](../cyclescope/frontend/src/SpeedEditor.jsx).

The owner explicitly instructed that a workbook distance applies to the visible
yellow lines for its corresponding site/facility. The app records that as
`owner_confirmed_excel_zone_equals_yellow_lines`. Pleasant Hill uses **25 ft**.
This is owner-confirmed source correspondence, not a new tape survey, verified
homography or universal 25-ft distance for all sites. Use each gate's actual source
distance. Do not calibrate to workbook mean speeds.

Manual review now stores **two crossings only**: one selected frame and front-tire
**ground-contact point** at each line. Use the same tire at both. Line 1/2 refer
to the saved colored gate labels; the rider may travel either direction. The two
selected times are sorted and their absolute difference is used:

`average mph = distance_feet / abs(t_line2 - t_line1) * 3600 / 5280`.

In the current gate implementation, manual times are **frame / reported FPS**;
its allowance is ±one frame at each crossing. This is a selection allowance, not
observed last-before/first-after bracketing or a complete statistical confidence
interval. Do not confuse this with the separate pixel TTC/PET path, which uses
actual frame presentation timestamps. Variable frame rate or clock discontinuities
remain a gate-speed limitation requiring investigation, not a claimed PTS fix.

Automatic crossings use observed box-bottom-centre segments intersecting gate
lines, with interpolation between supported observations. Missing observations can
prevent a precise result even if a displayed predicted box appears to cross.
Bounded coarse estimates are separately labeled; automatic coarse policy rejects
crossing gaps above 1 s, overlapping timing intervals, or combined bracket widths
above half the elapsed crossing time. Missing results include actionable reasons.

Lines can extend to accommodate riders outside marked segments. A detour across
grass or travel outside the marked corridor receives an **equivalent rate**: the
assumed zone distance divided by elapsed time. Actual detour speed needs actual
travelled ground distance. A stop between lines lowers average crossing speed;
this is not instantaneous speed. Each manual crossing can be deleted separately.
Removing a manual mark does not assert no crossing and need not remove a supported
automatic estimate or a separate speed override.

Speed is shown for **cyclists and vehicles only**, not pedestrians. Reviewed numeric
speed overrides remain separate provenance and do not replace trajectory metrics.
Legacy learned-map speed experiments remain conditional on their mapping. Current
two-click results have `primary_eligible=False`; they are not silently admitted to
the older four-bracket Part D primary protocol. An analysis using them must document
a protocol amendment and the timing uncertainty rather than retrospectively call
them adjacent-frame verified crossings.

## TTC/PET: calibrated and separate image-space paths

A valid ground-plane calibration retains the existing calibrated calculation.
Without it, [`pixel_interactions.py`](../cyclescope/service/pixel_interactions.py)
provides a separately labeled **approximate image-space** fallback. Crossing speeds
are unchanged. The 25-ft gate distance is not used to convert pixels to metres.

- Zone: the image-clipped strip between the two **extended** gate lines. It can
  include grass and roadway and is not a user-confirmed physical conflict area.
- Observations: actual video presentation times; predicted/coasted/interpolated
  samples are excluded. Missing frames or time gaps over 0.20 s split continuity.
- Footprints: image proxies, box width ×15% box height. They are not physical
  vehicle outlines. PET uses an 8-pixel grid at the 720×480 reference scale.
- TTC: constant fitted pixel velocity predicts footprint overlap in the zone over
  five seconds. Local fits use a 0.5-s window, at least three observations and at
  least 0.10-s span; at 29.97 FPS, four adjacent observations are actually needed.
- PET: shared spatial-cell occupancy, including sequential passages without
  simultaneous observations, with observed entry/exit boundaries and a 10-s search
  window. Missing/truncated boundaries remain insufficient, not guessed.
- Status distinguishes insufficient observations, no temporal overlap, no predicted
  collision, no shared occupancy and calculated values. Eligibility is separate
  for TTC and PET. No pixel values receive metre-based clearance thresholds.

**Known unresolved semantic issue:** simultaneous shared-cell occupancy currently
returns numeric PET0 with `simultaneous_occupancy=True`. This is simultaneous image
proxy overlap, not proof of a collision or valid sequential post-encroachment time.
Part E proposes displaying it separately; that change is **not implemented yet**.
An interval `[0,0]` does not mean physical uncertainty is zero. Perspective,
occlusion, footprint assumptions and tracking errors remain unbounded by that
sampling interval. Nonzero image PET likewise is not calibrated physical PET.

`pixel_pairing_v2` removed unsupported broad-bucket neighbors: across 14 Pleasant
Hill hours **9,931 comparisons became 373 candidates**, preserving **88 numeric TTC
and 227 numeric PET values** exactly (including the simultaneous-overlap category).
08:00 changed from 692 to22. These are diagnostic counts, not validated near misses.
Remaining cases include car-labeled cyclists, person-area car boxes, fragmented
identities and short tracks. Strict continuity is unchanged; no thresholds were
relaxed to manufacture results. Source: [audit](../reports/pixel_pairing_fix/20261122/REPORT.md).

Perspective distorts different depths differently. Pixel footprints can overlap
while physical objects are separated. The strip does not remove those ambiguities.
Physical lateral clearance, braking deceleration and metre-based risk claims need
validated scene geometry and further ground truth. A short predicted time alone is
not a near-miss definition. No physical near-miss rate or model safety score exists.

## Human-in-the-loop evaluation and allowed claims

[`quality.py`](../cyclescope/service/quality.py) compares reviewed identities with
hash-verified original snapshots, separating model/settings profiles. Corrected
classes, deletes, additions and duplicate merges contribute assisted identity
precision/recall/F1 after explicit cyclist/person review completion. One correct
original proposal can earn one true positive for a reviewed identity; extra merged
proposals are duplicate false positives. New unmatched reviewed identities count
as missed proposals. Missing-object recall depends on exhaustive human review.

These are **review-assisted agreement** scores, not independent raw-detector mAP,
box localization accuracy, validated tracking HOTA/IDF1 or safety performance.
Independent detection metrics need complete prediction-hidden labels and raw boxes;
tracking metrics need independently consistent identity sequences. The removed UI
tab does not eliminate that research requirement. Training exposure, assisted
annotation, incomplete scans and targeted sampling must be reported.

Pleasant Hill's 14 cyclist-positive hours come from the available count workbook;
Aloma's positive-hour batch uses its separate path workbook. Zero-count hours are
excluded from targeted processing, so it cannot establish full-recording false
positive rates or whole-deployment recall. Compare full ready hour counts with
workbook hours only when source/date/facility/clock coverage matches. Current active
track counts are not necessarily unique correctly identified cyclists until review.

## Data coverage, GIS and current discrepancies

- Archive audit: **9,085 videos / 9,057.33588141 playback hours**, years2019–2026.
  There are179 archive collection/site/view/device groups; the dashboard currently
  has180 evidence rows including study-only evidence. These are not180 mapped sites.
- Study-count CSV totals5,053; workbook speed references cover14 location groups;
  saved same-video comparisons cover9 camera views /18 selected clips. Those
  workbook speed samples are not automatically the same individual riders.
- New GIS bundle: **97 records /96 named sites /32 fields**, plus one unnamed row.
  Most-recent dates cover2019,2021–2024; these are not annual video availability.
  **US17/92 Fern Park and E.Colonial Dr. have no count date.** Zero is not verified
  absence there. GIS aggregates do not include hourly bins or count duration.
- Site points are WGS84 longitude/latitude, **not verified camera positions**.
  Source Z is zero, not measured elevation. No surveyed road widths or image/ground
  correspondences are provided. Similar names are not enough to merge cameras:
  Aloma E/W, Pine Hills N/S and the two Silver Star points are distinct sites.
- **Pleasant Hill:** GIS110 bicycles /127 pedestrians; available workbook56/67 in
  121 quarter-hours =30.25h (Nov12 00:00–Nov13 06:15,2019). Scope unresolved.
- **Aloma:** GIS210 =Path191 +Sidewalk19. Path workbook covers48h; use191 for path
  comparisons, not210. This aggregate does not verify every camera association.
- **Lakemont:** GIS251 bicycles /179 pedestrians; workbook192 quarter-hours,
  May1 00:00–May3 00:00,2019 (48h), sums238 bicycles /179 pedestrians across its
  eight channels. Sidewalk bicycles125 in both; GIS roadway126 versus workbook
  bike-lane113. The13-bicycle difference is unresolved, not detector error.
- GIS path/sidewalk125 means **bicyclists**, not pedestrians. Facility shares are
  stored fractions. Raw facility/context/BLTS codes need an authoritative codebook.
  Overtaking crash estimates lack an observation period here and are not near-miss
  ground truth. Conflicting sidewalk flags and non-summing components are retained.

All96 named sites, every source field, quality flags and full97-record JSON/GeoJSON
exports are under **Overview → Archive and study evidence → Mapped study sites**.
GIS counts do not overwrite recording/workbook totals. Underlying videos and
quarter-hour workbooks are not established for every GIS record.

## What is achieved and what comes next

Working: RT-DETR/X-CLIP processing and remote execution support; organized review;
class/identity correction; assisted tracking; two-click gate timing; explicit speed
failure reasons; approximate zone-restricted interactions; quality bookkeeping;
source-backed archive and mapped-site evidence. Full tests most recently passed172
cases, with Vite build and targeted read-only browser checks.

Unresolved: exhaustive annotations, duplicate/misclassified tracks, sparse observed
trajectories, simultaneous-overlap PET labeling, real conflict-area selection,
protocol compatibility for two clicks, camera/session/facility correspondence,
GIS/workbook scope discrepancies and independent physical validation. No final
accuracy score, validated scale, physical clearance or near-miss classifier claimed.

Recommended next research step: read-only Part E diagnostics first, then explicitly
separate simultaneous overlap from sequential PET in the UI. Flag possible identity
fragmentation and stationary/queued cases for review; do not automatically merge
nearby IDs or infer lane leadership without evidence. Pilot matched aerial landmarks
on one camera only if visible same-plane features can genuinely be identified.
No new model run, metric threshold change or scale correction follows from this
briefing or the task-file review alone.

## Review of CURSOR_TASKS_CYCLESCOPE_v2.md — November 23

The design correctly separates exploratory agreement from individual-rider accuracy,
protects the main model, and requires facility/session/window matching. Part E is
useful planning, not completed work. Paper-specific counts/thresholds quoted there
have not been independently reverified for this documentation update.

Recommended amendments before using it as the current execution specification:

1. Reconcile the older four-bracket C/D protocol with the owner-requested two-click
   UI. Keep the historical pre-specification intact; record a dated amendment and
   define two-click eligibility and uncertainty prospectively. Do not quietly
   promote two-click records into P/M tiers or call them independent brackets.
2. Update completed/queued statuses and coverage. Pleasant Hill workbook56 is a
   30.25-hour source, not established48h; GIS110 has unresolved scope. The14 returned
   positive hours do not establish complete deployment enumeration.
3. Run E.5 read-only diagnostics first. Separate numeric sequential PET from
   simultaneous pixel overlap; report both denominators and occupancy durations.
   PET0 is not evidence of a physical collision in this implementation.
4. E.3 scale invariance needs an estimator-specific test. Ideal consistent geometric
   transformations can preserve collision/occupancy times, but fixed grids, thresholds,
   footprint construction, support hulls and fitting policies can break numerical
   invariance. Even anisotropic affine transforms need not change overlap times if
   trajectories AND full footprints are transformed consistently. Do not prescribe
   an expected change without specifying what the implementation holds fixed.
5. Add optional conflict polygons only as distinct, versioned geometry, preserving
   current monitoring-strip provenance. They limit screening scope, not perspective
   ambiguity. Keep physical clearance and DRAC unavailable without valid scale.
6. Flag fragmented IDs, groups and stationary vehicles before any aggregation.
   Nearby IDs within2s do not establish one vehicle or event. Leading-vehicle-per-lane
   selection requires lane assignment and a defined event protocol, and may exclude
   meaningful cyclist passing cases. Keep all original IDs and review evidence.
7. Treat borrowed TTC/PET severity cutoffs as literature context, not validated
   cyclist categories or a near-miss definition. Footprint overlap alone also cannot
   resolve occlusion or collision. Candidate-review sampling estimates screening
   usefulness, with uncertainty conditional on the sample and annotation process.
8. Aerial landmark calibration is a reasonable one-camera feasibility study if
   source dates, same-plane features, projected metres, residuals, held-out evidence
   and extrapolation limits are recorded. A held-out feature from the same aerial
   image tests internal consistency, not independent physical accuracy of that image.

C.11 is partly outdated: front-tire ground contact is now the chosen manual standard,
and the actual page code is available for inspection (no screenshot needed to
establish controls). Baxter East/West lane orientation and a usable matched
tracking/session source remain unverified by this update. Pleasant Hill then Aloma
are the active targeted sites; choosing a new Baxter run is a separate decision.

---

# Historical experiments and implementation notes

The material below preserves earlier findings and their original temporal context.
Descriptions of four-point gate brackets, video speed overlays, missing human labels
and timing-line confirmation are historical where superseded by the overview above.

# Earlier briefing — November 21, 2026

**November 21 quality update:** Model quality now reports cyclist/pedestrian
corrections against hash-verified original pipeline snapshots. After explicit
completion of both classes, assisted track/identity precision, recall and F1 are
available per video, with aggregates separated by model/settings. These quantify
agreement with reviewed identities; they are not raw-detector mAP, box-localization
accuracy or independent ground truth. Opening an object is not sufficient to score
it. Recall still depends on reviewers adding missed objects. Independent detector
scores use separate complete frame labels and original raw boxes; new labeling
sessions cover cyclist/person only. Scores with training/prior-prediction exposure
are exploratory. See the latest quality section in [HANDOFF.md](../HANDOFF.md)
for definitions, limitations and export paths. No final performance result is
claimed by this implementation update.


**Latest results:** the owner completed all 62 facility-review entries (43 match
the reference facility type, 14 do not, 5 cannot see). This retains 21 usable
manual and 21 automatic speed values; manual/automatic entries are not necessarily
distinct people. Facility-type matching leaves the Aloma and University manual
means above their separate workbook references (19.37 vs 13.58 mph; 16.98 vs 9.49).
That does not identify a scale error: exact lane/direction, session, rider and
measurement-window correspondence remain unresolved. See the latest workbook
linked in [HANDOFF.md](../HANDOFF.md). Statements about zero facility labels below
describe the earlier implementation stage; independent timing/detection labels
are still outstanding.

**Latest implementation:** speed-blind rider-facility review and multi-gate timing
annotation are available in CycleScope's Video library. The new evidence workbook
retains pooled historical comparisons and adds actual reference SD/N, human-label
status, clustered uncertainty tools, non-transit sensitivity flags, diagnostics,
candidate camera/zone mappings and manual clock checks. There are currently no
completed human facility/crossing annotations, so matched-only results remain
pending. Software availability is not evidence of speed accuracy.

The missing facility-review media has now been recovered through an explicitly
authorized CPU-only extraction (job 51936878): all 62 manual/automatic identities
have local representative-frame coverage. No new detector inference was run.
Coverage does not establish correct object identity or facility; those remain
human review tasks.

Gate distances have separate entry-confirmation and measurement statuses.
Confirmation of an entered number is not proof it was measured; uncertainty is
retained after a documented measurement. Adjacent-frame tire-contact brackets
support interpolated crossing estimates; coarse or draft-assisted annotations
remain separate. Prior-based mapping scale, unknown camera/session correspondence,
missing native speed truth and missing physical clearance geometry remain
limitations. See [HANDOFF.md](../HANDOFF.md) for exact outputs and validation.

This is the consolidated briefing to share with Claude or another research
collaborator. It summarizes the actual repository, completed analyses and current
limitations. Use [HANDOFF.md](../HANDOFF.md) for operational status. Original
versioned outputs remain evidence; where older reports conflict, the corrections
below and the November 10 video-only report take precedence. No model API or
external chatbot is needed to read or use this document.

## 1. Research objective and what is currently defensible

We study cyclists, pedestrians and vehicles in fixed-camera traffic recordings,
including cyclist counts/speeds, cyclist–vehicle passes and a pedestrian–vehicle
crossing with occlusion. The desired physical outcome is lateral passing
clearance, with TTC/PET as secondary interaction measures. Current video evidence
does not establish physical metre clearances or a validated near-miss classifier.

The strongest current evidence is **reviewed interactions, image-space geometry,
track continuity, relative image motion, and frame-relative timing**. Pixel/s is
an image-motion rate, not mph. Physical speed or clearance requires additional
metric assumptions or measured geometry. Existing approximate mph and conditional
TTC are retained as exploratory model outputs, not relabeled as validated truth.
A short TTC, small pixel gap or visually close interaction alone is not proof of
a near miss, a collision probability or a legal passing-distance violation.

## 2. Data, coverage and reference samples

- Saved full-archive audit: **9,085 video files**, **179 collection/site/view/device
  groups**, **9,057.33588141 summed playback hours**, recording years **2019–2026**.
  Groups are not necessarily unique physical locations. Repeated cameras/devices
  and uncertain aliases must not inflate the location denominator. CycleScope's
  unique-location card counts distinct location/view names, not verified geocoded sites.
- The study bicycle-count source sums to **5,053**, joined using **41 saved
  site/date/device mappings**. Some joins are ambiguous or low-score and are marked.
- The partial saved archive listing supports recording/date selection; it does not
  mean every source video is downloaded to the Mac. Combined multi-year hours
  cannot be split into annual hours from current totals without another duration export.
- The principal same-video speed comparison covers **18 selected clips**, nine
  cameras, **270 nominal minutes** (about 269.90 processed minutes): **35 study /
  32 automatic / 30 manually annotated cyclists**, with **29 usable manual speeds**.
  Similar totals do not establish accuracy: misses and extra tracks can cancel.
- **14 locations** have workbook speed references; only **nine** have the saved
  same-video comparison. Workbook observations are a separate sample, not known
  speeds of the same cyclists. Camera aliases are candidate associations.
  Silver Star has workbook references but no mapped recording.
- The passing pilot used three 30-second Colonial clips (90 unique seconds), with
  reference and sensitive detector variants. A separate one-minute Colonial
  pedestrian/car follow-up supplied the occluded crossing. This is a deliberately
  selected pilot, not a representative multi-site safety sample.

Sources: [manual results](../manual/README.md),
[archive inventory](MIOVISION_ARCHIVE_INVENTORY_README.md),
[same-video table](../manual/analysis/same_video_comparison.csv), and
[workbook references](../vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv).

## 3. Current detection and classification: what and why

CycleScope invokes the existing
[xclip_overlay_v19_colonial.py](../vision3/best/test_colonial/code/xclip_overlay_v19_colonial.py),
using the fine-tuned **RT-DETR** checkpoint
`vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt`.
The actual checkpoint classes are **bus, car, cyclist, other_vehicle, person,
truck**. A manually selectable UI class is not evidence of a trained detector class.
Weights are excluded from Git; transfer instructions are in the app guide.

The pipeline performs:

1. Fine-tuned RT-DETR detection, including **SAHI-style overlapping image tiles**
   (reference profile enables 640-pixel slices with 0.2 overlap) in addition to
   full-frame detection. This adds computation to inspect small objects.
2. **ByteTrack** identities, limited stitching and existing optical-flow/coasting
   behavior. Coasted positions are not treated as observed metric measurements.
3. **X-CLIP `microsoft/xclip-base-patch32`** classification of short track-crop
   sequences (eight frames) into bicyclist/pedestrian evidence, plus temporal
   aggregation and detector/motion/static rules. It is not an LLM chatbot.
4. Annotated clips, counts, track tables, observed person/vehicle trajectories,
   per-track diagnostics and run logs with the actual arguments.

The app reuses the saved `run_batch4.sh` static5 reference profile through
`run_batch5.parse_envv`; it does not replace the scientific rules with a new web
backend. For uploads, `--chunk-index 1` handles renamed files. Unrelated Colonial
truth is not automatically attached. Confirmed camera clock enables time-of-day
rules; without it, those rules are disabled and elapsed clip time remains usable.
Historical pilot detector overrides are documented separately; they are not all
the current upload defaults.

**Why this pipeline:** it preserves the project's fine-tuned detector and existing
behavior/temporal classification experiments. Full-frame detection alone and
appearance alone are not the same task as temporal cyclist classification.
This is an implementation rationale, **not evidence that this combination is
optimal or that it outperforms all alternatives**. New comparisons need controlled
ablations, matched clips, annotated identities and error analysis.

Known failure: a bicycle wheel was detected as a car; another car lost its track
while occluding a pedestrian. Detection/tracking failures must be separated from
geometry-based metric rejection. The removed standalone backend was a different,
simpler workload and is not the scientific baseline.

## 4. Geometry: what we have and what we do not

**Available:** image coordinates, detector boxes, frame indices, clip PTS, manual
rear-tire/contact-proxy clicks, six cyclist/car edge annotations, camera names,
recording metadata and saved learned homographies/support hulls.

**Not established for the analyzed frames:** verified road/lane/sidewalk widths,
surveyed matched ground control points, validated lateral scale, physical vehicle
body edges/footprints, camera pose/intrinsics with validated error, or reliable
pixel-to-georeferenced-world correspondences. Location names or any archive
metadata do not supply those missing frame-specific geometric correspondences.
We do not claim that every repository metadata file lacks geographic information;
we lack the verified frame-to-ground evidence needed for these measurements.

The saved Colonial calibration has H and a hull, derived from **28 car tracks /
458 boxes**. `speed_research.iccv_calibration` uses the pinned NAVER CCTV author
transformer and Mask R-CNN car observations; it is a **learned mapping**, not a
survey of this road. The downloaded JSON explicitly says
`learned_scale_not_independently_speed_validated` and sidewalk transfer unverified.
Numerical `geometry_check_passed` does not validate physical lateral accuracy.
All observed cyclist contacts in the passing sample lie outside the saved
car-support hull. Road-to-raised-sidewalk mapping transfer remains unverified.

The recorded **35-ft bike-lane / 30-ft sidewalk values are longitudinal speed-zone
lengths**, not measured lateral widths, and their matching image endpoints are
unknown. Drawn lane ends cannot be silently substituted for surveyed endpoints.
Unchanged speed under lateral-scale changes does not validate lateral clearance.
Do not invent lane widths, use typical car sizes as measured truth, or tune scale
to unrelated workbook mean speeds.

## 5. Speed calculations and their units

### Image-space motion (no metre conversion)

For observed image coordinates p=(x,y), displacement divided by frame/PTS elapsed
time gives image motion in **px/s**. A fitted image trajectory can estimate
velocity components; paired fitted velocities give relative image velocity.
These quantities depend on perspective, depth, resolution, selected contact proxy
and trajectory window. Equal px/s at different image depths or cameras does not
mean equal physical speed. Differentiating noisy points can inflate motion.
The video-only pilot exports relative image velocity and along-image-axis
components; this is not a universal pixel-to-mph estimator.

### Existing approximate physical-speed work

Manual rear-tire clicks were mapped through the saved H, and path distance divided
by elapsed presentation time was converted to mph. Robust local linear fits,
endpoint checks and sensitivity analyses were also explored. Original clicks and
published workbook mph do not receive another arbitrary half-speed adjustment.
Manual/automatic agreement using the **same H** is not independent scale validation.
Manual-seeded optical flow passed held-out drift checks on only 2/30 encounters
and did not replace the manual annotations.

The current app calls
[`metric_trajectory_speed.estimate`](../vision3/best/test_colonial/code/metric_trajectory_speed.py):

- discard coasted samples and samples outside the calibration support hull;
- split tracks at gaps over **0.5 s**; require at least **1.5 s** continuous span;
- project image contacts through H using homogeneous normalization;
- fit X/Y slopes in **one-second** local windows with sufficient observed samples;
- take the median velocity magnitude and convert presumed m/s to mph
  (`×2.2369362921`); return missing with a reason if support is insufficient.

Those units are defensible only insofar as the mapping actually establishes
metres. The app requires reviewer-supplied paired image/ground landmarks to compute
new calibrated speeds. Merely drawing facility polygons or clicking image points
does not establish scale. Imported research mph based on learned H stays exploratory.
A track's median estimated speed is **not instantaneous speed at every frame**.

Current reviewed pass-window automatic estimates: **9.709555 mph** (white SUV pass)
and **11.515719 mph** (dark-car pass), conditional on the unvalidated learned map.
Earlier Colonial group means used different windows/tracks; they are historical
comparisons, not scale-fitting targets.

The user can enter a reviewed speed with provenance. This is an override, not an
automatic model prediction; it does not change trajectory-based interaction metrics.
The optional **Show estimated speeds on video** checkbox is off by default and
shows only available track-level mph, marking estimates versus reviewed values.
It does not invent mph from pixels when calibration is absent.

## November 22 update: supported pixel candidates only

`pixel_pairing_v2` excludes unrelated bucket neighbors from the displayed candidate
list. TTC requires simultaneous usable fits with an existing-model in-zone overlap
prediction within five seconds. PET independently requires observed shared-zone
cell occupancy within ten seconds; sequential passage is allowed. No thresholds,
footprint dimensions, timing geometry, speed formulas or calibrated metrics changed.
See [full before/after audit](../reports/pixel_pairing_fix/20261122/REPORT.md).

Across 14 Pleasant Hill videos, 9,931 broad comparisons became 373 supported
candidates while preserving all 88 calculated TTC and 227 PET values exactly.
These are numeric/model eligibility results, not validated safety outcomes. Visual
checks show remaining misclassified/duplicate proposals, including a cyclist
labeled car #2758 and a person-area box labeled car #1277. Human class/identity
review remains necessary. No ground-truth near-miss claims can be made from these
examples. Missing-frame continuity remains strict; an alternative fit-count-only
experiment is documented but not activated.

## November 22 implementation update: uncalibrated interaction fallback

The website now adds a separate `pixel_interactions` path when no valid homography
is available. The existing calibrated calculation and crossing speeds are preserved.
The monitoring area is the image-clipped strip between the extended yellow lines;
the 25-foot reference is not used to convert pixels to metres.

Observed bottom-contact trajectories use actual display-order video PTS. Missing
frames and gaps above 0.20 s split continuity; coasted/interpolated/predicted samples
are excluded. Footprints are explicit image proxies: box width × 15% box height.
TTC predicts their simultaneous image overlap over five seconds using local pixel
velocity; size sensitivity is reported. PET compares shared image-grid occupancy,
including sequential passages without simultaneous observations, and requires
continuous neighboring samples to bracket exits/entries. PET search is limited to
10 seconds. Results carry sampling bounds/status, with no calibrated distance or
physical collision claim. Pixel perspective, footprint/contact error, occlusion,
grid quantization and constant-velocity extrapolation remain limitations.

`calculated`, `no_predicted_collision`, `insufficient_data`, and
`no_shared_occupancy` are distinct. These are exploratory image-space diagnostics,
not validated safety outcomes. Earlier report-specific reconstruction findings below
remain historical findings; the new fallback does not retroactively validate them.
See [implementation](../cyclescope/service/pixel_interactions.py) and
[latest handoff](../HANDOFF.md) for thresholds and verification.

## 6. Interaction, clearance, TTC and PET calculations

### Image-space passing evidence

Six existing edge-annotation frames support horizontal image gaps of
**6, 25, 54 px** for the white-SUV pass and **109, 20, 63 px** for the dark-car pass.
Thus sampled minima are **6 px** and **20 px**, each from three annotated frames.
These are horizontal image gaps, not perpendicular ground-plane distance or
continuous minimum clearance. Box-bottom/contact-proxy Euclidean distances are
separate diagnostics and must not be mislabeled as physical edges.

### Legacy learned-plane interaction routine and eligibility

The app imports [`clearance_metrics`](../vision3/best/test_colonial/code/clearance_metrics.py)
(`prepare`, `road_axis`, `pair_metrics`). It projects observed contacts, estimates
a road axis from at least two moving vehicle tracks, synchronizes observations,
and models assumed rectangular footprints. Cyclist/car lengths 1.8/4.5 imply an
along-axis alongside gate of **3.15 learned units**. Both real reviewed passes
failed this modeled alongside gate, despite **58/61** and **98/98** synchronized
samples and visible same-direction passing. The strict hull test also excludes
the cyclist positions. Rejection is not proof that no pass happened.

The legacy sampled shared-grid PET and assumed-footprint clearances remain in
CycleScope as calibration-dependent review diagnostics. **The app's legacy sampled
PET is not the repaired reviewer-supported PET described below.** The separate
November 10 report implements stricter video-only provenance/eligibility; do not
present the two pathways as equivalent or physically validated.

### Conditional time to collision (TTC)

The saved pedestrian reconstruction uses manual car contact proxies and observed
pedestrian motion, projected through unvalidated H. A constant-velocity car fit
and pedestrian motion are used to sweep assumed road-axis rectangles for common
future occupancy, with a **five-second horizon**. Footprints include pedestrian
0.7×0.6 and car 4.5×1.8 learned units. This is a conditional model of future overlap,
not observed collision timing. It assumes valid geometry, contacts, footprints and
motion through occlusion; those assumptions are not independently established.

The latest PTS-based conditional TTC is **0.371804 s**, with **0.347697–0.398111 s**
across the eligible CV sensitivity scenarios. Historical click-time reconstruction
also has an approximately 0.375-s value; preserve the different time conventions.
Neither is a validated physical TTC. A generic image distance divided by mph is
invalid. Pure image-space TTC remains unavailable without a justified projective
collision model; parallel passing should not be forced into crossing TTC/PET.

### Reviewer-supported post-encroachment time (PET)

Identify the **same physical conflict zone** and support the time the first road
user exits and the second enters. With exit bracket [p0,p1] and entry bracket
[c0,c1], the possible signed time difference is **[c0−p1, c1−p0]**, in seconds.
Positive nonoverlapping occupancy supports a provisional PET interval. Negative
intervals indicate overlap; intervals spanning zero leave ordering uncertain.
Single-frame boundary selections retain frame-time quantization. A drawn image
polygon alone is not proof that two people occupied the same physical space.

Current annotations do **not** establish both occupancy boundaries, so original-
data PET is **unavailable**. The earlier **0.294117647 was 5/17 observation coverage,
not PET**. This error is corrected; coverage never supplies PET. Occlusion may
make PET unobservable even after targeted review.

Sources: [current methods and thresholds](../reports/near_miss_next/20261110_v1/METHODS_AND_THRESHOLDS.md),
[code-path/legacy threshold audit](../reports/near_miss/CODE_PATH_MAP.md),
[repaired exporter](../pipeline/near_miss_next.py), and
[occupancy/PET engine](../pipeline/near_miss_validation_engine.js).

## 7. Completed event results and validation limits

| Unique event | Supported result | Main limitation |
|---|---|---|
| White SUV / cyclist | Reviewed pass; sampled edge gap 6 px; relative image velocity 67.981 px/s | No validated lateral scale; sampled edges only; classification indeterminate |
| Dark car / cyclist | Reviewed pass; sampled edge gap 20 px; relative image velocity 29.401 px/s | Same geometry limitations; classification indeterminate |
| Pedestrian / car | Close reviewed crossing; relative image velocity 285.299 px/s; conditional TTC 0.371804 s | Car track lost through occlusion; unvalidated reconstruction; PET unavailable; potential_conflict |

These velocity values are fitted relative image-motion magnitudes over each saved
analysis window, not cyclist physical speeds and not directly comparable hazards.
The bicycle-wheel false car and middle cyclist/no-car sequence are negative
controls. Repeated detector/scenario rows are not distinct encounters. There are
**zero validated metre clearances and zero confirmed near misses under a validated
protocol**, which does not mean no near misses occurred.

The later report audited decoded PTS (900, 899 and 1799 frames), preserved a known
one-frame car-click ambiguity, tested model/point/timing sensitivity, and checked
216 evidence hashes. Its saved verification record reports 48 Python tests,
10 JavaScript calculation tests and nine offline browser workflows. These check
implementation and provenance, not independent scientific measurement accuracy.
Current numerical near-miss cutoffs are unset. Literature-context SSAM defaults
in the methods report are not adopted as validated cyclist/pedestrian thresholds.
A count of sensitivity scenarios is not an event probability or confidence interval.

[Results](../reports/near_miss_next/20261110_v1/PROFESSOR_RESULTS_UPDATED.md) ·
[validation](../reports/near_miss_next/20261110_v1/VALIDATION.md) ·
[review package](../reports/near_miss_next/README.md).

## 8. Website, compute and implementation status

CycleScope is a local React/FastAPI review application. It provides archive filters,
clip selection, batch uploads, track/class edits, speed overrides, arbitrary paired
calibration landmarks, separately colored facility regions, interaction review and
exports. The guide uses fixed source-backed answers, **no LLM/API**. The discarded
standalone backend is not the source of scientific calculations.

New uploads default to **HiPerGator GPU through SSH/Slurm**. The Mac transfers only
the selected clip and current code snapshot, monitors the job and imports results.
An authenticated UF SSH connection is required; credentials stay in the terminal.
Submitted jobs keep running if the Mac disconnects. Deleting an active upload stops
its worker/cancels its Slurm job before deleting local files; remote evidence stays.
An SSH-tunneled GPU-node hosting fallback is also implemented.

Real smoke test **51705165**, NVIDIA L4: 36 frames, four imported tracks, pipeline
reported **51.2 s** versus CPU **411.1 s** for the same clip. Full remote wall time
was **515.9 s**, dominated by cold startup/shared-filesystem imports plus transport
and monitoring. The timed pipeline includes model setup but excludes Python import
time. Dependencies differ across machines: this is execution evidence, not a
controlled pure-device benchmark or representative long-video throughput result.
See [GPU test](../cyclescope/GPU_SMOKE_TEST.json) and
[application guide](../cyclescope/README.md).

## 9. Research directions compatible with the current evidence

These are proposals, not completed or validated findings:

- **Occlusion/identity robustness:** annotate a bounded set of visible contacts and
  track gaps; compare temporal tracking/re-identification alternatives on the same
  clips. Evaluate identity switches, observed coverage and recovery latency.
- **Video-only passing descriptors:** add time-resolved observed edge samples with
  visibility/uncertainty and facility/direction labels. Evaluate sampled image-gap
  stability within matched image regions; do not pool raw pixel gaps across cameras.
- **PET observability study:** independently review shared-zone occupancy brackets,
  report unavailable/occluded cases and inter-reviewer timing disagreement. Do not
  require metres merely to time an observable same-zone sequential occupation.
- **Geometry sensitivity/identifiability:** test what learned-plane assumptions can
  change without changing visible trajectory fit. Treat lateral scale as unidentified
  until independent evidence constrains it, rather than selecting a plausible number.
- **Detector/classifier ablations:** RT-DETR alone versus RT-DETR + X-CLIP, tiled
  versus full-frame, tracking/coasting variants, measured on fixed held-out labels
  and identical time windows. Report accuracy, failure categories and runtime together.
- **Image-motion quality analysis:** compare robust px/s fits to held-out manual
  contacts, with gap and depth/ROI stratification. This evaluates image measurements,
  not physical mph, and should preserve perspective limitations.

For any proposed study: state the identifiable quantity and units, minimum labels,
independent evaluation protocol, negative controls, runtime cost, missing-data policy
and failure criteria. Do not infer a multi-year near-miss rate from this selected
three-event sample or use unrelated workbook means as person-level ground truth.

## 10. Prompt to accompany this file when sharing with Claude

“Use this briefing as the current repository state. Propose testable research ideas
using the available fixed-camera videos, observations, annotations and pixel/time
signals. Distinguish completed findings from hypotheses. Do not assume surveyed
road widths, verified ground correspondences, calibrated physical scale, person-
matched speed truth, observable PET boundaries or a validated near-miss threshold.
Retain existing learned-map mph/TTC only as conditional baselines. For each idea,
state the research question, identifiable output/units, required extra annotations,
method, independent evaluation, negative controls, uncertainty/missingness and
compute cost. Identify what can be tested without new physical measurements and
what cannot. No invented geometry, validated metres, event probabilities or rates.”


## 11. Phase A reconciliation (November 17, 2026)

The v4 task plan now has an executable existing-evidence implementation:
`bash vision3/best/test_colonial/submit_phaseA.sh`. Outputs are unique run folders
under `vision3/best/test_colonial/exp_results/scale_validation/`, including an
explicitly INCOMPLETE workbook when ARA inputs or independent labels are missing.
See HANDOFF.md for reproduction and remaining work.

Verified saved-data totals: 18 review clips, nine cameras, 30 manual encounters
with 29 usable historical speeds, and 32 saved automatic speeds. The original
estimator reproduces all 32 automatic values exactly with the historical
full-frame support transfer. Only two pass the original car-calibration support
hull. This exposes an extrapolation limitation; it does not validate the learned
metric scale. ARA is implemented and tested synthetically, but real values remain
unavailable without a reviewer-sourced shared road axis and verified contacts.

The reference source contains 375 rider rows across 14 sites, not just site means.
Selected-site comparisons retain unmatched rider/window/facility status, separate
our-side and reference sampling uncertainty, and site-clustered descriptive
association. No matched-rider physical-speed accuracy, scale correction, detection
accuracy, valid lateral clearance or near-miss rate follows from these tables.
Independent labels, training exposure, camera pins and measured image/ground
correspondences remain required. FDOT geometry inventory is a candidate source;
no width was assumed or applied to a camera.


## 12. Independent-evaluation and geometry implementation

Phase B's minimum tools are now implemented: clean sampled-frame labeling with
predictions hidden; separate append-only labels; repeatable second-annotator
sessions; opt-in pre-tracker raw capture with hashes/arguments; and an independent
detection evaluator. A frozen set of 108 clean frames from the 18 historical clips
is ready locally. No independent labels have been completed and no corresponding
raw-detector study has run. The tools are not evidence of detector accuracy.
Training exposure remains unknown; headline evaluation excludes unknown/trained
clips and frames with unknown/yes prior model familiarity. Tracking metrics are
unavailable from isolated frames.

Phase C investigated one Colonial candidate and FDOT inventory. Neither saved
sidecars nor the owner establish an exact camera pin or independently measured
image-ground segment. No measured scale was derived. A geometry evidence gate
and template preserve these missing requirements. In response to the owner's
request for rough estimates, a separate sensitivity table multiplies historical
learned-map speeds by hypothetical factors 0.5/0.75/1/1.25/1.5. These are neither
inferred scale factors nor confidence bounds; no existing mph was corrected and
no metric near-miss calculation was enabled. No independently validated physical-
speed sample is established from which to transfer calibration. Reference site
means remain a descriptive comparison, not a calibration target.

## 13. Candidate yellow timing lines and targeted crossing review

The owner identified two yellow transverse lines on the foreground path in
`s08_pleasant_hill_path_2019-11-12_124500`, with similar markings at other sites.
Their origin and separation are unconfirmed. Direct workbook inspection found
`Bike Lane Study Counts/bicyclist speeds.xlsx` → `Path`: B3 is Pleasant Hill,
D3 is Path, F1 is “Zone Length (Feet)” and F3 is 25. All 41 Pleasant Hill rows use
25 feet. This site-specific length replaces the earlier generic 30/35-foot
suggestion; it does not establish that these visible lines are that zone or that
these camera sessions/riders match the speed workbook. No new scale was applied.
If same-path gate correspondence and actual separation are established, average
speed between gates can be measured without a full road homography. That still
does not establish lateral clearance or a general scene calibration.

Saved manual playback offsets already identify 30 reviewed cyclist encounters
across nine sites. The new CPU-only extraction wrapper pads by 20 seconds and
merges overlaps, producing 28 short clean clips (~20.77 minutes total). Pleasant
Hill's two sightings are around 813–817 seconds in the 12:45 review clip. These
observed portions are not yet boundary-crossing times. This targeted review is
preferable to processing 48-hour recordings or sampling more random empty frames
for this specific timing question. The random-frame set remains a separate
detection-evaluation sample. A gallery at `#/cyclist-clips` presents the clean
sequences, with no new detector run or replacement model. The claim that only
videos with yellow lines have study speeds is an unverified owner hypothesis.

Owner visual update (November 17): yellow lines were reported visible at Aloma,
Baxter, Daniels, Edgewater, Pleasant Hill, Rinehart/CST, West Orange/Park and
Winter Park; not observed in reviewed material at Silver Star, Carroll, Colonial,
Columbia, Lee and University. This is a sourced visual observation, not measured
gate separation or a site-wide/year-wide absence claim. See
`reports/timing_lines/visibility_review_20261117.json`. All six latter sites retain
workbook speed references; their timing endpoints might use other landmarks.

## 14. Foreground gate review pilot

Visual inspection of 12 short clips at Aloma, Edgewater, Pleasant Hill and
Rinehart/CST identified nine candidate foreground crossings among 13 saved
encounters. The other four riders use other scene regions; foreground gates and
scale must not be transferred to them. Candidate line endpoints are native-pixel
visual proposals with qualitative placement uncertainty. Broad crossing brackets
were inspected on 0.2-second sheets and mapped outward to decoded PTS frames;
front-tire contact, exact gate placement and cyclist identity remain unconfirmed.
There are no reviewed/confirmed timing labels yet. Pleasant Hill's two riders are
separate, and an extra later Edgewater rider is not treated as the original ID.

The review UI at `#/gate-review` and append-only timing exports preserve uncertainty
and distinguish candidate, reviewed and unavailable. Elapsed-time intervals combine
both crossing brackets. Physical line distances and workbook correspondence remain
unconfirmed, so these records contain no new mph, calibration or metric clearance.
See `reports/timing_lines/gate_reviews/20261118T040206Z_30818679/` and HANDOFF.md.
