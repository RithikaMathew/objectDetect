# Project handoff — November 23, 2026

## Consolidated research briefing and task-file review — November 23

`docs/RESEARCH_BRIEFING.md` is the current single collaborator-facing overview.
Updated authoritative opening covers actual RT-DETR/X-CLIP/ByteTrack pipeline,
human corrections and optical-flow proposals, two-crossing-frame gate speeds,
owner-confirmed workbook distances, equivalent detour rates, frame/FPS gate timing
versus actual-PTS pixel interactions, assisted quality metrics, GIS/workbook coverage
and remaining limitations. Earlier detailed experiments are retained in an explicitly
historical section. No duplicate LaTeX document needed; no metric code changed.

Reviewed task-file Part E as planning only. Main concerns: simultaneous image overlap
currently remains numeric PET0; two-click records do not satisfy historic four-bracket
P/M primary tiers; scale-invariance depends on exact footprints/grid/thresholds;
nearby vehicle IDs cannot be automatically merged or assigned lane leadership;
aerial-image holdout is internal consistency, not independent physical truth.
Read-only diagnostics should precede any proposed interaction changes. No new job
or research-plan implementation authorized by this document-review request.

Git branch is `main`, remote `origin` is RithikaMathew/objectDetect. Many changes and
new code/report files remain uncommitted from the ongoing session. Push instructions
provided to owner; no staging, commit or push performed. Weights/videos/environments,
local job annotations and machine-specific SSH settings are ignored. A code push
therefore does not back up local annotation data. Existing172-test/build status refers
to the preceding implementation; this update changes documentation only.

## Count timing and Lakemont clarification — November 23

Website now explicitly distinguishes archive evidence groups (currently 180 rows,
including study-only rows) from 96 geographic sites. There is no verified one-to-one
camera mapping. GIS totals have a date but no hourly bins, start/end times or duration;
do not call them daily counts. Separate workbooks can supply quarter-hour data.
Path/sidewalk and roadway subtotals in the GIS table are explicitly labeled bicycles.

Lakemont GIS ID96: 251 bicycles / 179 pedestrians; sidewalk bicycles125, roadway
(with)126. Existing `Bike Lane Study Counts/Lakemont_Pathway_655478_05-01-2019.xls`
contains 192 quarter-hour bins, May1 00:00–May3 00:00, 2019 (48h). Summing only the
8 original count channels gives bicycles238 (sidewalk125, bike-lane113), pedestrians179.
GIS bicycle251 therefore differs by13; scope/revision unresolved. Do not overwrite
source totals or treat the difference as detector error. Table source limitations now
also explicitly note limited speed/workbook/video coverage and the two undated sites.

## Mapped study-site evidence — November 23

Archive and study evidence now has two views: the existing recording/workbook
comparison and **Mapped study sites**. No additional top-level navigation is needed.
The new read-only adapter (`cyclescope/service/site_inventory.py`) validates and
reads the supplied PointZ SHP and UTF-8 DBF together, preserving source attributes,
precision, row alignment and coordinates. It supplies nested `mapped_sites` data
through `/api/dashboard`; it never joins GIS totals into recording/count totals.
If the bundle is absent or invalid, the view explains that instead of inventing data.

The bundle has **97 records / 96 named unique sites**, plus one unnamed ID 0 row.
All **32 DBF fields** are exposed in expandable records. Search, latest-count-year
and raw facility-code filters are available. JSON and GeoJSON downloads retain all
97 records, quality flags, original attributes and coordinates. GeoJSON geometry
uses longitude/latitude; source Z stays an attribute because every Z is zero.
Technical source file sizes and SHA-256 fingerprints are under source details.
No source files, annotations, classes or inference results were modified.

Latest count dates cover 2019 (26 sites), 2021 (26), 2022 (12), 2023 (19),
2024 (11), and unknown (2). These are most-recent-count dates, **not video inventory
years or a historical time series**. US 17/92 Fern Park and E. Colonial Dr. have
unknown dates; their zeros cannot establish absence. Codes remain original source
codes pending an authoritative codebook. Road attributes, pedestrian/bicycle
counts, facility/night shares, equity/context fields, and observed/estimated
overtaking fields are all retained. Estimated crash fields are not near-miss labels;
the crash observation period is not supplied. Sidewalk contradictions and differing
facility-component sums are flagged, not corrected.

### Count reconciliation and location identity

- Pleasant Hill GIS ID 26: **110 bicycles / 127 pedestrians**, date 2019-11-12.
  Available `Bike Lane Study Counts/Pleasant_Hill_Path_723248_11-12-2019.xls`:
  **56 bicycles / 67 pedestrians**, 121 fifteen-minute bins = **30.25 hours**,
  November 12 00:00 through November 13 06:15. Coverage differs and is unresolved;
  do not describe 54 as verified missing detections or assume this workbook is 48h.
- Cross Seminole Trail–Aloma GIS ID 25: **210 bicycles**, date 2019-10-30.
  Workbook facility totals are **Aloma Path 191 + Aloma Sidewalk 19 = 210**.
  Path model counts must be compared with 191, not 210. Aloma E/W are separate sites.
- Pine Hills N/S and the two Silver Star sites are geographically distinct.
  Similar names do not establish the same camera. No fuzzy automatic alias merges.
- Existing archive video/hour totals and workbook/speed references remain unchanged.

Validation for this update: **172 Python tests passed** (four existing FastAPI
lifespan deprecation warnings); Vite production build passed. Read-only live
browser checks confirmed 96 sites, Pleasant Hill's 32 fields, 11 sites in 2024,
return navigation to 180 recording-table rows, and GeoJSON retaining 97 records.
The local autoreload worker had stalled during shutdown; restarted only that
worker so the running service could load the changes. No new inference submitted.

### Current problems / what is still needed

1. **Camera calibration remains unavailable.** GIS points identify study locations,
   not verified camera positions. They provide no camera orientation, measured road
   widths or image-to-ground landmark correspondences. They cannot create a ground
   homography. Continue labeling image-space TTC/PET approximate. The user-approved
   workbook distance / yellow-line crossing-speed assumption remains unchanged.
2. **Detection and tracking review remains necessary.** Pixel-pair eligibility reduced
   9,931 comparisons to 373 while preserving 88 TTC / 227 PET values; this does not
   validate physical near misses. Misclassified boxes, duplicate identities, sparse
   observations and incomplete entry/exit coverage still affect results. See the
   November 22 sections and diagnostic reports below. No continuity thresholds were
   loosened to manufacture metric values.
3. **Ground-truth coverage must be reconciled** before claiming full-location count
   accuracy. Pleasant Hill's available workbook covers 30.25h; GIS110 has a different
   unresolved scope. Facility directions and recording/camera/date associations
   require verification. Zero GIS values and missing dates are not verified counts.
4. **Manual review is ongoing.** Review decisions support cyclist/pedestrian proposal
   correction metrics, but completeness requires reviewing full relevant footage,
   including missed objects. No final model accuracy score is claimed.
5. No HiPerGator jobs are needed for this GIS integration. Existing Pleasant Hill
   positive-hour results remain available; Aloma batch status was not rechecked in
   this update. SSH/Duo can expire and requires interactive reconnection for new jobs.



## Stable object-list height — November 22

Objects sidebar no longer divides a fixed viewport height between selected-object
editor and list. The list has its own scrollable height (65vh, clamped 420–780px;
mobile 55vh with 320px minimum). Sidebar grows to fit the editor instead of squeezing
the list. Editor remains independently scrollable, capped at 320px. Interactions
and Summary retain their existing layout. No data/review behavior changes.

## Implemented pixel candidate eligibility fix — November 22

User invoked look.md to implement the previously diagnostic-only recommendations.
Current `pixel_pairing_v2` returns only independently TTC- or PET-supported pairs.
TTC candidates require overlapping observed times, same-frame usable velocity fits,
and predicted in-zone overlap under the existing footprint/five-second model.
Coarse overlapping swept envelopes alone are insufficient. PET candidates require
observed shared in-zone footprint cells within the existing ten-second window,
without simultaneous-frame/velocity requirements. Entry/exit completeness is still
required for a calculated PET value. No metric thresholds, footprint sizes, grid,
25-foot speed formulas, calibrated branch or production continuity rule changed.
No observations fabricated, track IDs merged or classes changed.

API get_job already recomputed results, rather than serving stale saved analysis.
Frontend job GET now explicitly bypasses cache and Interactions offers Refresh
interactions. Exclusion/status messages distinguish no temporal overlap, insufficient
fits, no predicted collision and no shared conflict area. Eligibility details and
excluded-reason aggregates are present in derived JSON; excluded pairs stay outside
the unreviewed candidate list. Existing historical decisions remain stored.

Full 14-hour rerun: **9,931 -> 373 candidates**, removing 9,558 comparisons. All
**88 calculated TTC and 227 calculated PET values retained exactly** (<1e-10 s).
08:00: **692 -> 22**. None of person #3 / vehicle #1249–1259 remains; all eleven have
disjoint observed times and no shared cells. Two different #3 pairings (#1277/#1280)
remain due to observed proxy overlap/PET=0. Visual inspection shows #1277's “car”
box over the walking-person area, suggesting duplicate/misclassified detection.
#2758 also appears to be a cyclist; #538 appears to cover a small grass object.
Do not describe retained numeric metrics as validated physical near misses.
Source images and five-second clips are supplied for owner class/identity review.

Read-only continuity experiment: timestamp-gap-only grouping would change #3's
fits 164->189 and zero-fit paired 08:00 vehicles 168->134. No interpolation needed
for that experiment, but adoption changes continuity policy and is NOT enabled.
Short sequences remain real limitations (141/421 paired vehicles have <=3 points).

Report: reports/pixel_pairing_fix/20261122/REPORT.md; before_after.csv has all 14
video counts; all_pair_decisions.csv documents every original comparison and its
new inclusion/exclusion. summary.json, images/clips and continuity_review.json
provide supporting evidence. Input before metrics were rerun from a temporary
copy of the prior engine; temporary diagnostic runners are outside the repository.

Validation: 170 Python tests and frontend build passed, mocked status browser check
passed. Real GET-only browser test verified 08:00 IDs/counts, pair #10/#2758 value,
frame72385/PTS2415.248578, video navigation and Refresh interactions. Zero mutations
were allowed. In-app browser unavailable; used standalone local Playwright fallback.

## Delete individual crossing clicks — November 22

Each saved line-1/line-2 contact row now has Delete. The speed-contact API accepts
clear_line to remove only that line's active point, retaining the other point and
recording the deletion in existing before/after audit history. Clear two crossing
clicks still removes both. Speed is recomputed from remaining evidence; a detector
estimate or numeric override may still exist. Deleting a click does not assert that
the object never crossed a line. No confirmation needed for this reversible edit.

## Review UI simplification — November 22

Removed Independent labels from the normal video workflow navigation. Existing
independent annotations/evaluation endpoints and dedicated research inspection jobs
are retained; no saved labels deleted. Removed the video canvas interaction pair
connectors and their red text for both calibrated and approximate image-space
comparisons. Tracking boxes, yellow timing lines and manual contact dots remain.
TTC/PET calculations, interaction list/review decisions and exports are unchanged.

## Speed scope, independent class filters and hourly count comparison — November 22

Speed outputs/overrides are limited to cyclists and vehicles (car, truck, bus,
motorcycle, vehicle, other_vehicle). Legacy pedestrian overrides remain audit
history but never produce displayed/exported speed values; new pedestrian overrides
are rejected. Pedestrian trajectories remain available for TTC/PET and quality
review. Vehicle tracks now use the same yellow-line crossing calculations and
manual two-point corrections as cyclists, with existing equivalent-rate/geometry
limitations retained. No formula change or new guessed distance.

Review class filter uses independent checkboxes, default cyclist only. Removed
combined “Cyclists & pedestrians” option. Pedestrians have no speed tab or speed
unavailable badge. Cyclist/person quality-review scope remains unchanged.

Each source-linked hourly video's review page and library row now show Excel
full-hour cyclist count, current active cyclist IDs, reviewed IDs and signed
difference. Counts are read from the existing manifest matched by exact source
path/hour with saved manifest hash verification. No title parsing or invented
references. Full-hour difference is only shown for ready, untrimmed videos with
nominal one-hour duration (within 60 s tolerance). Short/incomplete clips show
hourly reference as context and withhold difference. Unmapped uploads explicitly
report unavailable Excel counts. Current IDs are not a certified unique-rider
count; splits and missed riders still require review. Opened/reviewed IDs do not
establish completeness. Source workbook paths are available on the review page.

Validation: 164 Python tests passed; frontend build and dedicated mocked browser
check passed (class choices, pedestrian exclusion, vehicle marking, count display).

## Uncalibrated TTC/PET fallback — November 22, 2026

Added service/pixel_interactions.py as an explicit, exploratory pixel path when
calibration is absent or invalid. Valid calibrated _analyze/clearance_metrics and
all yellow-line crossing-speed formulas remain unchanged. Pipeline is RT-DETR /
ByteTrack / X-CLIP, despite the owner's generic reference to YOLO tracking.

Zone: image clipped by inward half-planes of the two extended saved yellow lines.
This includes adjacent roadway and grass rather than only the finite sidewalk
quadrilateral. Display highlights it in Interactions. The confirmed Excel 25-foot
reference is metadata only; it never supplies a universal pixel/metre conversion.
Subjects must have observed footprint occupancy in this zone; predicted collisions
must also overlap within it. If no matching gate exists, explicit insufficient data.

Timing: actual video presentation timestamps in display order. For supported MP4
codecs with matching access-unit/declared frame counts, use sorted container PTS;
otherwise decode frame best_effort_timestamp_time with ffprobe. Cache keyed by video
size/mtime in ignored interaction_frame_times.json, plus bounded in-memory cache.
Normalize to first video PTS. Missing/invalid PTS never silently falls back to FPS.
Reject coasted/predicted/interpolated rows and invalid/missing boxes. Split at every
missing observed frame or >0.20-second gap. Manual assisted display boxes are not
scientific observations; only actual manual keyframes enter this path.

Pixel footprint assumption: detector box width × 15% box height centered on its
bottom-center contact proxy. Not physical ground dimensions. TTC uses causal local
velocity fits over 0.5 s, at least three contiguous observations spanning 0.10 s.
Swept image-axis rectangles, 5 s horizon; both axes must overlap simultaneously
inside zone. 75%/125% footprint sensitivity retained, not confidence intervals.
If overlap starts outside the zone, entry into the zone is sampled at 0.05 s.
Perspective acceleration, contact proxy error and footprint validity remain unknown.

PET: shared image-grid footprint occupancy (cell max(2 px, min(image size)/60)).
Sequential occupancy does NOT require simultaneous frames or fitted velocities.
Observed exit/entry have neighboring continuous frames to bracket the boundary;
truncated/gapped boundaries are insufficient data. Report midpoint and signed
sampling interval; interval crossing zero leaves ordering uncertain. Observed
simultaneous proxy occupancy returns 0 with explicit flag. Search window 10 seconds;
no claims about larger separations. Raster quantization and projection error are
not statistical confidence bounds. No nearest-frame substitute for shared cells.

Per-pair statuses distinguish calculated, no_predicted_collision, insufficient_data,
and no_shared_occupancy. No-prediction claims apply only to eligible observed times.
Temporally indexed pair search, motion/occupancy reused per track; UI output capped
at 2,000 pairs with truncation flag. Calculated results are prioritized when the display cap is reached; status counts cover all evaluated pairs.
JSON/CSV carry explicit mode/status; no metre distances/clearance for pixel events.
No automatic physical near-miss threshold or validated physical TTC/PET claim.

Read-only noon-hour check: 107,870 actual decoded PTS; ~0.6 s analysis after timestamp
cache. 125 temporally relevant pairs: TTC 118 insufficient / 7 no predicted collision;
PET 124 no shared occupancy / 1 calculated exploratory occupancy result. These are
availability diagnostics, NOT model accuracy or validated conflict counts. No real
annotations or review decisions were changed by verification.

Tests cover crossing, parallel/diverging movement, sequential PET without simultaneous
frames, observed occupancy, truncated/missing frames, zone exclusion, VFR timestamps,
invalid calibration fallback, calibrated-path preservation, and unchanged gate speed.
Browser fixture verifies labels, separate result states and sampling intervals.
Final verification: 161 Python tests passed; production frontend build passed;
pixel-interaction and two-click speed browser fixtures passed. Live noon-hour
GET and CSV export verified explicit pixel modes/statuses and empty metre fields.

## Speed editing: persistent lines and two current clicks — November 21

Fixed review mutation responses losing inherited camera timing lines after selecting
an unreviewed object. Responses now include the effective gate after saving without
pinning the inherited configuration into the job. Both colored lines and their
legend remain visible throughout the Speed tab, as well as during contact entry.

Removed automatic before/after navigation buttons from the speed editor. Explicit
“Mark Line 1 crossing” and “Mark Line 2 crossing” controls are independent of detector
crossing availability, including the #45 missing-line-1 case. The reviewer can seek
outside the ID's observed span to find the same rider's actual crossing; the app
does not infer that crossing from missing detections.

Active manual contacts accept only 0_crossing and 1_crossing. Legacy before/after
contacts are retired on load and removed from active state on the next save; they
are neither displayed nor used as fallback measurements. No conversion to invented
two-click labels. Clear removes all active contacts. Historical research/audit
records remain provenance, outside the active speed editor. Two clicks retain
frame-selection uncertainty, without requiring opposite-side click pairs.

Validation: focused speed/API regressions (16 passed), frontend production build,
and mocked browser test verifying both-line legend before entry, no before/after
buttons despite line-2-only candidates, two saved rows, red dots and corrections.

## Cyclist and pedestrian quality scorecards — November 21

Owner requests quality metrics derived from manual corrections, currently focusing
on cyclist/person only. Added Model quality tab and read-only per-job quality JSON
plus all-video assisted-score download. Original immutable raw_snapshot is hash
verified. Current edits never replace that baseline. New class/delete/review patches
append before/after/timestamp review_audit entries; earlier net edits can be recovered
from baseline/current state, but historical reverted edits are not invented.
Existing manual additions and merge/undo history remain available and exported.

Scorecard first reports per-class original tracks, corrected active identities,
removed tracks, merged-away IDs, class changes and separate manual additions.
No precision/recall/F1 until an owner completion explicitly covers both cyclist and
person. Older completion flags without class scope need confirmation in scorecard.
Opening objects via opened_auto does not establish correctness or coverage.
Review list defaults to both focused classes; other classes remain accessible.

Assisted metric unit is pipeline track/reviewed identity, NOT raw detector boxes.
Per final identity, at most one same-class original active proposal earns TP;
extra original proposals are duplicate FPs. Original focused proposals without a
same-class match are FP; final focused identities without an original same-class
proposal are FN. Class substitutions count FP for old class and FN for new class.
Precision=TP/(TP+FP), recall=TP/(TP+FN), F1=2TP/(2TP+FP+FN). Missing denominators
stay null. These scores depend on completed review finding misses and reflect
assisted pipeline agreement on selected reviewed videos, not independent accuracy
or unbiased archive-wide performance. Track identity merges do not validate box
localization. Aggregate sums counts only within identical detector-weight/pipeline
hashes/settings; unknown provenance stays per snapshot, not silently pooled.

Independent raw detector section reuses verified raw captures and independent frame
labels. New label sessions freeze only cyclist/person scope. Older six-class designs
remain unchanged. Explicit session selection reports precision/recall/F1 and
all-points AP at IoU0.5/confidence0.25 (not COCO mAP50–95). Headline held-out score
requires confirmed no training exposure and no previous prediction exposure;
otherwise separate exploratory score. No raw stream/complete labels => no detector
score. Evaluation CLI supports --classes cyclist person; refuses scoring classes
not exhaustively labeled. Other vehicles remain in raw files but out of focused
micro/mean AP calculations. No HOTA/IDF1 from isolated frames.

Validation: full suite145passed plus new model-separated aggregate regression
passed. Frontend build and mocked quality completion-gating/F1/download browser
checks passed, along with two-click and identity regressions. Live owner data read
only: baseline verified and net changes visible; no final score claimed for pending
review, no fake independent labels and no production completion flags written.

## Manual speed review switched to two clicks — November 21

Owner explicitly confirms the matching Excel timing-zone distance corresponds to
visible yellow lines and requests two clicks everywhere in the main object-speed
workflow. Camera config now reports owner_confirmed_excel_zone_equals_yellow_lines
when its distance is supported by the saved workbook provenance; records the owner
confirmation without inventing a survey. Original source provenance stays intact.
Extended/detour routes still have separate path-length limitations.

Main manual speed tool now asks for one selected crossing frame/front tire ground
contact at each line: 0_crossing and 1_crossing. Click the first frame on/just beyond
the line. Either travel direction works. Both autosave; after the second, average
speed uses distance divided by crossing-frame elapsed time. Selection allowance is
+/- one frame at each crossing for a timing-only range, explicitly not a verified
before/after bracket. Equal/near-identical crossing times remain invalid. Metadata
labels annotation_method=two_crossing_frames and front tire contact source.

Two-row summary, frame seeking, red markers and single-point replacement/reload
remain available. Original four-click before/after records remain unchanged under
Earlier saved before/after clicks; old speed stays usable until both new crossings
exist. New clear action removes only the two new crossing entries, preserving old
records. Existing manual protocol files and raw detections untouched. Backward API
support remains for old drafts. Automatic/coarse speed methods unchanged.
Validation: full suite138passed, plus added two-click API roundtrip/correction test
passed; frontend build and two-click save/summary/red-dot/correction/reload mocked
browser regression passed. Identity review regression passed. No real owner
annotation was generated for testing.

## Object tools separated; redundant review hint removed — November 21

Removed requested “objects shown / Choose All classes / Watch the full hour”
paragraph. Selected-object editor now has separate Class & tracking, Speed, and
Merge IDs tabs. Delete/review/start actions stay above them. Only the selected
tool's controls are shown; speed and identity fields no longer run together.
Scientific completeness caveat still applies to research analyses; removing a UI
paragraph does not establish full recording coverage.

Explained to owner: two crossing times suffice mathematically for a rough zone
average; four manual clicks bracket each crossing, verify side changes and support
interpolation/timing bounds when exact tire-on-line moment falls between frames.
Automatic estimates already require no manual clicks. No timing method or saved
annotations changed in this UI adjustment.
Validation: frontend build; mocked review/identity/speed controls and four-contact
save/correction/reload browser regressions passed. No production labels modified.

## Short crossing gaps now yield coarse estimates — November 21

Owner questioned Pleasant Hill 08:00 job16f2efafd3 cyclist #12. Its line2 crossing
is bracketed by explicit observations at frames72346/72361 (0.5005s), while line1
has consecutive observations72397/72398. Previous adjacent-frame-only rule was
overly restrictive for exploratory speed display. Read-only derivation now yields
10.0627mph, timing-only bracket range9.8241–14.1903mph using assumed25ft distance.
No owner clicks/track identity were changed or manufactured.

Automatic gate estimation now permits one unique crossing per line across short
gaps, with explicit coarse_timing/source=automatic_gate_coarse and linear-motion
assumption. Quality policy: each bracket ≤1s, positive non-overlapping crossing
time interval, combined bracket widths ≤50% of estimated transit time. Longer,
wide/overlapping or repeated-crossing cases remain unavailable. All estimates stay
exploratory; bounds concern crossing timing only, not distance/contact-point error.
Missing/coasted observations remain excluded; they are not promoted into detections.
Rows and speed editor display coarse label, gap duration and timing-only mph range.
Manual four-contact refinement is optional. Reviewed overrides retain precedence;
interaction metrics and measured calibration remain unchanged.
Validation: full suite136passed; production frontend build passed. New short-gap
regression verifies estimate/bounds and refusal of long gaps without mutating inputs.

## Review and replace saved speed clicks — November 21

Added persistent four-row summary below the video for a selected cyclist: line,
before/after, saved frame/time, X/Y and Review / correct. Shows missing entries
as Not marked. Reviewing an entry seeks its saved frame, restores the red marker,
selects that exact contact slot and enables replacement by a new click. Other
three contacts remain unchanged. Dropdown selection also seeks saved frames.
Saved markers/lines stay visible for selected objects even after Done or after
reload, on each point's own frame. Stage now captures click frame directly from
video time and defers requested seeks until metadata is available.
Validation: frontend build and mocked browser test passed four-entry summary,
red-dot pixels after Done, single-point correction, unchanged other entries and
saved-dot restoration after reload. Library/setup/tracking browser regression
checked as well. No backend or production annotations changed.

## Visible timing lines and red contact feedback — November 21

Contact marking and crossing-frame jumps now draw bold LINE 1 · ORANGE and
LINE 2 · CYAN labels on the video, with a matching legend and thicker active
line. Shared timingOverlay helper preserves the original endpoints and dashed
extensions. Click feedback is an immediate red dot with white outline and
line/before-after/save-state label. Saved dots render only on their saved frame;
old frame coordinates are no longer drawn on unrelated frames. Failed saves
retain a visibly labeled not-saved marker. Status text includes clicked X/Y and
frame. No annotation data or scientific calculations changed.
Validation: production frontend build passed; mocked contact browser test now
verifies both line legends and actual red-dot canvas pixels after all four saves.

## Crossing jump labels clarified — November 21

Replaced ambiguous “crossing area 1/2” with structured line-specific targets for
both before/after frames. Automatic targets refer to box-bottom-center crossings,
not detected front-wheel contact; gap targets say before/after gap. Human targets
say saved contact. Track-start fallback is labeled Track start. Jumping reveals
orange line 1/cyan line 2 and their dashed extensions. Manual instructions now
explicitly ask for the front tire ground contact just before/after the line.
Target mapping tests and frontend build passed; no existing contacts were changed.

## Concrete speed diagnostics, contact fallback and line extensions — November 21

User asked how missing-object tracking works and why visible tracks lack speeds.
Tracker is local OpenCV Lucas–Kanade optical flow with forward/backward consistency
and RANSAC partial-affine motion, not a second learned detector. Generated boxes
remain display proposals; explicit manual keys and uncoasted detector observations
are the automatic measurement inputs. Main RT-DETR/X-CLIP model unchanged.

Object rows now show the actual unavailable-speed reason. Analysis exports include
structured speed_diagnostics: missing camera/scale, insufficient observed positions,
missing line crossing with track frame range, missing detections with exact crossing
gap brackets, repeated crossings (jitter/reversal/pause), and invalid contact pairs.
Selected-object editor supplies action text and jumps to crossing/gap frames.

“Mark four speed contacts” works on any active cyclist ID, including model tracks.
Select last-before / first-after for each line, click the same tire-ground contact
on the current frame. Each click autosaves; incomplete and invalid drafts survive.
Both pairs must straddle their lines with increasing frame order. Wider brackets
are retained as coarse; timing bounds use their actual before/after brackets.
Human contacts override the ambiguous automatic gate selection, not detector data.
Reviewed numeric speed overrides still take precedence. Contact audit is exported;
no human contacts were created by the development agent. All derived speeds remain
exploratory and primary_eligible=false, with observed-proposal exposure apparent.

Timing lines now extend as straight image lines; setup/contact mode shows dashed
extensions and solid original segments. Crossings beyond segment endpoints count.
Observed route excursions outside the original four-endpoint convex corridor (>3
image pixels) also flag a detour. These results carry equivalent_rate=true and show
“mph equivalent” / “extended/detour”, NOT a measured physical path speed: using the
assumed workbook zone length off the marked path has unverified geometry and
unknown traveled distance. Actual detour speed needs ground-plane/path-distance
measurement. No road-plane calibration or near-miss metric is inferred by extension.
Ordinary crossing speeds are averages over the whole interval, including waits.

Read-only current-state check found examples of each missing-data reason. No owner
labels, track identities, saved original gate points or manual protocol records
were changed. Validation: 134 Python tests passed, frontend build and mocked
browser four-contact autosave/reason/list-speed flow passed; existing review and
library/timing/tracking browser regressions also checked.

## Location folders, simple timing setup, assisted manual tracking — November 21

Previous videos now appear in expandable location folders with search, chronological
names, per-video status and folder ✓/✕ with finished/pending totals. Unknown uploads
stay under Other videos until their camera view is named. Existing archive camera
folders and source-clip names supply grouping; no geographic alias inference.
“Finish video review” is explicit owner completion, separate from opening objects.
No historical review completion has been invented. Later corrections via refresh
reopen that video. Research-only jobs also have a completion control. Library
summaries cache small records by state file mtime/size; polling waits for the prior
request instead of overlapping expensive whole-library reads.

Main “Calibrate” tab replaced by “Timing lines”. Four clicks mark two endpoints
on each stripe, then save; Pleasant Hill already has its saved configuration.
Exact source directory/session and image size permit automatic reuse. Other local
uploads can choose an explicitly matching saved camera view or create a named one.
Revisions append to the registry, and per-job configurations are retained. Workbook
distance is suggested only when a saved exact camera association has one unique
zone length. Unknown distance stays empty; no mph invented. Two lines do not supply
2D ground geometry, so regions and measured calibration remain in optional advanced
setup; metric near-miss requirements are unchanged.

Drawing a missed object defaults to short forward optical-flow tracking (10 s,
user-selectable 1–30 s). Local CPU LK flow with forward/backward consistency and
RANSAC affine motion stops on feature loss/inconsistent motion. Does not change
main RT-DETR/X-CLIP model. Existing manual objects have Track forward and Clear
assisted tracking controls. New explicit keyframes discard later old proposals and
can restart tracking. Human keyframes and generated tracking_boxes stay separate;
proposals affect video display, not scientific observations or speed/interaction
measurement. Tracking can drift and needs visual checking. Read-only test on
existing manually added Pleasant Hill #4563 followed 50 frames before conservatively
stopping for inconsistent motion; production annotation was not changed.

Validation: full Python suite 130 passed; new synthetic moving-video tracking and
low-texture stop tests; registry/reuse/cache/completion tests. Mocked browser flow
passed folders, folder check marks, four-click setup, automatic tracking request
and completion persistence. Tests never write production labels or gate registry.

## Automatic yellow-line speeds and mixed-origin merges — November 21

Owner requested use of existing evidence without more annotation. Added
`cyclescope/service/gate_speed.py` and provenance-bearing registry
`cyclescope/config/timing_gates.json`. Saved latest Pleasant Hill gate is 720×480,
verified against its excerpt. Applied only to matching Pleasant Hill camera
recording directory and exact image dimensions. Reusing lines across that session
assumes a fixed view; do not transfer to other cameras. Excel 25 ft separation is
owner-assumed, not surveyed.

Automatic speeds intersect each finite gate segment with consecutive uncoasted
observations at bounding-box bottom center. Both lines must have exactly one
crossing. No interpolation across missing observations or sparse manual keyframes;
no use of display-only interpolated manual boxes. Works in either direction.
Frame timing uses source fps; exports preserve crossing brackets and a timing-only
speed bound (not a total uncertainty interval). All estimates exploratory,
primary_eligible=false. This proxy differs from manually clicked front tire.
Does not modify calibration, near-miss calculations or human timing annotations.
Reviewed speed overrides take priority; original trajectory speeds also retained.

Read-only snapshot of current 14 ready Pleasant Hill jobs: 119 active cyclist
tracks, 34 with eligible automatic speeds. This is not 119 unique confirmed riders
or a count accuracy result. Snapshot and state hashes saved to
`reports/automatic_gate_speeds/20261122T032137Z_d199d50d/results.json`.
Remaining objects show an unavailability reason. Values recalculate from current
tracks on opening/reviewing/exporting; no additional GPU work needed.

Removed speed overlay and toggle from video. Object list shows mph with source
label or “Speed unavailable”; selected editor shows reason. Mixed manual/model
identity merges now work in either direction, preserve explicit manual observations
and model observations with kept ID winning overlaps, retain originals/undo audit.
Mixed result source is `merged`; no synthetic gap observations added. User's
#4563 → #12 merge was not silently executed; the control is fixed for them to use.

Validation: 125 Python tests passed; frontend production build and mocked browser
review controls passed. No production human labels were written during tests.

## Object review, identity merges and saved speed links — November 21

Review now defaults to marking clicked objects reviewed; the checkbox can disable
this. API records `review_method=opened_auto`, distinguishing opening an object
from explicit confirmation. Do not interpret this flag alone as gold-standard
correctness for accuracy analysis. Original pipeline class and current edited
class are now labeled separately.

The selected object editor offers “Same person has another ID? Merge tracks”.
Enter the existing ID to keep. Same class and origin required; target wins on
shared frames, gaps stay unfilled, merged source is hidden rather than erased.
Original tracks and merge/undo history are retained in state and JSON export.
Undo rejects later track changes to avoid overwriting corrections. A source with
a reviewed speed must have that override cleared first; kept ID retains speed.

Saved yellow-line timings are now offered only for their exact source video.
Reviewer must select the same rider and click “Use this rider’s saved timing”.
This writes an audited speed override with measurement provenance and prevents
assigning the same measurement to two active objects. No rider match was made by
the development agent. Pleasant noon choices are dark/lower 8.46 mph and red/upper
8.44 mph, using owner-assumed Excel 25 ft separation. Coarse timing remains
excluded from primary analysis; linking does not alter original annotations or
supply ground-plane calibration for interaction metrics. “Show estimated speeds
on video” displays available track-level values; it creates no new measurement.

Validation: 120 Python tests passed; frontend production build passed. New
identity/timing tests use isolated fixtures, never production human labels.
Mocked browser checks passed for auto-review, original/current class text, timing
link, merge control and speed toggle. Expanded editor is height-limited with its
own scrolling so the object list remains reachable.

## Aloma Path 34-hour batch now successfully submitted

Scheduler recovered (scontrolUP); owner authorization unchanged. Resumed saved
batch `reports/positive_cyclist_hours/20261120T045906Z_0182c87b/` without duplicate
sources. All34positive-hour jobs accepted and registered in website, covering191
workbook cyclists, excluding14zero hours. First IDs52082946 and52082950, last
52083247. Exact chronological mapping in batch README/plan.json; _SUBMITTED,
queue_receipt.txt and website_receipt.json verified. Website names01/34 through34/34.
Two independent afterany chains limit concurrency to2GPUs. Frozen model/profile
unchanged, raw captures on, source-hour extraction inside Slurm as needed. Assumed
25ftworkbook gate distance applies only to later reviewed timing measurements;
these job submissions do not constitute speed or detection accuracy validation.
Earlier scheduler-pending markers now point to resolved submission receipt. No
completed inference claimed yet. Check existing IDs rather than requeueing batch.


## Aloma submission currently blocked by HiPerGator scheduler outage

Owner reconnected; UF SSH works and all34Aloma ZIP members were verified present.
Created durable batch `reports/positive_cyclist_hours/20261120T045906Z_0182c87b/`:
34ordered website entries, frozen code bundle, source mappings, two-chain plan.
Three additional retries finished with the same controller error; accepted0/34.
Submission retry process has stopped, with no background auto-submission pending. `sbatch` reports “Unable to contact
slurm controller (connect failure)”; `scontrol ping` reports primary atslurm3,slurm4
DOWN. This is scheduler availability, not expired UF authentication. Do not report
Aloma as queued until receipts exist. Resume the existing batch, not create a new
one: `python -m tools.queue_positive_cyclist_hours --resume
reports/positive_cyclist_hours/20261120T045906Z_0182c87b` once scheduler recovers.

Recovered the existing API child worker after a reload had stopped serving requests;
kept supervisor/port and all states/GPU identities intact. APIconfig responds again.
Normalized relative manifest paths in queue.create; earlier empty failed planning
attempt was marked_FAILED (no Slurm submission). Aloma manifest remains
20261120T045342Z_adcab351. All original Pleasant Hill artifacts unchanged.


## Next location: Aloma Path batch prepared, awaiting UF reconnect

Owner requested the same methodology for another location. Selected Aloma Path:
count workbook191cyclists (105southbound,86northbound) over34positive hours,
14zero hours excluded, dates2019-10-30/31. Speed reference26rows,mean13.5754mph,
25ftzone assumed visible-line separation under prior owner instruction.
Manifest `reports/positive_cyclist_hours/20261120T045342Z_adcab351/manifest.json`.
All34have unique nominal source-hour mappings; verify ZIP members after reconnect.
No Aloma GPU jobs submitted yet; SSH login currently expired and owner was asked
to reconnect. Resume with `python -m tools.queue_positive_cyclist_hours --manifest
reports/positive_cyclist_hours/20261120T045342Z_adcab351/manifest.json` after login.

Generalized queue helper from hardcoded Pleasant Hill to arbitrary positive-hour
manifest: selects all positive hours, no date-specific exclusion/dependency,
chronological numbering01/34 etc, duplicate-source guard, unchanged main model,
two-GPU concurrency. Corrected SpreadsheetML parser to count declared directional
channels only, excluding appended row/hour totals. Regression checks reconfirm
Aloma191,PleasantHill56,Rinehart164; generic queue orders sites and rejects duplicates.
16focused tests passed, existing4deprecation warnings. Relative CLI paths normalized.
Earlier empty planning attempt has explicit_FAILED; no jobs were submitted from it.


## Original pipeline hourly counts compared with workbook

Read all14original remote result.json files, not mutable reviewed website counts.
Original model cyclist tracks **124**, workbook cyclists **56**, difference **+68**;
7of14hour counts match numerically. These are tracks, not independently verified
unique riders; duplicate tracks/false positives/coverage mismatches remain unresolved.
Counts by hour (model/workbook):00:1/1,01:1/1,06:2/2,07:6/6,08:12/6,
09:19/10,10:21/1,12:2/2,13:1/1,14:8/4,15:9/3,16:35/15,17:6/3,21:1/1.
Largest differences are10:00 and16:00 (+20each). Raw source hashes, job mappings
and baseline summary are recorded in hourly_model_count_comparison.json and
hourly_model_count_summary.json in the batch folder. Nominal hour alignment is
still an assumption for unverified clocks. Do not present+68as measured false
positives or56/124as precision; same-rider review is still required.


## Owner visually confirmed noon pilot's two cyclists

Owner reports seeing both cyclists and describes detection as perfect. Recorded
tracks5and6 as reviewed through the normal website API. This is confirmation of
the two proposals, not exhaustive full-hour scan coverage or speed validation;
per-track correspondence to the two timing records still needs explicit matching.
Conversation-derived confirmation is saved append-only in batch owner_confirmations/.
At latest check six hours ready. Next useful review:08:00 hour, website16f2efafd3,
12predicted cyclist tracks versus6workbook cyclists. Could be false positives,
duplicate/fragmented tracks, coverage mismatch or other differences; not resolved
by count alone. Do not delete six tracks merely to force workbook agreement.


## All 14 GPU runs completed successfully; website import resumed

After owner reconnected UF SSH, verified all14current Slurm IDs via sacct:
**COMPLETED, exit0:0**, elapsed2h24m–2h36m each. Every run has `_SUCCESS`, nonempty
result/evidence/video artifacts, input SHA and frame count. Saved consolidated
`completion_receipts.json` in the batch folder. API reconnecting errors described
expired monitoring authentication, not failed inference. Resumed all14existing
website jobs via reprocess while retaining their exact remote IDs/prepared state;
no new Slurm jobs were submitted. Downloads/imports proceed two at a time.

The noon pilot's raw output has2cyclist tracks, local IDs5 and6, spanning roughly
frames105272–105450. This agrees numerically with its2study cyclists but does not
establish identity, detection recall or speed accuracy. Both need owner review.
Noon pilot13c0d9a70f and midnight11c8f6e6cd are confirmed ready locally.
Read-only browser verification loaded actual pilot, selected cyclist filter, found
exactly2cyclist rows and no page errors; writes blocked during verification.
Added object class filter (remote-source jobs default to cyclist; All classes
allows misclassification review). Main inference and immutable model snapshots
are unchanged. Frontend build passed. `import_status.json` is a timestamped-stage
snapshot, not proof all imports are ready; verify live API state before reporting.


## All 14 cyclist-positive Pleasant Hill hours now queued (latest)

Owner asked to queue the remaining13hours as well, overriding the pilot-only hold.
Batch `reports/positive_cyclist_hours/20261119T045430Z_cfc285a1/` now has fourteen
unique submitted Slurm IDs and fourteen website review entries, covering all56
workbook-counted cyclists in the positive hours. Two afterany chains cap GPU
concurrency at2; no dependency-based scientific comparisons are implied.

Pilot original51945614 failed before inference: cluster Python3.10.8 lacks
hashlib.file_digest. Fixed the wrapper to stream SHA256 in chunks; cancelled the
initial affected batch and preserved attempt1/cancellation evidence. Current pilot
is **51946202**, website ID remains **13c0d9a70f**. All14current receipts and job-to-hour
mappings are in the batch README/plan.json/_SUBMITTED. No inference completion is
claimed yet. Future source clock alignment remains filename-inferred except the
pilot's visually read first frame; assumptions are labeled.

The API now supports registered remote archive sources directly: extract only
requested hour inside Slurm, run unchanged RT-DETR/X-CLIP profile, import result
and evidence, then download original source for website review. Hash check keeps
displayed source aligned with inference; any previous differing video is backed up.
No Mac conversion/upload required for these13additional hours. Queue/website
receipts verified. 114 tests passed, four existing deprecation warnings.


## Pleasant Hill GPU pilot successfully submitted after reconnect

Owner reconnected UF SSH; resumed existing website job **13c0d9a70f** with no
re-encoding. Prepared video transferred, receipt confirmed **Slurm51945614**,
initial state **PENDING**. Remote directory
`/orange/xiangyan/rithika/vision/cyclescope_jobs/270c64844ec44a129402e1309c350358`.
Four-hour allocation allowance, one GPU, main model/profile unchanged, raw capture
on. API imports results automatically on completion; do not submit another pilot.
Latest `processing_receipt.json` and `_SUBMITTED` are in the pilot evidence folder.
No inference success or review completion claimed yet. Other13positive-hour
sources remain unsubmitted pending this pilot's review.

## Workbook-positive hour selection (latest owner instruction)

Owner requested selecting only hours with workbook cyclists. Built
`reports/positive_cyclist_hours/20261119T043938Z_84455622/manifest.json` and `hours.csv`
using `python -m tools.plan_positive_cyclist_hours`. Direct SpreadsheetML bicycle
channel parsing, midnight rollover, source workbook/inventory/code hashes.
Pleasant Hill: **14 positive nominal hours, 56 cyclists total; 17 zero hours excluded**.
Every selected hour has one nominal matching source file. Sources already hourly,
so selection needs no new re-encoding or extraction job. Camera-clock alignment
is still filename-inferred for unviewed files. This is a targeted sample, not a
whole-recording false-positive/recall evaluation. Keep all 15-minute bins within
each chosen full hour for review. Noon pilot already belongs to this selection.
No additional GPU jobs submitted before pilot review.

Pilot **13c0d9a70f** finished conversion but failed SSH preflight: UF login expired,
no Slurm ID and no GPU inference submitted. Owner was asked asynchronously to run
`bash cyclescope/connect_hipergator.sh`. After reconnect, POST
`/api/jobs/13c0d9a70f/reprocess` to resume. A verified selection receipt was adopted
for the completed 3599.262333s prepared video (source requested3599.265922s), so
retry reuses it. `media.extract` now skips encoding only when source SHA, selected
range, encoding-version and destination SHA all match; corruption/source/range
changes force encoding. Receipt and original annotations are preserved.

## Pleasant Hill one-hour end-to-end pilot submitted to website

Owner authorized the staged sequence: one-hour GPU run, human review including
missed cyclists, same-rider gate comparison, then expand if workflow works.
Website job **13c0d9a70f**, `http://localhost:5173/#/job/13c0d9a70f`.
Evidence folder `reports/pleasant_hill_pilot/20261119T042114Z_ab8022f1/` contains
source SHA, downloaded original chunk 013, plan, website receipt, review plan,
first/end sample images, and exact hourly study workbook rows/hash. Source length
3599.265922 s, 720×480. Visible start clock 2019-11-12 12:00:01 PM and sample
at offset3598 shows12:59:59 PM; intervening continuity not exhaustively checked.
Submitted through normal `/api/jobs`, target HiPerGator, raw detection capture on,
main model/profile unchanged. Snapshot/import/review use normal website workflow.
Historical initial receipt: local preparation was actively encoding with no Slurm ID.
See latest status above: expired SSH login prevented GPU submission; reconnect needed. `processing_receipt.json` records this distinction. The ignored
local HiPerGator config now sets `time=04:00:00`, matching the existing hourly
run_batch4 launcher allowance; all other defaults remain unchanged. Job progress
copy now distinguishes preparation from detection. Frontend build passed.
The count workbook lists **2 southbound,0 northbound** in noon hour (both12:45 bin),
not56. Existing two saved gate timings should be reused after explicit new-track
identity matching. No whole-site or additional-location jobs authorized for immediate
submission before reviewing pilot. GPU transport tests:11passed; existing warnings.

## Owner-authorized Excel distance assumption

Owner explicitly instructed that Excel zone length equals the visible timing-line
separation, applied across locations. `study.workbook_distance` now resolves exact
site/facility (and direction where recorded), derives a separate
`workbook_assumed_speed_mph` for saved two-line passages, and records normalized
source SHA plus assumption. Conflicting lengths remain ambiguous; multi-line gates
require full-zone boundary selection. Original event distances and calibration
speeds are untouched. Both timing UIs show the workbook-assumed result; exports
include the derived values. Pleasant Hill: 25 ft yields approximately 8.46 and
8.44 mph. Prior coarse/assisted exclusions remain. Next practical review sites:
Aloma Path (25 ft), Rinehart/CST Path (30 ft), using existing local cyclist clips.
No additional full-video inference is required for this pilot.

## Both Pleasant Hill crossings saved successfully

Verified the actual `pleasant_simple` server records after owner submission:
`pleasant_c01` has a valid geometric crossing on corrected gate
`pleasant_1795061114281`. Front-tire brackets: first 598–601, second 656–662;
interpolated elapsed time **2.015126294 s**. Both brackets are coarse (3 and 6
frame intervals); excluded from primary analysis, distance and mph remain null.
`pleasant_c02` is also saved: front-tire brackets 612–615 and 669–676, elapsed
time **2.020629276 s**. Both riders now have saved geometrically valid coarse
brackets; neither is eligible for primary analysis. No further owner labeling is
needed for this two-rider pilot. These are saved human
clicks, not a new independent verification of rider/tire identity. Original reversed
line definition remains preserved as a separate gate record.

## Pleasant Hill line-order recovery

Inspected the actual server record: first line was saved on the left, second on
right; no passages have passed validation yet. Added explicit detection and a
“Correct line order (right → left)” button. It swaps definitions only, retains
original definitions/gate ID in browser history, leaves tire clicks unchanged,
and uses a new gate ID instead of changing previous server evidence. Removed
incorrect hard-coded spatial claims about the displayed colors. Do not treat
browser drafts or saved gate definitions as completed crossing annotations.

## Pleasant Hill submit feedback fix

The owner reported brackets 612–613 / 669–671 and 598–600 / 656–659.
The simplified frontend had rejected nonadjacent frames before making a request.
It now accepts these as coarse brackets, retains exact clicked coordinates/frames,
and displays submission errors beside the button as well as in the sticky status.
Duplicate in-flight submits are blocked. Coarse labels remain excluded from primary
analysis; no frames were substituted or human records fabricated. Browser regression
uses mocked writes for coarse autosubmit and visible server validation failures.

## Simplified Pleasant Hill timing review

Open `#/pleasant-timing` (linked from the library and facility review). Two riders,
one at a time; owner draws the visible lines once and marks four tire-contact
points (last-before / first-after at each line). Browser drafts persist immediately;
completed brackets autosubmit to the append-only `pleasant_simple` protocol session.
Server validation checks geometry and frame order. No human crossings were fabricated
or submitted during development. No new inference or cluster jobs.

Distance is deliberately blank: results are seconds only. Workbook 25 ft is not
verified for these visible lines. Prior exposure is unrecorded (no blinding checkbox
or invented blinding declaration); simplified annotations conservatively set
`saw_draft=true` and are excluded from independent primary analysis. Advanced tools
remain available. Local draft recovery depends on the same browser/profile.

## Current results: owner completed all 62 facility labels

All latest `primary` records are complete: **43 yes / 14 no / 5 cannot see**, with
no missing records or unfinished drafts. Manual: 22 matched, 7 excluded, 1 unknown;
automatic: 21 matched, 7 excluded, 4 unknown. These are separate manual/automatic
entries, not 62 distinct people. One matched manual encounter lacks a usable
saved speed, leaving **21 manual and 21 automatic speed values** in the new
facility-type-matched comparisons. All records report partial/unrecorded sample
coverage, retained separately from completion under the owner's two-field policy.

Updated [workbook](vision3/best/test_colonial/exp_results/scale_validation/20261119T033403Z_17875715/results_facility_20261119T033403Z_17875715_INCOMPLETE.xlsx):
27 sheets, 18 source clips, T1 status **ok**, no spreadsheet error cells. Original
labels, speed values, models and earlier results were preserved. The first populated
export exposed a NumPy integer JSON-serialization bug; prediction limits/counts
are now native numeric types, covered by a regression check. The failed run has
an explicit `_FAILED` marker; the successful run uses a new directory.

Facility matching does not remove the Aloma/University differences. Manual means:
Aloma Path 19.37 mph (n=3) versus reference 13.58 (N=26); University sidewalk
16.98 (n=4) versus reference 9.49 (N=78). These remain conditional learned-mapping
estimates compared with separate reference populations, not person-level errors
or proof of a scale factor. Three flagged long/near-zero Columbia automatic
tracks are now unknown/excluded by the owner's review. Lee has no retained
facility-matched speeds. Association covers eight sites, excludes low reference N,
and remains descriptive. Pleasant Hill's overlapping pair remains one cluster.

T1 is finished; no further facility labeling is required now. Remaining evidence
gaps: exact side/lane/direction/session/gate correspondence, independently measured
distances, precise crossings/continuity, second-annotator checks, and independent
detector labels. The workbook remains `INCOMPLETE` for those outstanding study
stages, not because the owner's facility review is unfinished. No cluster job or
inference was run for this analysis.

## Current facility-review behavior: autosave and verified persistence

The repeated manual-save workflow has been replaced with autosave. Each rider
has its own form, cached draft and ordered server-write queue. Changes save after
a short debounce and flush on navigation; moving immediately to another rider
does not clear the earlier answers. The user's name is remembered in this browser.
Research/session controls are collapsed to reduce clutter. Selecting a facility
fills the reference-match answer deterministically; it remains editable.
The owner clarified that they fill only **Actual facility** and **In a facility
represented in the reference?** Those selections alone now complete the autosaved
record: no reviewer name, notes, or sample-stepping requirement. Name and notes
are optional and collapsed. `review_coverage` records all-samples versus partial/
unrecorded viewing separately; an unnamed reviewer is not assigned a fabricated
identity, and unnamed repeat records are not asserted to be the same annotator.

Status is explicit: **✓ Saved** means the server accepted a complete review;
**✓ Draft saved** means unfinished fields were retained, with remaining steps
listed. Drafts preserve selections even before every sample is viewed. Failed
network writes retain the browser draft and expose Retry. Notes are optional.
Draft records with missing/inconsistent selections use `record_status=draft`, `facility_status=unknown`; report and
repeat-agreement builders exclude them from completed-label analyses. Legacy
records without `record_status` remain completed records. No saved human answers
are retroactively rewritten.

The speed-blinding checkbox remains removed. New records preserve
`blind_to_speed=null` unless a client explicitly supplies a declaration, while
`speeds_hidden_in_interface=true` documents the interface behavior.

Validation: **108 Python tests pass**, frontend builds, and both browser suites
pass. The new `facility_autosave_browser.cjs` runs an actual FastAPI/file-storage
server in a temporary workspace, rather than mocking persistence. It verifies
immediate next/previous navigation, incomplete-draft storage, completed checkmarks,
reload after clearing browser storage, and network-failure/retry recovery. Its
fixture records are removed afterward; production research labels are untouched.

## Current: all facility-review sample media available (November 18, 2026)

HiPerGator connection confirmed. The owner explicitly authorized a small CPU-only
job to extract missing windows, overriding the earlier no-cluster-jobs constraint
for this file preparation. **Job 51936878 completed** without GPU allocation or
detector inference. It extracted 11 windows, 113.392 seconds total, around the
missing automatic contact samples. The 14.64 MB download replaces an attempted
500 MB transfer of five full review videos; the full-file transfer was stopped
and its partial output remains unpublished with `_FAILED`.

New collection (28 preserved excerpts plus 11 new windows):
`vision3/best/test_colonial/exp_results/scale_validation/20261119T023913Z_39e92bec/`.
The extraction receipt records checksums for all five source review videos;
they match the pre-extraction checksums. Downloaded ZIP and individual video
hashes pass, and all 11 durations match within 0.2 seconds.

Latest [media preflight](reports/timing_lines/facility_media/20261119T024143Z_5657f35e/REPORT.md):
**30/30 manual and 32/32 automatic identities have local first/middle/last sample
coverage; zero partial or missing.** All 21 frame-image requests for the seven
previously incomplete automatic identities returned valid PNGs. This establishes
media availability, not rider identity, facility, object class or full-track
continuity. Automatic candidates may still require rejection by human review.

Updated [evidence workbook](vision3/best/test_colonial/exp_results/scale_validation/20261119T024236Z_d11108a2/results_facility_20261119T024236Z_d11108a2_INCOMPLETE.xlsx)
includes the refreshed media status and 39 excerpt continuity placeholders. It
remains incomplete because human labels and independent geometry are unavailable.

Open **Video library → Review rider facilities**. No further HiPerGator command
is needed to begin labeling. Review every required image before choosing Yes/No;
ambiguous/cannot see remain valid outcomes. Existing human label events are
carried forward unchanged when the inventory refreshes. Zero actual human
labels/timing annotations were present during this recovery; browser tests
intercept saves. The audit now discovers the latest completed clip collection
and frame-serving is pinned to the collection recorded in that audit.

Reproduction (CPU job submission requires explicit authorization):

```sh
cyclescope/.venv/bin/python -m tools.prepare_facility_windows
cyclescope/.venv/bin/python -m tools.prepare_facility_windows --submit
cyclescope/.venv/bin/python -m tools.audit_facility_media
```

The first command only plans; with current complete coverage it requests no
additional windows. **106 Python tests pass** after the recovery changes. Human
labels, verified distances, and camera-clock continuity remain pending. The
older missing-media counts below describe the pre-recovery state.

## Latest: remaining research workflows implemented (November 18, 2026)

The owner explicitly authorized continuing past the missing-media stop to build
the remaining tools. This supersedes the implementation pause described below;
missing scientific evidence remains missing.

Open **Video library → Review rider facilities** (`#/facility-review`) or
**Timing study** (`#/timing-study`). The API and frontend reload existing local
development servers. No new GPU/CPU cluster jobs, model changes or calibration
corrections were made.

- Facility review covers all 62 separate manual/automatic identities (30 manual,
  32 automatic), retaining the manual encounter without a speed. Speeds and site
  means are hidden. Contact proxies and first/middle/last evidence frames are
  shown. Matching/exclusion requires viewing every required sample; incomplete
  footage remains ambiguous/cannot see. Colonial reference facilities stay
  separate. Named repeat/second-annotator sessions expose a frozen 13-rider subset
  (seed 20261118) and hide primary answers. Blinding is an annotator declaration,
  not a claim that the person has never seen older results.
- Timing study covers the 28 local cyclist excerpts. New sessions start with no
  AI-proposed lines/brackets. Multiple gates/lines carry camera/session, facility,
  lane, direction, line-identity evidence, relative-geometry evidence and separate
  distance entry/measurement statuses. Documented measurements retain their
  uncertainty. Unknown distance does not produce mph.
- Frames step by decoded PTS with keyboard arrows and zoom. Contact clicks bracket
  each crossing; interpolation checks that points straddle the actual marked
  segment. Front/rear selection applies to a whole passage. Wider-than-adjacent
  brackets and draft-assisted passages are excluded from primary timing analysis.
  Coarse values remain visible as exploratory. Occlusion/stops/uturns are flags,
  never invented contacts. Duplicate IDs/cluster entries are flagged.
- Optional saved-track overlays default off. They come from captured trajectory
  exports aligned by playback offsets, not raw detector predictions. Confidence
  is absent in those exports; the interface says so and offers an explicit
  unknown-confidence option. Their alignment still requires visual checking.
- Clock readings and scanned intervals are event records. Sampled whole-second
  clock differences over two seconds are flagged. Agreement at sampled points is
  **not proof of continuity**; full 15-minute source audits remain pending.
- All annotation writes append records under `reports/timing_lines/`; original
  labels, draft collections, detections, weights and speeds remain unchanged.
  Session JSON export includes provenance and events. CSV export separates
  crossings, passages, gates, scans, clocks and candidate repeat comparisons.

Initial generated workbook before media recovery:
[results_facility_20261119T023101Z_a4df5bbf_INCOMPLETE.xlsx](vision3/best/test_colonial/exp_results/scale_validation/20261119T023101Z_a4df5bbf/results_facility_20261119T023101Z_a4df5bbf_INCOMPLETE.xlsx).
It preserves old pooled comparisons as `*_PreT1`, adds actual reference N/SD/min/
max, source-conversion notes, overlapping-rider clusters, non-transit sensitivity
flags (30 s and <=1 mph), facility status, repeat agreement, diagnostics,
camera/zone **candidates**, and continuity status. Matched-only analysis is
**pending**, because there are zero actual human labels. No unavailable p-values,
counts or means were filled in. Lee's N=2 is excluded from new association/pooled
analysis. Bootstrap uncertainty resamples videos then overlapping-rider clusters;
the permutation diagnostic explicitly states its stronger IID assumptions.

Commands from the repository root:

```sh
cyclescope/.venv/bin/python -m tools.build_facility_report
cyclescope/.venv/bin/python -m tools.export_timing_study
cyclescope/.venv/bin/python -m tools.gate_agreement verified_speed_pairs.csv
```

The first command is also available as **Build updated evidence workbook** on the
facility page; download the latest workbook there. Each invocation creates a new
run. `gate_agreement` accepts explicitly supplied same-rider/same-window pairs,
groups overlapping riders by the supplied cluster, and reports conditional
cluster-mean Bland–Altman summaries/ratios without a scale correction. It does
not infer correspondence from timestamps or site means. Timing export currently
contains zero human records and explicit pending markers.

Validation: **104 pytest tests pass** across `tests` and `cyclescope/tests`,
frontend build passes, and the real browser test exercises facility evidence,
two-line drawing, contacts, saving and isolated repeat sessions. Browser writes
are intercepted; no fake human annotations were saved. The test found and fixed
old-session answers remaining visible while a new session loaded. `pytest` was
installed only in the Mac project venv; no shared HiPerGator environment changed.
The existing in-app browser was unavailable; standalone repository Playwright
checks were used. Existing FastAPI lifespan deprecation warnings remain.

Still required from evidence/people: actual facility labels, precise crossings,
verified camera/gate associations and distance provenance, continuity readings,
independent detector labels/raw predictions, and the missing automatic-track
footage listed below. Baxter still needs continuous local footage before passage
annotation (inspection stills cannot supply crossing times). No verified metric
clearance or automatic near-miss classification is claimed.

## T1 media preflight (November 18, 2026; initial stop, later implementation authorized)

The owner authorized implementation of the revised combined task file. T1's
first media gate has now been implemented and run locally with
`cyclescope/.venv/bin/python -m tools.audit_facility_media`.
Latest report: [T1 media inventory](reports/timing_lines/facility_media/20261119T015055Z_66da144e/REPORT.md).
The UTC run date is November 19; the local work date is November 18.

All **30 manual encounters** remain in the inventory, including the one without a
usable saved speed. First/middle/last recorded contact samples have local excerpt
coverage for all 30 manual encounters and **25 of 32 automatic tracks**. One
automatic track has partial coverage and six have none. Missing automatic IDs:
Aloma 12:45 #6; Columbia 12:00 #42, 12:15 #26/#40/#55, 12:30 #17 (partial);
Edgewater 12:45 #16. Exact playback offsets and remote review-video paths are in
`rider_media.csv` and `audit.json` alongside the report.

The tool verifies all 28 excerpt hashes against their extraction receipt, probes
actual video durations, preserves separate manual/automatic identities, and uses
recorded contact positions without displaying or exporting speed values. Automatic
frame-to-playback lookup uses `(one_based_frame - 1) / saved_fps`; it does not
change the legacy estimator's time convention. Representative-frame coverage does
not establish continuous visibility, verified contacts, facility, or camera time.

**T1 is blocked at its explicit missing-media stop.** `_FAILED` records the missing
media with hashes, not an inference crash. Exit code 2 indicates this prerequisite
is unresolved. No labels, matched-only statistics, new workbook, detector run,
remote job, model change or later timing-page work was performed. Three targeted
tests pass, including truncated media and mismatched-hash rejection.

Next: reconnect using `bash cyclescope/connect_hipergator.sh`, obtain the missing
source windows, rerun this preflight, then prepare speed-blind human facility
review. Rithika must supply human labels; never substitute AI visual proposals.
Keep Colonial bike-lane and sidewalk reference subgroups separate. Preserve all
existing uncommitted work. User authorization covers the implementation, while
the task file's evidence and human-review gates still apply.

For a single shareable methods/results/limitations briefing for research ideation,
use [docs/RESEARCH_BRIEFING.md](docs/RESEARCH_BRIEFING.md).

## Known cyclist passages and yellow timing lines (November 17, 2026)

The owner identified two yellow lines across the foreground path in
`s08_pleasant_hill_path_2019-11-12_124500`, and similar markings at other sites.
These are candidate timing boundaries, not confirmed measured geometry. The
owner has no independent separation measurement. Do not ask the owner to search
48-hour recordings or continue random-frame labels to answer this speed question.
Random-frame labels remain useful for detector evaluation, a separate task.

**25-foot provenance:** `Bike Lane Study Counts/bicyclist speeds.xlsx`, worksheet
`Path`: `B3 = Pleasant Hill`, `D3 = Path`, `F1 = Zone Length (Feet)`, `F3 = 25`.
The same 25-foot length occurs in all 41 Pleasant Hill rows (including F4/F8).
The extracted `all_reference_records.csv` retains these distances and source rows.
This is site-specific, replacing the earlier generic 30/35-foot suggestion. It
establishes the workbook's assumed timing length, NOT that these particular
visible lines, camera session or cyclists match those workbook records. No
25-foot scale has been applied to video or existing estimates. Full road width
is unnecessary for average gate-to-gate speed if the actual same-path line
separation can eventually be established; lateral geometry remains unsupported.

Saved manual observations already locate 30 cyclist encounters across nine sites.
The Pleasant Hill pair appears at review-playback offsets 813.057–816.457 s and
813.196–816.596 s, roughly inferred camera time 12:58:33–12:58:37. Those are saved
observed track portions, NOT established yellow-line crossing times. The source
review clip begins at nominal 12:45. Use playback offsets directly; camera clock
mapping is inferred and not independently verified.

`tools/prepare_cyclist_clips.py` groups sightings by clip, pads each by 20 seconds,
and merges overlaps. The first run requests 28 short clean clips covering all 30
encounters, approximately 20.77 minutes total. Pleasant Hill is one 43.54-second
clip at review offsets 793.057–836.596 s. This uses saved manual playback seconds,
not a detector search, new labels or a lighter replacement model. Scientific
model/defaults/weights remain unchanged. CPU Slurm job **51826360** performs
FFmpeg extraction; no GPU or new inference is involved. It completed successfully.
Results: `vision3/best/test_colonial/exp_results/scale_validation/20261118T032945Z_6fd7d394/`.
The folder contains all 28 downloaded MP4s, the clip index, SHA-256 fingerprints,
`reference_distance_provenance.json` (all 41 workbook distance cells), a remote
receipt, standalone gallery and media verification. All 28 durations match their
requested windows within 0.2 seconds. Three targeted tests, frontend build and a
real browser test passed; the Pleasant Hill clip loaded and sought to the saved
sighting. Existing scientific model and speed calculations are unchanged.

The website's **Video library → Watch known cyclist passages** opens
`#/cyclist-clips`, with Pleasant Hill first and all completed clips served read-only.
Watch for the same bicycle contact crossing both lines. Next annotate the two
line endpoints and actual crossing times on these short sequences; if the rider
does not traverse both, extend only the relevant saved source window. First
inspect the clips rather than launching another 15-minute or 48-hour run. Do not
claim that videos with visible lines are the only sites with speed references;
that association is the owner's hypothesis and remains unverified.

## Current status

CycleScope uses the repository RT-DETR + X-CLIP pipeline and original speed and
interaction routines. Local weights and X-CLIP assets are available. The downloaded
Colonial calibration is preserved with provenance, but its learned scale is not
independently validated. **No new training or inventory job is needed. The first live HiPerGator GPU processing test passed.**

## Scale-validation study: Phase A (November 17, 2026)

The revised `CURSOR_TASKS_CYCLESCOPE_v2.md` is internally labelled **v4**.
Implementation is in `pipeline/scale_validation/`; run from the repository root:

```sh
cyclescope/.venv/bin/python -m pip install -r cyclescope/requirements-research.txt
bash cyclescope/connect_hipergator.sh
bash vision3/best/test_colonial/submit_phaseA.sh
```

Each execution creates a new UTC/UUID directory under
`vision3/best/test_colonial/exp_results/scale_validation/`. The wrapper reads
existing results and submits CPU-only decoded-PTS/image diagnostics, not detector
inference. It never installs into the shared cluster environment. `--reuse-run
<prior-directory>` reuses a captured evidence snapshot and completed timing audits
in a new output folder. Do not infer changed detections or improved scientific
accuracy from a successful execution.

Latest report: [Phase A workbook](vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d/results_phaseA_20261118T023121Z_167f869d_INCOMPLETE.xlsx).
CPU jobs 51820833 (18 review clips) and 51821515 (nine unique originals) completed.
Together they audited 1,456,096 decoded frames, with zero nonpositive intervals,
zero intervals departing more than 5% from the median step, and zero sampled
near-duplicate pairs at the logged threshold/stride. These diagnostics do not
prove the absence of unsampled duplicate frames or validate camera clock time.
A0–A3 pass; A4 remains explicitly incomplete because ARA inputs are missing.
Workbook checks found no error cells; all 16 sheets were rendered for visual QA.

The selected scope is 18 historical review clips from nine 2019 cameras. The
reference CSV contains 375 actual workbook rider records across 14 sites;
comparisons use the selected sites, with facility/direction correspondence and
rider/window matching explicitly unresolved. There are 30 historical manual
encounters (29 usable saved speeds), and 32 saved automatic speeds. All 32 replay
exactly through the original estimator with the historical full-frame transfer
policy. Only two pass the actual car-calibration support hull. The full-frame
transfer is exploratory, not physical-speed validation. All proposed along-road-
axis estimates remain unavailable without shared-axis/contact provenance.

The workbook separates source rows, saved/replayed speeds, timing diagnostics,
scale provenance, descriptive site agreement and missing evaluation/geometry.
Bootstrap intervals are conditional on sampling assumptions; a single observation
gets no estimated our-side or difference interval. No person-level speed accuracy
or scale correction is asserted. FDOT width inventory was investigated for one
Colonial camera candidate, but no exactly matched 2019 width/plane evidence was
found or used.

Phase B's independent-labeling interface, immutable raw detector snapshots and
independent evaluation remain to implement; no detection accuracy is reported.
Phase C needs a pinned camera and image/ground features. Human review of burned-in
clocks and training-exposure metadata also remain unresolved. Scientific pipeline
defaults and model weights are unchanged. Five focused research tests pass.

## Phases B/C implementation (November 17, 2026)

Latest combined report: [results_phaseABC_20261118T025816Z_ed4845da_INCOMPLETE.xlsx](vision3/best/test_colonial/exp_results/scale_validation/20261118T025816Z_ed4845da/results_phaseABC_20261118T025816Z_ed4845da_INCOMPLETE.xlsx).
The workbook has 18 sheets; 108 sample images are verified and 160 hypothetical
speed-sensitivity rows are included. It remains INCOMPLETE for missing independent
labels/raw captures, ARA axis/contact inputs and matched measured geometry.
Validation: 38 service tests (including capture integration), 15 research tests,
frontend build, browser labeling workflow and clean-sample restoration passed.

Phase B tools are implemented: separate independent-labeling screen, frozen
three-temporal-stratum sampler, append-only labels, second-annotator sessions,
optional pre-tracker detector capture (default off), immutable original-output
snapshots and model/code/input/argument provenance. The evaluator is
`tools/detection_eval.py`; the safe join is `tools/export_independent.py`.
Detector capture is post-confidence/SAHI/NMS and pre-tracker/X-CLIP/rules; it does
not change those settings. Capture integration is fixture-tested, not yet run in
a real GPU study. No new detector inference or training was launched.

CPU Slurm job **51823177** extracted **108 clean images from 18 clips**. The frozen
study is `vision3/best/test_colonial/exp_results/scale_validation/phaseB_20261118T024431Z_126f9dd5/`.
Its `_SUCCESS` records all image hashes; `sessions.json` maps clip/job/session IDs.
Open Video Library entries tagged **Independent labels** to annotate. Imported
research entries have no full video or predictions. Local images and labels live
under ignored `cyclescope/data/jobs/`; back up completed labels separately. The
tracked `frozen_sessions.json` and `tools/restore_independent.py` recover the clean
sample and original session identities from retained remote frames after checkout,
without overwriting existing labels. Restoration into a fresh test folder passed. Source videos and remote extraction evidence remain on
HiPerGator. Annotator name `primary` is a placeholder, not a claim that labeling
has been performed. The old frozen `othervehicle` alias maps explicitly to
`other_vehicle` on export.

No independent complete labels or corresponding raw captures exist for the study,
so detection accuracy, IDF1/HOTA and second-annotator agreement remain unavailable.
Training exposure is unknown. The evaluator refuses assisted tracks/missing raw
frames; confirmed untrained/unexposed frames are required for headline results.
All-points AP is explicitly distinguished from COCO AP; intervals bootstrap clips.

Phase C investigated FDOT RCI and the saved Colonial sidecars: no readable GPS,
exact camera/2019 segment match or independently measured visible length was
established. The owner confirmed having no camera pin or matched distance.
`tools/geometry_check.py` enforces those evidence requirements. There is no
independently validated speed sample to borrow a calibration from. On the owner's
request for rough estimates, `tools/scale_sensitivity.py` provides hypothetical
0.5/0.75/1/1.25/1.5 scale scenarios, preserving saved speeds and avoiding any
calibration or near-miss claim. These factors are not an uncertainty interval.
`tools/build_study_report.py` builds a fresh combined workbook with all missing
phases explicitly marked. See cyclescope/README.md for commands and labeling steps.

## Start and use CycleScope

From `/Users/rithika/Desktop/objectDetect`, run `bash cyclescope/start.sh` and open
http://localhost:5173. The launcher starts missing services and reuses running
CycleScope services on API port 8000 and frontend port 5173. Stop manually started
services in their terminals before restarting after code/dependency updates.
An unrelated port occupant is reported, not terminated.

[Application workflow](cyclescope/README.md) documents clip selection, batch uploads,
review, exports and setup. [HiPerGator transfers and remaining inputs](cyclescope/HIPERGATOR_NEXT_STEPS.md)
contains commands with GatorLink `rmathew1`. Dependencies, model weights, uploads
and build outputs are excluded from Git; a fresh checkout needs setup and weights.

## HiPerGator integration update

Analyze now supports **HiPerGator GPU (Slurm)**. Run
`bash cyclescope/connect_hipergator.sh` on the Mac and complete UF login/Duo, then
use **Check GPU connection**. Only the selected clip and a scientific-code snapshot
are transferred. The service submits to Slurm, stores the remote ID/receipt,
monitors queued/running states, imports CUDA-confirmed tracks and offers cancellation.
Connection loss does not trigger CPU fallback or a fresh submission. Saved active
remote jobs resume monitoring after an API restart. Remote folders remain retained
when local videos are deleted.

Settings default to the original `xiangyan` account/QOS, `hpg-turin`, existing
`yolo_env` Python and RT-DETR weights. `cyclescope/hipergator.example.json` documents
those defaults; ignored `hipergator.local.json` can override them. Credentials stay
in the terminal via a dedicated reusable SSH session. UF authentication succeeded. Slurm job **51705165** completed on an **NVIDIA L4**;
36 frames and four tracks returned successfully to the Mac. The completed test
is available in Video library as **GPU connection test — 36 frames**.

Fallback hosting is implemented with a small deployment archive, built frontend,
single-port API/static serving and `cyclescope/host_hipergator.slurm`. It runs inside
a GPU allocation and is accessed from the Mac through an SSH tunnel. Complete
setup/transfer/tunnel instructions are in the HiPerGator guide. It is session-based
hosting, not a persistent public site.

Verification: 30 CycleScope Python tests passed; frontend build, GPU UI fixtures,
navigation regression and an extracted hosting-archive startup passed. The archive
served the UI, 180 dashboard entries and help sources on one port. The real GPU smoke test now also confirms Slurm execution, CUDA inference and
result download using the existing cluster environment. See
[GPU_SMOKE_TEST.json](cyclescope/GPU_SMOKE_TEST.json): pipeline-reported runtime
51.2 s versus the earlier CPU 411.1 s (about 8× for that timed portion). Full remote
wall time was 515.9 s, with 482 s allocated job elapsed; cold shared-filesystem
imports/startup dominated. No end-to-end speedup is established for this tiny clip,
and cluster/Mac dependency versions differ. This is execution evidence, not count,
speed accuracy or representative long-video throughput validation.

## Latest application results

- Removed the duplicate backend; HTTP/storage service imports the existing scientific routines.
- Fixed upload inference with explicit `--chunk-index 1`, preserved reference rules,
  and prevented unrelated automatic Colonial truth loading. Runtime pins Supervision
  0.25.0 and one OpenCV 4.11 distribution; optional PyAV is unnecessary.
- Dashboard uses 179 archive groups, 9,085 videos and 9,057.33588141 summed playback
  hours across 2019–2026. It joins 41 study mappings / 5,053 bicycle counts, nine
  saved same-video speed comparisons and all 14 workbook reference locations.
  Silver Star has an additional reference-only row. Unknowns stay blank with reasons;
  combined-year hours are not invented per year. Camera aliases remain unverified.
- Review controls stay visible above scrolling lists. Selected drawing classes,
  video deletion, per-object speed edits, calculated-speed restoration and audit
  exports are supported. Overrides do not change trajectory interaction metrics.
- Clip sliders/presets select elapsed video intervals; the optional confirmed camera
  clock enables time-of-day rules. Two local processing workers are the default.
- Calibration supports arbitrary paired landmarks and separately colored named
  facility polygons. Regions label facilities; image clicks do not create metres.
- Ask CycleScope is a fixed source-backed local guide, not an external LLM.

`cyclescope/INFERENCE_SMOKE_TEST.json` records a real 36-frame CPU inference:
411.1 seconds, four imported tracks, no duplicate Objective-C warning. This validates
execution only, not study counts, full-video performance or speed accuracy. Longer
inference belongs on the existing HiPerGator GPU workflow. The prior verification
record is 19 CycleScope Python tests, frontend build, isolated Chrome workflows
and dashboard source audit. Cleanup verification also passed 19 CycleScope tests, 48 research Python tests,
10 JavaScript calculation tests, the frontend build, dashboard audit and
`git diff --check`. No Git candidate file exceeds 50 MB.

## Current scientific results and corrected interpretation

The latest offline package is [reports/near_miss_next/README.md](reports/near_miss_next/README.md).
Use its [results](reports/near_miss_next/20261110_v1/PROFESSOR_RESULTS_UPDATED.md),
[methods](reports/near_miss_next/20261110_v1/METHODS_AND_THRESHOLDS.md),
[review instructions](reports/near_miss_next/20261110_v1/RUN_AND_REVIEW.md) and
[validation record](reports/near_miss_next/20261110_v1/VALIDATION.md).

- Three unique reviewed interactions: two cyclist passes and one close pedestrian crossing.
- Selected cyclist image gaps: 6 px and 20 px, each from three annotated frames.
  These are neither continuous minima nor physical lateral clearance.
- Pedestrian conditional TTC: 0.371804 s; conditional CV sensitivity range
  0.347697–0.398111 s. It depends on an unvalidated reconstruction/footprint model.
- **0.294117647 is 5/17 observation coverage, not PET.** Earlier handoff/report
  claims calling it PET are superseded. Occupancy-based PET remains unavailable
  without supported entry/exit boundaries in the same physical conflict zone.
- No validated metre clearance or confirmed near miss under a validated protocol
  is established. This does not establish absence of near misses or a population rate.
- The wheel labelled as a car remains an excluded false detection. Repeated detector
  and smoothing scenarios are not separate physical encounters.

The November 10 validation record reports 48 Python tests, 10 JavaScript calculation
tests, nine offline browser checks and 216 unchanged evidence hashes. It is a saved
verification record, not a claim of newly rerunning browser analysis during cleanup.
Original returned reports remain historical evidence and may contain superseded interpretations.

[Manual speed results](manual/README.md) retain 18 same-video clips across nine cameras:
35 study / 32 automatic / 30 manual counts, with 29 eligible manual speed encounters.
Manual and automatic speeds share a learned camera mapping; agreement does not
independently validate scale. Workbook references use a separate sample and must
not be treated as person-level truth or used to fit camera scale.

## Downloaded calibration and remaining inputs

`cyclescope/data/calibrations/colonial_north/calibration.json` was downloaded from
the `ADAPTIVE_SPEED_manualmatch_20261026_233356/s03_colonial_north` run.
Adjacent `source.json` records its remote path and checksum. It contains H and a
support hull from 28 car tracks / 458 boxes. It explicitly labels learned scale
unvalidated and sidewalk transfer unverified. Image dimensions and measured
landmark pairs are absent. Copying it does not automatically apply it in the UI.

No retraining, detector sweep or repeated inventory audit is needed now. Retrieve
only selected source videos and their matching camera/resolution calibration and
run provenance when needed. Long clips can use the existing GPU workflow. A
per-video duration export is only needed to resolve combined-year hour splits.
Physical metre clearance still requires defensible lateral geometry and visible
object-edge evidence. Targeted pedestrian occupancy review may support PET; if
occlusion prevents it, keep PET unavailable or bounded with its assumptions.

## Repository cleanup and working preferences

The November 16 cleanup consolidated transfer instructions, removed obsolete root
task prompts, the transient terminal transcript and an empty root npm lockfile,
and excluded local dependency/build/upload directories from Git. Per-experiment
results, original workbooks, annotations, source data and scientific programs are
retained because they document distinct evidence. See
[cleanup manifest](reports/maintenance/cleanup_20261116.json). Removed files and
pre-edit summaries are backed up outside the repository at
`/Users/rithika/Desktop/objectDetect-cleanup-backup-20261116`.

Pre-existing code edits and deleted presentations were not reverted or staged.
No commit or push was performed. Keep video experiments at most 15 minutes,
prefer shorter clips, and do not contact MetroPlan. Prefer autonomous follow-through
and concise explanations; preserve original inputs and evidence.


## Processing-video deletion repair

Video library Delete now offers **Stop processing and delete** for active uploads.
Cancellation stops local subprocess groups (including FFmpeg), cancels queued
futures, and interrupts GPU polling/transfers. Remote cancellation locks against
submission and writes a cancellation marker so an interrupted submit cannot later
launch a job. Local files remain intact if remote cancellation fails. Old orphaned
local workers are matched to the exact selected input path and stopped during
deletion. This does not remove original research videos or retained remote evidence.

## Five additional timing-line inspection locations

The owner requested frames for Baxter, Daniels, Silver Star, West Orange/Park and
Winter Park. CPU job **51828112** extracted **14 clean stills in six views**:
three each for Baxter, Daniels Path, West Orange Path and Winter Park Rd Speed
(2019 hourly sources; requested offsets 10/30/50 s), plus one original archived
camera JPEG each for Silver Star North/South (May 10, **2022**). No 2019 Silver
Star camera footage was found in the checked archive listing; these 2022 views
must not be presented as the speed-workbook session or proof of 2019 geometry.
Other camera/site aliases also remain candidates, not individual/session matches.

Open **Video library → Inspect timing lines · five locations**, route
`#/timing-line-frames`. Each view opens in Independent labels as a read-only
inspection, with no boxes/save/labeling requirement. All 108 original evaluation
frames, frozen sampling designs and existing annotations are preserved. Purposeful
inspection designs are explicitly ineligible for independent detection evaluation;
API labeling and evaluation export reject them.

Results: `vision3/best/test_colonial/exp_results/scale_validation/20261118T034348Z_2bcab894/`.
`timing_frame_index.json` records source paths/archive members, years, image
indices, native dimensions and restorable job/design metadata; `_SUCCESS` records
all 14 image hashes. Inspection indices are not native video frame numbers.
`tools/prepare_timing_line_frames.py` reproduces extraction in a fresh run;
`tools/restore_timing_line_frames.py RUN_FOLDER` restores retained images from
HiPerGator after checkout without overwriting annotations. Fresh-folder restore
passed. The images are excluded from Git; retain the run metadata and remote files.

Visual inspection of initial stills: clear yellow transverse markings are visible
in Baxter (road), West Orange (path) and Winter Park speed view (road). Daniels
has substantial tree shadows; an exact pair is not confidently established.
No clear yellow timing-line pair was identified in the two 2022 Silver Star
stills; that does not prove absence elsewhere or in the speed-study recording.
None of these observations establishes measured separation or workbook endpoint
correspondence. Browser check passed for six previews, Silver Star year warnings,
opening the independent inspection and switching images. Eighteen targeted tests
and frontend build passed; no detector run, model replacement or scale change.

## Owner's timing-line visibility review — November 17, 2026

The owner reports yellow lines visible at **Aloma, Baxter, Daniels, Edgewater,
Pleasant Hill, Rinehart/CST, West Orange/Park and Winter Park**, and not observed
in the reviewed material at **Silver Star, Carroll, Colonial, Columbia, Lee and
University**. “Caroll” was normalized to the repository's “Carroll”. Record:
`reports/timing_lines/visibility_review_20261117.json`, retaining the original
statement, reviewer/source, scope and unconfirmed-distance fields. This owner
review supersedes the earlier uncertainty about Daniels line visibility; it is
not an independent measurement or a claim about all years/cameras at a site.
Silver Star supplied imagery is from 2022 and is not matched to the speed study.

Both research galleries now display the owner's visibility review per site.
Existing frames, labels, workbook records, models and speed estimates are
unchanged. The six sites without observed yellow lines still have workbook speed
records; absence of visible yellow paint does not establish absence of a timing
zone (other landmarks may have been used). Prioritize the eight visible-line
sites for identifying image endpoints. Four of these already have short cyclist
clips: Aloma, Edgewater, Pleasant Hill and Rinehart/CST. The other four currently
have inspection stills; finding cyclist passages there remains a separate step.
No distances have been assigned to the markings and no calibration enabled.

## Candidate timing gates and crossing brackets — November 17, 2026

Continued with Aloma, Edgewater, Pleasant Hill and Rinehart/CST. Reviewed their
12 short clips (13 original encounters) on clean context and 0.2-second contact
sheets, with native stills. Four foreground candidate line pairs are recorded in
native 720×480 pixels, with qualitative placement uncertainty (~3–5 pixels),
explicitly unconfirmed. **Nine encounters have broad visual candidate entry/exit
brackets; four are unavailable for those foreground gates.** Bracket times are
mapped outward to decoded presentation-timestamp frame indices. They are not
frame-precise or independently confirmed front-tire ground-contact truth.

Four riders use another scene region: Aloma's second 12:45 encounter is on the
road rather than the marked foreground path; Edgewater's 12:30 and both 12:45
encounters are across the road rather than at the foreground gate pair. Additional
far-side markings may exist at Edgewater, but require a separately identified
pair and plane/facility correspondence. Do not transfer foreground gates or
workbook distances to these riders. Edgewater's first 12:15 clip also contains a
later rider around 29–30 seconds; that rider is not the original encounter near
20 seconds and must not be silently merged into it.

Open **Video library → Review candidate line crossings**, `#/gate-review`.
Pleasant Hill opens first with separate records for its dark/lower-path rider and
red/upper-path rider. The screen shows candidate overlays on exact decoded stills,
frame stepping, gate redraw (left endpoints then right), entry/exit before/after
frame brackets, a reviewer name and an explicit confirmation. Save appends a
separate timing record. Changing geometry/timing invalidates confirmation. Unknown
or unavailable crossings can be recorded with reasons. No physical distance,
mph, homography or near-miss result is inferred, even when crossings are reviewed.
The API ignores attempts to submit a speed or confirmed distance. Frames are
cached only under ignored local data. Frozen detection labels remain untouched.

Prepared collection:
`reports/timing_lines/gate_reviews/20261118T040206Z_30818679/`.
It contains immutable `collection.json`, `_SUCCESS`, video hashes, decoded PTS,
candidate pixel lines, separate cyclist IDs, and retained contact-sheet evidence.
A source timing CSV is under
`exports/20261118T040617Z_45842e7b/gate_crossings.csv` (13 rows; 9 candidates,
4 unavailable; zero reviewed/confirmed rows). Each export has input/output hashes.
Rebuild a candidate collection with `python -m tools.prepare_gate_review`;
export latest append-only reviews with `python -m tools.export_gate_reviews`,
using the CycleScope venv. The candidate brackets in the preparation script are
explicit Codex visual proposals, not new model predictions or human ground truth.

Validation: six gate-review tests, five runtime-regression tests, all 38 service
tests, frontend build and real-frame browser interaction passed. The browser
intercepts its save request; no synthetic reviewer record was written into real
research data. No HiPerGator/GPU run or new inference was necessary this turn.
The next human task is to check/correct the draft wheel-contact brackets and gate
placements; measured separation/workbook correspondence still needs evidence.
