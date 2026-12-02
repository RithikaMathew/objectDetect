# CycleScope

**Share the same workspace with your professor:** [simple shared-review instructions](../docs/CYCLESCOPE_SHARED_REVIEW.md).

Video storage, offline clips and professor access: [deployment guide](../docs/CYCLESCOPE_HOSTING.md).

Review UI for this repository's RT-DETR + X-CLIP pipeline. The old `backend/`
implementation and its duplicate speed/near-miss formulas have been removed.
`service/` provides storage and HTTP transport; scientific calculations import the
existing repository modules directly.

Current methodology and results: [research briefing](../docs/RESEARCH_BRIEFING.md)
(read its latest current-implementation section first). Operational history:
[HANDOFF.md](../HANDOFF.md).

Interaction review now defaults to the whole image when no timing lines or saved
outline exist. Scope controls are optional Advanced settings. Assisted image paths
and **estimated TTC/PET** run automatically with at least two usable anchors per
object; inferred boxes are dashed. Estimates remain separate from observation-only
results, calibrated calculations and manual review decisions. No conflict or missing
passage boundaries can still prevent a numeric value. Simultaneous image overlap is
not sequential PET. These estimates do not provide physical speed or a validated
near-miss probability. Crossing speeds retain the existing two-click workflow and
require a supported physical line separation.

Run from the repository root (existing environment):

```sh
bash cyclescope/start.sh
```

The launcher starts missing services and reuses matching running services on
8000/5173. It reports unrelated port conflicts. For a fresh checkout, first run:

```sh
python3 -m venv cyclescope/.venv
cyclescope/.venv/bin/python -m pip install -r cyclescope/requirements.txt
(cd cyclescope/frontend && npm install)
```

Restore the checkpoint using [HiPerGator setup](HIPERGATOR_NEXT_STEPS.md).
The default checkpoint path is `vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt`;
`DETECTOR_WEIGHTS` can override it.

Open http://localhost:5173. `PIPELINE_PYTHON` can point to your existing inference
Python environment with Torch, Transformers, Supervision, Ultralytics and cached
`microsoft/xclip-base-patch32` assets. Inference logs and the exact command are
saved in each video's `inference/` directory. Missing weights cause an explicit
failure, never a fallback to another detector. The fine-tuned weights have now been downloaded to their default local path.

- **Dashboard:** the full-archive inventory adds 179 site/view/device groups,
  9,085 videos and 9,057.34 measured playback hours across 2019–2026. Study counts
  join by the saved site/date/device mapping; the nine available same-video speed
  comparisons join through the camera mapping. One table shows counts, hours,
  devices, dates, speed samples and missing-data reasons. Multi-year groups retain
  combined duration rather than inventing per-year hours. Dates come from the
  partial saved archive listing, not the filesystem modification dates. Recording
  and date selectors guide local uploads; remote archive entries do not stream.
- **Detection:** calls `vision3/best/test_colonial/code/xclip_overlay_v19_colonial.py`
  directly, with the reference profile parsed from `run_batch4.sh` (static5).
  This retains SAHI, tracking, stitching, X-CLIP and detector/motion/static rules.
  Supply the video recording start to enable the existing time-of-day rules;
  without it, night-specific and short-night rules are disabled explicitly.
  The original upload is used for inference, not its browser transcode.
- **Speed:** calls `metric_trajectory_speed.estimate` with its existing defaults:
  at least 1.5 seconds of continuous calibrated observation, a one-second local
  fit window and no coasted samples. Every object row shows its speed or N/A
  with a reason. Explicit manual keyframes are observations; display interpolation
  never becomes measurement evidence. Speeds are estimates, not validated truth.
- **Interactions:** calls `clearance_metrics.prepare`, `road_axis` and
  `pair_metrics`, including footprint clearance, collision TTC and sampled PET.
  The existing routine needs two moving vehicle tracks to establish the road axis.
  Missing eligibility is shown, not replaced with invented metrics. Candidates
  are not automatically labelled near misses; the repository adopts no automatic
  threshold. Confirm/reject decisions remain available.
- **Calibration:** four or more arbitrary paired image/world landmarks in metres,
  fit with the same `findHomography` approach as `metric_trajectory_speed.run_source`.
  Add unlimited named facility polygons with three or more vertices. Regions label
  facilities; they do not establish metric scale or independent ground planes.
  Raised/sloped surfaces require separate measured calibration before trusting speed.
- **Corrections:** drawing creates the chosen class. Extending a selected manual
  track is an explicit checkbox, with the track and class shown. Edits recompute
  results through the repository routines. Legacy standalone detections have no
  eligible scientific observations; reprocess an unedited legacy video or upload
  a new copy when review edits must be preserved.
- **Deletion:** previous videos can be deleted with an inline confirmation. This
  removes only that upload and its job directory; repository evidence stays intact.
  Active jobs can be stopped and deleted: local subprocess groups are terminated,
  and submitted GPU jobs are cancelled through Slurm before local files are removed.
  If GPU cancellation cannot be confirmed, files remain available for retry.

Data defaults to `cyclescope/data/jobs` independently of the launch directory.
Override with `DATA_DIR` for an isolated review/test session. Storage is local JSON,
with serialized mutations; this development service has no authentication.

Build: `cd cyclescope/frontend && npm run build`.
Tests: `cyclescope/.venv/bin/python -m unittest discover -s cyclescope/tests`.

Transfers and missing inputs: [HIPERGATOR_NEXT_STEPS.md](HIPERGATOR_NEXT_STEPS.md).

Review tabs, object actions, interaction decisions and summary downloads remain above separately scrolling content. Calibration lists clicked image coordinates in pixels separately from measured ground coordinates in metres; named regions retain distinct saved colors.


### Clip selection, batches and camera clocks

Choose multiple local videos, preview each file and set its start/end with sliders.
Presets select the first 10 minutes or last 15 minutes (clamped to shorter files).
The service validates against the actual probed duration, decodes the selected
interval and resets the review timeline to zero. Original-file offsets are retained
in job metadata and exports. This selection needs no real recording-clock time.

A filename can offer an inferred session/chunk clock hint. It is never enabled
silently. The optional recording-clock disclosure requires reviewer confirmation;
creation metadata is not treated as verified capture time. The selected clip's
start offset is added to a supplied clock before applying day/night rules. Missing
clock time disables those rules, not ordinary clip selection.

Uploads enqueue independently and a bounded executor processes two jobs concurrently
by default. Set `PROCESSING_WORKERS=1` through `4` before starting the API to change
that limit. Use one API process; each process otherwise owns its own worker pool.
The dashboard polls the job list so a batch need not wait on an individual review
page. This is an in-process development queue, not a durable cluster scheduler.

### Reviewed speeds and interaction evidence

Select an object and open **Edit speed** to save a nonnegative mph value and a
measurement/reason. A reviewed override is labelled in the object list. Calculated
speeds, override history and reasons remain separately available in JSON/CSV.
Restore calculated speed removes the active override. Overrides never alter the
observed trajectory, TTC/PET or clearance calculations. Reprocessing reviewed
objects requires a new upload so review values cannot migrate to unrelated IDs.

The interaction panel separates observation-only timings from reconstructed
estimates, with Keep/Dismiss decisions and a manual possible-near-miss flag.
Calibrated center distance/clearance are available only when supported. Estimated
image-space TTC/PET never supplies physical clearance or speed. These are
screening/review candidates, not validated automatic near-miss labels.

Ground X/Y are measured metre coordinates in a reviewer-chosen ground coordinate
system, not image pixels. The first landmark defaults to the arbitrary origin
(0,0); other coordinates need measurements and are not guessed. **Save regions
only** works without metric calibration and does not produce metric speeds.

### Dashboard source audit

**Only locations with bicycle counts** excludes unavailable counts and keeps valid
zeros. The dashboard exposes source SHA-256 fingerprints and uncertain mapping
notes. Run `cyclescope/.venv/bin/python cyclescope/scripts/audit_dashboard.py` to
rebuild `DASHBOARD_DATA_AUDIT.json`. It checks every inventory video/hour/year value,
41 mapped study sessions, all nine speed comparisons and all 14 workbook references against saved source files.
This is source consistency checking; it does not independently validate the original
study measurements or remote video duration audit.

Browser regression checks use an isolated synthetic-inference server:
`cyclescope/.venv/bin/python cyclescope/tests/browser_server.py` (port 8001), Vite on
5173, then `NODE_PATH=/path/to/playwright/node_modules node cyclescope/tests/browser.cjs`.
Synthetic inference exists only in that test server and is never used by the app.

## Runtime repair and workspace update

Run `bash cyclescope/start.sh` to reuse the existing API/frontend or start them on
8000/5173 without duplicate listeners. Failed uploads have a retry action. The
adapter always supplies `--chunk-index 1` for upload/clip filenames, prevents
unrelated automatic Colonial truth loading, and saves unbuffered inference logs.
Dependencies use Supervision 0.25.0 (the required ByteTrack API) and a single
OpenCV 4.11 distribution. Optional PyAV is not used by this OpenCV-frame pipeline.

The workspace now distinguishes all **14 workbook reference locations** from the
**nine saved same-video comparisons**. The workbook mean is computed from the
existing exact-unit `recomputed_mph` records; prior source-conversion means remain
in each comparison's evidence details. Camera aliases remain explicitly unverified.
Silver Star is a reference-only row with no invented year/hours. Existing inventory
totals still cover 179 archive groups; the reference-only row is additional.

Reviewed speed saves show an object-specific confirmation, survive object switches
and reloads, and retain original computations. Source notes are optional in the UI;
if omitted, the audit explicitly records that no measurement source was specified.

The local **Ask CycleScope** guide provides fixed, source-backed workflow answers
and links to project notes. It makes no external model requests and does not
generate missing results. Unknown questions get an explicit unavailable answer.

`INFERENCE_SMOKE_TEST.json` records an actual 36-frame local RT-DETR/X-CLIP run,
not a synthetic test. It passed on CPU and imported four tracks. Runtime was
411.1 seconds; longer inference is better done on the existing HiPerGator GPU
workflow. See `HIPERGATOR_NEXT_STEPS.md` for which source files/calibrations are
still needed and read-only transfer commands. No new training or inventory audit
is required for these application fixes.


## HiPerGator GPU processing and hosting

New uploads default to **HiPerGator GPU (Slurm)**. You can select **This computer
(local)** explicitly. The GPU option sends only the
selected clip. First run `bash cyclescope/connect_hipergator.sh` on your Mac and
complete UF login/Duo, then **Check GPU connection**. Default Slurm resources and
paths come from `hipergator.example.json`; copy it to ignored
`hipergator.local.json` for local changes. The GPU job uses a snapshot of this
checkout's scientific code and the existing remote weights/environment.

The video page shows the Slurm job ID and queued/running/download/reconnect status,
and offers cancellation after submission. Results, command logs and trajectory
exports are downloaded for local review. Disconnects preserve the remote ID;
API restarts resume monitoring, and interrupted submissions use a remote receipt
and lock to avoid resubmission. Failed GPU jobs never silently fall back to CPU.
Local deletion does not remove retained remote job folders. Logs and exports are
also available in `remote-evidence.zip` within the local job folder.

A fallback `host_hipergator.slurm` serves the built frontend and API on one GPU
compute node. `scripts/hosting_bundle.py` packages the built UI, runtime code and
dashboard sources without dependencies, uploads or weights. Full deployment,
private environment and SSH tunnel commands are in
[HIPERGATOR_NEXT_STEPS.md](HIPERGATOR_NEXT_STEPS.md).

`GPU_SMOKE_TEST.json` records the first real GPU test (November 17): Slurm job
51705165 completed on an NVIDIA L4, processed the same 36-frame CPU test clip and
returned four tracks. Pipeline-reported runtime was 51.2 s versus CPU 411.1 s;
full remote wall time was 515.9 s due to substantial startup/import overhead plus
transport and monitoring. This tiny test does not establish end-to-end speedup,
representative throughput or accuracy. The completed test appears in Video library.


Review has an optional **Show estimated speeds on video** toggle (off by default).
It displays available track-level mph estimates or reviewed overrides; missing
speeds stay unavailable. It does not create physical speed from pixels. See the
[research briefing](../docs/RESEARCH_BRIEFING.md) for units and limitations.

## Independent research labels (Phase B)

The video library contains 18 **Independent labels** entries imported from the
existing 2019 review clips. These entries contain six clean images each, not
processed videos or model boxes. Open an entry and create a session with your
name and the same seed (20261117); `primary` is a frozen placeholder. Then
draw every relevant object, choose its class, and explicitly mark the frame
complete. Save before changing frames. Empty frames may be marked complete with
zero boxes. Otherwise save an exclusion reason. Revisions are append-only and
separate from assisted review; drawing/relabeling/removing an object clears the
completion confirmation.

Record whether you have previously seen predictions for that video. Training
exposure is unknown in the imported study; create a new session with confirmed
metadata when known. Headline evaluation requires confirmed no training exposure
and complete labels with no prior model familiarity. Do not report the resulting
sample as representative of all locations/years. A second annotator should create
a separate session with the same seed, without seeing the first annotator's labels.
The six classes match the detector; the original frozen import used the display
alias `othervehicle`, normalized explicitly to model class `other_vehicle` on
export. New sessions use `other_vehicle`.

On new uploads, **Preserve raw detector boxes for independent research evaluation**
is optional and off by default. Capture occurs after confidence filtering and
SAHI/NMS, before tracking, X-CLIP and final rules. It does not change detector or
tracker settings. Raw frame records, arguments, model/code/input hashes, and
original pipeline tracks are preserved separately from corrections. Historical
tracked outputs cannot substitute for raw boxes. The capture transport and flag
have fixture tests; a new real GPU capture has not been run for this study.

Research tools (run from repository root with `cyclescope/.venv/bin/python`):

```sh
# Restore the existing sample after a fresh checkout (connect to HiPerGator first).
python tools/restore_independent.py vision3/best/test_colonial/exp_results/scale_validation/phaseB_20261118T024431Z_126f9dd5

# Make another study only if needed; this creates another 108-frame sample.
python tools/prepare_independent.py --phase-a-run PATH_TO_PHASE_A_RUN --annotator primary

# selection.json is [{"folder":"cyclescope/data/jobs/JOB_ID","session_id":"SESSION_ID"}]
# Choose one primary session per clip, each with a verified raw snapshot.
python tools/export_independent.py --selection selection.json --out evaluation_input.json
python tools/detection_eval.py evaluation_input.json --out PATH_TO_NEW_EVALUATION_FOLDER

# Optional second-annotator agreement, kept separate from detector accuracy.
python tools/annotator_agreement.py cyclescope/data/jobs/JOB_ID FIRST_SESSION SECOND_SESSION --out agreement.json

# Rebuild the combined workbook in a fresh run directory.
python tools/build_study_report.py --phase-a-run PATH_TO_PHASE_A_RUN --study PATH_TO_PHASE_B_STUDY
```

The evaluator reports class precision/recall/F1, confidence-ranked **all-points AP**
at IoU 0.3 and 0.5, spatially matched class confusion and clip-bootstrap intervals.
This is not COCO AP. AP uses the captured thresholded detector stream, so omitted
low-confidence predictions cannot be recovered. No tracking accuracy is computed
from isolated frames. Unknown/exposed samples are separate exploratory results;
missing raw frames are errors, not empty predictions. A workbook can import an
evaluation with `--evaluation PATH/detection_eval.json` after its `_SUCCESS` exists.

## Geometry and rough speed scenarios (Phase C)

No independently validated metric-speed sample, exact Colonial camera pin, or
measured matched ground segment is established. The existing learned-map mph is a
conditional baseline. `Scale_Sensitivity` applies explicitly hypothetical factors
0.5, 0.75, 1, 1.25 and 1.5 to those saved speeds. The factors are not estimates,
confidence limits or corrections. They do not establish metres, lateral clearance,
PET or a near-miss classification. Site reference means are not used to calibrate
individual riders.

`tools/geometry_check.py` requires exact camera/2019 segment correspondence,
matching visible endpoints, rider plane, independently measured length and
uncertainty, and a justified perspective mapping. A single matched length gives
only a conditional along-road consistency check; it cannot validate a homography
or lateral clearance. The combined report includes an evidence template. Do not
fill it with guessed coordinates or generic road widths.

## Known cyclist passages for timing-line inspection

Open **Video library → Watch known cyclist passages** (`#/cyclist-clips`). This
read-only gallery uses short clean clips around saved manual sightings rather
than processing full recordings. Pleasant Hill is listed first. The first set
contains 28 clips covering 30 encounters across nine sites, with 20 seconds of
padding and overlapping windows merged. Offsets identify observed track portions,
not verified crossings of the yellow timing lines. There is no new inference,
replacement detector, or new mph calculation.

Distance provenance: `Bike Lane Study Counts/bicyclist speeds.xlsx`, worksheet
`Path`, `B3 = Pleasant Hill`, `D3 = Path`, `F1 = Zone Length (Feet)`, `F3 = 25`.
All 41 Pleasant Hill rows use 25 feet. The worksheet does not identify the visible
endpoints or prove that the selected camera/session uses that same zone. Do not
apply 25 feet to other sites or treat it as verified line separation. Inspect the
short clips first; complete road dimensions are unnecessary for average speed
between gates if their actual separation and same-path crossings are confirmed.

To generate another collection intentionally (new CPU Slurm job and output folder):

```sh
cyclescope/.venv/bin/python tools/prepare_cyclist_clips.py \
  --phase-a-run vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d \
  --remote
```

The collection includes `cyclist_clip_index.csv`, saved playback offsets,
provenance, a local `index.html`, original clean clips and remote receipt.
Videos/ZIPs are excluded from Git. Retained remote extraction files can be copied
back after a fresh checkout; keep the receipt and index. No full 48-hour processing
or lighter search model is needed for these already located encounters.

### Inspect timing lines at the five additional speed-reference locations

Use **Video library → Inspect timing lines · five locations**
(`#/timing-line-frames`). Open a view to see its additional images in Independent
labels. This is view-only inspection; no boxes or saved labels are needed.
Baxter, Daniels Path, West Orange Path and Winter Park speed view have 2019 images.
Silver Star shows north/south **2022 archived camera JPEGs**, explicitly not
established as the workbook's study recording. These purposeful stills are
excluded from the frozen detection evaluation and its export.

To restore the inspection images after a checkout, connect to HiPerGator, then:

```sh
cyclescope/.venv/bin/python tools/restore_timing_line_frames.py \
  vision3/best/test_colonial/exp_results/scale_validation/20261118T034348Z_2bcab894
```

### Review candidate gate crossings

Open **Video library → Review candidate line crossings** (`#/gate-review`).
Draft gates and broad visual entry/exit brackets are prepared for nine encounters
at Aloma, Edgewater, Pleasant Hill and Rinehart/CST. Four additional encounters
use another scene region and are marked unavailable for the foreground pair.
Pleasant Hill's two cyclists have separate records. Later riders in a clip must
not be confused with the selected encounter.

Step through decoded frames, inspect the same front tire's ground contact, and
set a frame before and after each crossing. Redraw lines if needed: click the two
left-gate endpoints, then the two right-gate endpoints. Mark a record reviewed
only after checking rider identity, both gate lines and crossing brackets; enter
your name and save. Unavailable observations need a reason. Revisions are appended
separately from detections and independent labels. The elapsed bracket uses actual
PTS: earliest exit minus latest entry, through latest exit minus earliest entry.
A reviewed crossing does **not** confirm gate distance or enable mph calculation.

```sh
# Export current candidate/reviewed timings into a fresh CSV export directory.
cyclescope/.venv/bin/python -m tools.export_gate_reviews
```
# Research review workflows (November 18, 2026)

In **Video library**, choose **Review rider facilities** for speed-blind human
labels or **Timing study** for new multi-gate timing annotations. All 30 manual
encounters and 32 automatic identities now have local sample-frame coverage. The
facility page hides speeds and offers fixed repeat/second-annotator sessions.
Facility selections autosave: **✓ Saved** confirms a complete server record;
**✓ Draft saved** retains unfinished work and lists the remaining steps. You may
navigate immediately. Only the two facility selections are required. Reviewer
name and notes are optional; viewing coverage is tracked separately. Incomplete
drafts are excluded from matched-speed comparisons.
Use additional evidence samples when needed to decide. Use a different
session name for a delayed repeat or second annotator.

Timing study supports multiple ordered lines/gates, ground-contact clicks,
decoded frames, zoom/arrows, conditional speed previews, distance provenance,
clock readings and scanned intervals. Front/rear contact must be consistent
within a passage. Coarse brackets are excluded from primary analysis. Existing
AI draft brackets remain a separate assisted workflow. Saved-track proposals
are optional and start hidden; these are not raw detector evaluation boxes.

Use the facility page to rebuild/download the evidence workbook. CLI equivalents:

```sh
cyclescope/.venv/bin/python -m tools.build_facility_report
cyclescope/.venv/bin/python -m tools.export_timing_study
cyclescope/.venv/bin/python -m tools.gate_agreement verified_speed_pairs.csv
```

Run from the repository root. These tools create new result folders, preserve
missing evidence, and never perform inference or scale correction. The latest
research status and limitations are in [HANDOFF.md](../HANDOFF.md).

Full Python checks use `cyclescope/.venv/bin/python -m pytest tests cyclescope/tests -q`
(install pytest in the local venv if missing). Browser test:
`NODE_PATH=/tmp/cyclescope-browser/node_modules node cyclescope/tests/study_browser.cjs`.
The browser test intercepts saves to avoid creating research annotations.
