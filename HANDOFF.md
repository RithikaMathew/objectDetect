# Project handoff — November 24, 2026

## December 2 — Faster Finish video review

The completion endpoint saved the marker and then unnecessarily ran full
repository.analyze under the shared lock and returned every track. It now only
updates/persists the completion marker and review revision/edit version. The
frontend requests compact=true and receives a small applyJobEdit-compatible
patch; no track arrays or recalculated interaction results are transferred.
Legacy callers still receive the stored state without triggering analysis.
Original observations, speed overrides, interaction decisions and audit records
are unchanged. Finish/reopen both use the same fast path. Last observed owner
completion request had already returned200 before deployment; no review flags
were toggled for live verification.

Validation:13focused Python tests passed (including a test that fails if the
completion path calls the scientific analysis, preserves original state fields,
and verifies finish/reopen patches). Frontend production build and job-edit patch
tests passed. API restarted gracefully and public sharing relaunched.


## December 2 — Excel comparison coverage warnings and shortfall tolerance

Fixed misleading aggregate exclusion text: it now displays the actual comparison
reason, preserving the distinction between absent Excel linkage and existing
Excel counts with incomplete video coverage. Quarter-hour count comparisons now
allow at most 2.0seconds of missing coverage (maximum of selected-duration
shortfall and source-window truncated_end_s). Full nominal Excel counts are
retained, never prorated. Matched source/manifest verification, ready status,
clip_start_s=0 and excess-duration checks remain required. Larger shortfalls,
unknown/invalid durations and missing/mismatched sources remain excluded.
Hourly tolerance remains 60seconds, unchanged.

Comparisons expose coverage_shortfall_s, coverage_tolerance_s and an explicit
coverage_warning. Library count summaries, detailed count cards and reviewed
location aggregates show coverage warnings, including per-row missing seconds
and aggregate inclusion-with-warning notes. Aggregate warnings retain the original
messages; excluded rows display actual reasons. Speed/TTC/PET formulas, original
workbooks, observations, corrections and review markers are unchanged.

Validation: 11 focused tests passed, including small truncations, 2.0second
boundary, 2.001second/material gap exclusions, unchanged Excel counts/no prorating,
aggregate warning propagation and actual exclusion reasons. Production frontend
build passed. Live API verified all88reviewed Rinehart intervals now comparable
with explicit shortfall warnings. Tiny nonzero timestamp shortfalls are also
shown; accepting coverage gaps does not establish camera-clock alignment or
prove no cyclist crossed during missing footage.


## December 1 — Road-segment persistence across reference pictures

Diagnosed Rinehart issue: no saved camera-region registry or state regions were
present, and API logs showed setup GETs but no real camera-region save. Previously
Finish polygon only updated React state and required a separate Save; changing
pictures discarded unsaved work. Also, camera-region matching was limited to an
individual source session directory (Rinehart has two source directories).

Finish polygon and Remove now save immediately, with explicit saving/saved/error
feedback. Picture selection is disabled during a save. Unsaved/unfinished or
failed-save drafts persist in browser localStorage under location and image size,
so switching same-size references restores them. Successful server save removes
the draft. Save road segments remains as a retry/explicit-save option. Old tabs
must Save before refreshing to preserve an in-memory old-version draft; drawings
already lost before this change cannot be reconstructed from absent server data.

Named archive location profiles now match the folder name and image dimensions,
consistent with the owner's confirmed fixed-camera folder scope. Different
locations and dimensions stay isolated. Unassociated uploads remain video/source
specific. Original profiles remain append-only and legacy session-scoped profiles
still load on their matching sources. No original state annotations or completion
flags are rewritten by registry saves. Timing-line reuse is unchanged.

Validation: cross-date Rinehart profile reuse, different-site/dimension exclusion,
legacy profile compatibility and existing state preservation tests. Browser test
uses mocked writes to verify autosave and seeing polygons after reference change,
without altering the user's annotations; frontend build passed.


## December 1 — Road-segment names from the speed workbook

Camera setup metadata now includes exact facility names from the existing speed
reference export and the same location/candidate-camera associations as Overview.
The segment editor defaults to the workbook facility when there is exactly one
(Pleasant Hill: Path). Multiple facilities appear as choices without arbitrarily
selecting one; a custom name remains available. With no matched reference, the
name starts blank with an explanation. Existing polygons are not renamed, moved
or deleted. This supplies workbook terminology, not automatic spatial detection
or a claim that candidate camera associations are independently verified.

Validated existing camera setup and reference tests, frontend build and browser
check for Pleasant Hill Path default/dropdown. Polygon save remains mocked in
browser verification to preserve live research annotations.


## December 1 — Daylight still pictures for folder setup

Both folder drawing tools now load one native-size JPEG, without a video player
or full tracking payload. Reference selection prefers recordings from 08:00–18:00
nearest 13:00 using saved interval/hour clock (filename fallback if needed).
Unknown/night-only availability is explicitly labeled; this is not a solar or
brightness inference. Pleasant Hill defaults to 2019-11-12 13:00, job159ae3948b;
its actual cached picture was visually checked and both yellow stripes are clear.
Users can choose another reference recording when the picture is obscured.

`/api/jobs/{id}/camera-setup` returns only setup metadata, existing regions and
saved timing options. `/camera-still.jpg` extracts one frame at +1second, retains
native dimensions, verifies decoded width/height and caches the JPEG. Local clips
use fast FFmpeg input seek. Remote-only clips execute a single bounded FFmpeg
frame extraction over SSH and transfer only base64 JPEG data; no MP4 download,
Slurm submission, detector inference or model changes. Initial remote extraction
needs live HiPerGator authentication; subsequent cached-picture reads do not.
Concurrent requests share a per-job extraction lock. The still is shared between
both tools. Original videos, tracks and annotations are untouched by extraction.

Timing line saves from the picture editor use setup_only=true: retain the existing
timing setup and validation, preserve tracks/speed corrections/audits, invalidate
completion and mark analysis pending rather than run/send a full interaction
analysis during setup. Normal scientific calculations run through existing review
paths. Road-segment saving and camera-view reuse scope remain unchanged.

Validation: native-dimension/local-cache/remote-single-JPEG/mismatch rejection and
light-save preservation tests; existing automatic gate speed tests; daylight
selection Node test; frontend build. Browser drawing test verifies a 1PM selection,
colored polygon clicks, saved feedback (writes mocked), timing editor, no video
element and no full video or compact tracking-data request. Timing test did not
change live annotations. Cached setup/still transfer timings are saved in
`reports/review_performance/20261201/camera_still.json`.


## November 30 — Connection status and folder drawing tools

Overview now shows responding website service, local sharing gateway and a
separate HiPerGator SSH check. GPU status checks on entry or Check connection;
website/sharing status refreshes every 20 seconds. Disconnection instructions name
`bash cyclescope/connect_hipergator.sh`; website startup and public-sharing commands
are shown separately when needed. This reports service reachability, not whether
a terminal window is open. Sharing status checks the local gateway, not external
Funnel availability. If the host is entirely off, a new page cannot be served.

Every library folder has **Draw yellow lines** and **Draw road segments** links
to dedicated pages with a ready-video selector. Timing lines use the unchanged
existing timing setup, distances and reuse rules. Segments use arbitrary polygon
vertices, names, distinct colors, undo/clear, removal and explicit Save. No ground
coordinate entries are required. The image polygon registry is append-only by
revision in `cyclescope/config/camera_regions.json`; it matches exact source
camera/session directory and image dimensions. Local uploads without source
identity remain video-specific. No automatic sharing across different dates/views
or zoom levels is assumed. Original state polygons, tracks, corrections, audit
histories and completion markers are not rewritten by the new segment-save route.
Load and analysis resolve the current matching region profile; region labels do
not calibrate the image or change speed/TTC/PET formulas. Existing per-video
calibration controls remain available.

Verified from the existing normalized Excel reference export: all 41 Pleasant
Hill speed records have facility **Path**. The results page now displays reference
facility categories. This supports the reference category but does not establish
rider-level correspondence or prove that the 13 additional reviewed speed
candidates are outside the path. Polygons do not silently filter the existing
aggregate speed comparison or invent matched Excel records.

Validation: 336 Python tests passed (including new registry revision, read-only,
view/dimension isolation and API validation tests), frontend production build,
and live browser folder-navigation/status/polygon UI tests with writes mocked so
research annotations were not changed. Actual API persistence tested in isolated
temporary directories.


## November 30 — Dedicated location results and aggregate comparisons

Verified current Pleasant Hill results: 13 reviewed/comparable hours; 54 reviewed
cyclist identities versus 54 in their matched Excel intervals (difference 0).
Current measured mean 11.00036 mph, n=52; two without usable speed. Excel whole
reference mean 9.87272 mph, n=41; unmatched sample comparison, not speed accuracy.
This is the reviewed-interval count, not a replacement for the whole-study count.
Snapshot: `reports/location_review_results/pleasant_hill_20261130.json`;
refresh the website for subsequent edits. Live browser verified the folder link,
dedicated route, 13 video rows, aggregate table and return to library, with no
JavaScript errors.

**Analyze reviewed videos** in a library folder now navigates to
`#/location-results/<location>`, a dedicated results page. It shows all finished
video rows and an overall reviewed-versus-Excel cyclist count and average-speed
comparison. Only ready, non-research-only, explicitly finished reviews in the
exact location folder qualify. Refresh uses current saved edits with state-file
cache invalidation. No inference or video downloads are triggered.

Aggregate counts include complete source-linked Excel intervals only. Every
interval overlapping another reviewed interval is excluded (both copies), with
an explicit reason per row; unmatched/incomplete clips remain visible per video.
Count comparisons use nominal source times, not independently verified camera
clock synchronization. Counts sum identities; adjacent-clip identity duplicates
remain a limitation. Aggregate speed is weighted by individual usable production
cyclist speed measurements and saved overrides, not by video means. Sample size
and missing-speed count are displayed. Existing speed/TTC/PET formulas unchanged.

Excel speed references reuse exact-unit `recomputed_mph` records from the existing
`all_reference_records.csv` and existing candidate camera aliases. All matching
reference groups are shown separately. These whole-reference means are not
matched-person or matched-time accuracy benchmarks; candidate camera mapping is
unverified. Missing references stay blank. Model review scores and keep/dismiss
decisions remain in an expandable detail section; kept is not a validated near
miss. Original observations, corrections, audit history and completion flags are
unchanged.

Validation: six focused tests cover completed-review filtering, cache freshness,
read-only behavior, individual-sample weighting, overlap exclusions and reference
selection; frontend production build. Live browser navigation and Pleasant Hill
aggregate API verified after deployment.

## November 29 — COMPLETE: all140 West Orange/Rinehart clips ready

Recovery finished and was verified through the PUBLIC library API: West Orange
Path52/52ready; Rinehart Path88/88ready; zero failed/queued/processing entries in
this140-job batch. No GPU jobs were resubmitted. Every Slurm receipt still matches
the original plan. All ready records retain CUDA metadata and original snapshots,
and no error fields remain. The58previously ready state files remain byte-for-byte
unchanged. Human annotations/merges/speed corrections and earlier batches were not
reset. Results were imported and analyzed normally; full MP4s remain on demand.

All57failed local entries recovered:56SSH polling timeouts and1duplicate evidence
extraction. New extraction reuses only byte-identical evidence; conflicting data
is rejected without replacing originals. `/resume-result-import` now provides an
explicit result-only retry with prior-state backup and audit, refusing existing
human corrections. UI uses this endpoint for import retries instead of new model
runs. Library distinguishes interrupted connections/import errors and labels
older intentionally cancelled jobs Stopped; those cancelled jobs were not resumed.

Verification:`reports/result_recovery/20261129/verification.json`; before-state
hashes,57resume receipts and progress are beside it.328Python tests passed;
frontend build and browser retry check passed. Public URL remains
https://cyclescope-review.tail130b41.ts.net/ with owner-requested no login. API74193
and sharing helper74243 remain running. See `docs/CYCLESCOPE_RESULT_RECOVERY.md`
for recovery behavior. This completion entry supersedes the progress entry below.

## November 29 — Completed GPU results recovery IN PROGRESS

Owner requested fixing the website's failed/queued entries. Slurm confirmed
all140 West Orange/Rinehart jobs COMPLETED (52/88), with no GPU failures. Local
failures were56SSH polling timeouts and1duplicate immutable provenance import.
Collection was already catching up after owner login; ready count rose28→58
before recovery began. Only this140-job plan is being recovered; older owner-
stopped batches and Pleasant Hill are untouched.

Fixed `independent.capture_evidence`: streamed temporary extraction, SHA-256
comparison for identical pre-existing evidence, atomic no-overwrite installation,
conflict rejection preserving original bytes. Added result-only recovery endpoint
`/api/jobs/{id}/resume-result-import`; verifies existing SlurmCOMPLETED receipt,
backs up state, preserves tracks/decisions/receipt, refuses reviewed/merged edits,
and queues collection without creating a new GPU job. Failed review UI now offers
Retry result collection instead of detection rerun for retained result receipts.
Library labels distinguish connection interruptions/local import retry from GPU
failure. Scientific calculations and immutable snapshots remain unchanged.

Tests:328Python tests pass; frontend build passes; browser confirms result retry
calls import recovery and never reprocess (writes mocked). Recovery guide:
`docs/CYCLESCOPE_RESULT_RECOVERY.md`. Audit folder:
`reports/result_recovery/20261129/` (before states, ready file hashes, resume receipts).
Local API restarted gracefully:PID74193,port8000; sharing helper74243; same
anonymous public link. Source/GPU pipeline was not resubmitted. This is a progress
entry; see the later completion verification before quoting final ready counts.

## November 27 — Faster Pleasant Hill/shared-link review loading

Actual diagnosis: Pleasant Hill hour state files are40–147MiB (08:00example
62.93MiB,4564tracks), including full per-frame observation dictionaries and large
assisted/interaction diagnostic arrays. The legacy GET also reran full analysis
before returning. This was a real initial-load bottleneck beyond video caching.

Browser now requests `/api/jobs/{id}?compact=true`. The projection loads full
cyclist/pedestrian display geometry first, retains all identities/metadata, and
loads vehicle geometry via `/review-geometry?classes=...` when selected or opening
Interactions. Unloaded geometry is explicitly marked and excluded from drawing
until fetched. Columnar wire encoding preserves display frame IDs, coordinates,
observation/prediction flags and inferred-path labels without rounding/resampling.
Original observation dictionaries and histories remain unchanged on disk/exports.
Speed-only calculations refresh the loaded classes using original saved rows;
TTC/PET calculation is deferred until Interactions opens, never invented or shown
as a fresh result before analysis. Geometry updates are guarded by review revision
and edit version. Existing merge/edit semantics and full legacy GET stay intact.

Shared entrance gzip-compresses JSON (video bytes use identity encoding so Range
coordinates remain correct). Video preload is metadata-only to avoid buffering an
entire hour before playback is requested. Public link remains anonymous by owner
request. API restarted gracefully with same GPU receipts; current API99029,
sharing helper99064, gateway99079. No new GPU submissions or scientific formulas.

Measured example: initial wire data768830bytes (~0.73MiB), public GET3.842seconds.
Public browser UI3.780seconds, first video frame7.706seconds; no script errors.
These are sample timings, not guarantees for every hour/network. The browser
sample preceded the final preload=metadata change. Python325tests passed; compact
row roundtrip and browser lazy class loading/interaction deferral tests passed;
selected merge/gap browser regression passed (mutations mocked); frontend build
passed. Public4096-byte video request returned206 with identity encoding.
Evidence:`reports/review_performance/20261127/lazy_loading_benchmark.json` and
`public_review_browser.json`. Interaction-tab analysis may still take time for
large hours, and professor playback remains limited by Mac/provider bandwidth.

## November 27 — Shared site login removed at owner's explicit request

Latest access policy supersedes the password-protected setup below: owner chose
"no login at all", including edits and deletion. Shared URL remains
https://cyclescope-review.tail130b41.ts.net/ . Private sharing settings persist
`login_required: false`; restart preserves this choice. `share.sh login` now
reports that login is disabled. The regular API/deployment authentication default
is unchanged; anonymous access is an explicit sharing-gateway mode only. HTTPS,
same-origin edit checks and no-store response headers remain enabled.

Gateway/launcher restarted only; scientific code, annotations and GPU jobs were
not changed. Focused auth/proxy tests:5 passed. Public verification without any
Authorization header:root/library200, video Range206, invalid-target PATCH404
(reaches existing backend; no real annotation modified). Evidence:
`reports/storage_efficiency/20261127/anonymous_sharing_verification.json`.
See `docs/CYCLESCOPE_SHARED_REVIEW.md` for current start/stop instructions.

## November 27 — LIVE shared website from the Mac (same editable workspace)

Owner clarified that the professor must see and correct the SAME website/data,
not receive a separate local review package. No review package was created.
Mac-hosted HTTPS sharing is now LIVE and externally verified:
https://cyclescope-review.tail130b41.ts.net/

Start/restart: `bash cyclescope/share.sh` after the regular API is running.
Display reviewer login privately: `bash cyclescope/share.sh login`.
Stop only public sharing: `bash cyclescope/share.sh stop` (or Ctrl+C in its terminal).
Instructions: `docs/CYCLESCOPE_SHARED_REVIEW.md` from repository root.
The professor needs a browser only; saved corrections go through the same API
and existing job folders. Refresh to see other reviewers' edits; there is no
live collaboration or separate per-user attribution. Shared credentials permit
editing/deletion. Avoid concurrent corrections to the same object.

Implementation: `cyclescope/service/share_gateway.py` serves built frontend and
streams API methods/video Range requests to the EXISTING port8000 API. It does
not start a second worker pool or write state independently. Password/auth and
cross-site edit checks cover every public route. Tailscale Funnel terminates HTTPS
and forwards to authenticated loopback port8765. Homebrew open-source Tailscale
CLI installed; owner completed account login and one-time Funnel enablement.
Private userspace daemon uses explicit statedir (required for certificate cache)
and `--accept-dns=false`. No DNS system settings were replaced. Credentials/device
keys under ignored owner-only `cyclescope/.share/`; never include them in Git or
handoff packages. No credentials are recorded in these documents.

Mac must stay awake, powered and online with lid open; launcher uses caffeinate
for idle sleep. This is NOT 24/7 hosting when Mac is off. GPU work remains on HPG;
uncached clips still depend on the owner's SSH session. Cache/pin clips beforehand
for dependable reviews. Funnel has provider bandwidth limits and Mac upload speed
also limits video throughput. No paid plan was purchased.

Validation: all322Python tests pass; public browser library loaded without script
errors. External HTTPS root/library returned200, unauthenticated root401, video
Range206 with1024bytes. A same-origin request to an invalid edit target reached
backend404 (no real annotation modified); unit test verifies PATCH body/query
forwarding and cross-site rejection. Evidence:
`reports/storage_efficiency/20261127/shared_website_verification.json`.
Current gatewayPID44108, regular APIPID92238. Scientific calculations, original
observations, speed workflow, annotations and GPU job identities are unchanged.

## November 27 — Reconnection and real remote-video verification completed

Owner reconnected UF/Duo. SSH/Slurm access is verified. Twelve current-batch
entries had exhausted the one-hour SSH polling retry window; reconnected them
through the retry API while preserving each original Slurm receipt (no new GPU
submissions). Existing queued work continues. Scheduler snapshot: 21 completed,
2 running, 117 pending, across the same 140 jobs. API polling was gracefully
restarted in ascending Slurm ID order to collect earlier results first; current
API PID92238, port8000, log `/tmp/cyclescope-api-storage.log`.

Verified an actual previously uncached West Orange clip, job `c1742f9a71`:
99,702,579-byte inference input downloaded on first request in 14.44 seconds;
SHA-256 matches the inference input. HTTP Range request returned 206 and exactly
1,024 requested bytes. A repeat cached 1,024-byte request took 0.031 seconds
(local request timing, not whole-video playback throughput). 26,963 actual frame
timestamps remain available with the result. Evidence:
`reports/storage_efficiency/20261127/remote_download_verification.json`,
`reconnected_jobs.json`, `reconnected_scheduler.json`.

This supersedes the expired-auth limitation in the preceding cache section.
Future SSH expiry can still prevent uncached downloads; pinned/local clips work.
Public deployment still awaits an always-on host/domain; no public URL exists yet.

## November 27 — On-demand video cache and public hosting preparation

Remote-source GPU jobs now keep their review MP4 on HiPerGator rather than
unconditionally downloading every completed clip. Results, evidence and actual
frame timestamps remain local. First review fetches the exact input MP4 and checks
its inference SHA-256. Video Library has **Keep offline / release** controls.
The default cache limit is a soft 8 GiB (`CYCLESCOPE_VIDEO_CACHE_GB`): only managed,
hash-verified copies inactive for an hour and not pinned can be evicted. Existing
videos/uploads and all annotations/audits are protected. If remote timing probing
fails, a local download preserves the original timestamp-dependent analysis path.
No speed, tracking or TTC/PET equations/thresholds were changed. Source selections
with an old mismatched local MP4 preserve that prior copy before lazy refetch.

Public deployment is PREPARED, NOT LIVE. Owner has no server/domain yet. See
[hosting and storage instructions](docs/CYCLESCOPE_HOSTING.md) (from repository
root), `cyclescope/deploy/start-public.sh` and `cyclescope/deploy/Caddyfile`.
Public mode requires a 16+ character shared password, protects frontend/API/media,
blocks cross-site browser edits, and assumes HTTPS behind a reverse proxy. One API
process only. Shared login permits editing/deletion; per-person roles and robust
concurrent edit control are not implemented. Always-on hosting and pre-staging
selected review videos avoid dependence on the Mac and an interactive Duo session.
Do not describe Cloudflare's free tunnel as unlimited free video hosting.

Validation: full Python suite 321 passed; focused 19 passed after final guards;
frontend production build passed; browser pin/release test passed with writes
mocked; existing local MP4 served HTTP 206 for a 1,024-byte Range request. All 41
previously ready state files remained byte-identical, and all 140 current GPU job
receipts match the plan. Evidence: `reports/storage_efficiency/20261127/`.
No original videos or research files were deleted or moved. The old batch and
scientific evidence are preserved. Local API now PID90252, port8000, log
`/tmp/cyclescope-api-storage.log`; frontend port5173 restarted as well.

LIVE LIMITATION: HiPerGator authentication expired. Existing cached clips work;
real first-time remote transfer and result collection need owner reconnect with
`bash cyclescope/connect_hipergator.sh`. No duplicate GPU jobs were submitted.
Startup now collects lower Slurm IDs first, and graceful shutdown cancels only
unstarted local polling futures, retaining saved states/Slurm receipts.

## November 27 — ACTIVE West Orange/Rinehart batch; Pleasant Hill skipped

Latest owner steering: Pleasant Hill is already processed; skip it. New authorized
batch includes ONLY West Orange Path and Rinehart Path. Daniels remains stopped.
All140GPU jobs submitted with durable receipts and website registration:
West Orange52segments (29ft unique reference), Rinehart88segments (30ft).
Final scheduler/library check:2running/processing (one per site),138pending/queued.
No Pleasant Hill job was created or resubmitted; existing hour videos and human
annotations remain unchanged. Both selected camera samples have two visible yellow
boundaries; fixed-view evidence and workbook-distance assumptions are unchanged.

Current batch:`reports/positive_cyclist_hours/20261127T065228Z_ca6ed47b/`.
`plan.json` contains every website/Slurm ID; `_SUBMITTED` is the submission receipt;
`website_verification.json` records scheduler/library confirmation and unchanged
input hashes. `review_order.csv` is chronological within each site. GPU/API queue
order alternates sites, using two afterany dependency chains and at most two GPUs.
Resume an interrupted transfer/submission with the following on one line:
`cyclescope/.venv/bin/python -m tools.queue_positive_cyclist_quarters --resume reports/positive_cyclist_hours/20261127T065228Z_ca6ed47b --submit --fast-submit`.
API restarted before submissions,PID69132,port8000; logs `/tmp/cyclescope-api-recovery.log`.

Coverage is incomplete at West Orange. Count workbook total109cyclists spans
73positive quarters. The archive contains only37source files.18positive bins have
no matching source file (28cyclists); three more begin after the last file ends
(5cyclists). Therefore21bins/33reference cyclists cannot be processed. Selected
52bins contain76reference cyclists, but one selected bin is only partly available:
2019-10-16 12:00–12:15 has463.296622seconds (~7m43s) of source video and1Excel
cyclist whose passage may fall outside the available part. Its library name flags
partial source; count differences are withheld after incomplete coverage is known.
Do not claim76observed/fully covered cyclists. Rinehart88selected bins contain
164reference cyclists, with no unmatched source intervals. Camera clock alignment
remains filename-inferred, not independently verified. Other small source-boundary
shortfalls are checked/flagged by the existing worker when files are decoded.

Coverage provenance: CPU-only Slurm preflight52990629, directory
`reports/positive_cyclist_hours/preflight_20261127T064852Z/`; actual last-source
probing found West Orange463.296622s, Rinehart3601.034367s. Archive member listing
is `reports/positive_cyclist_hours/west_orange_archive_check_20261127.json`.
Site manifests retain every unavailable positive interval and its source workbook
row; `unavailable_intervals.json` combines the missing list. No absent counts are
redistributed or invented, and original Excel/GIS data are unchanged.

New `queue_quarters_fast.py` stages small request/template metadata once. The remote
`submit_quarter_metadata.py` only manages file links, receipt locks and sbatch calls
on the login node; all decoding/trimming/inference stays in allocations. Persistent
per-directory receipts make interrupted submissions recoverable without duplicates.
GPU jobs retain the RT-DETR/ByteTrack/X-CLIP pipeline, ffmpeg/4.3.1 window extraction
and separate observed/manual/reconstructed evidence. No speed/TTC/PET formulas or
model thresholds changed. Full Python suite passed:316tests, including explicit
missing-count accounting, two-chain dependency order and interrupted-submit recovery.


## November 27 — Daniels STOPPED; corrected two-line requirements

Owner reports only ONE yellow line at Daniels Path. All10Daniels attempt03 jobs
were cancelled and confirmed absent from Slurm; no replacement jobs submitted.
The prior site-level "visible" label was insufficient evidence of TWO boundaries.
`visibility_review_20261117.json` now records the owner's one-line correction and
an amendment; the original snapshot is preserved as
`visibility_review_20261117_before_20261127.json`. Daniels is ineligible for Retry
and batch submission even though its workbook has one27ft distance. Current batch
plan excludes all37entries; previous submission/verification reports are historical,
not evidence of active jobs. Stop receipt:
`reports/positive_cyclist_hours/20261127T061629Z_7b67c560/daniels_stop_20261127.json`.

Other qualified saved camera samples, sorted by count-workbook total:
Pleasant Hill Path56cyclists/25ft; West Orange Path109/29ft;
Rinehart Path164/30ft; Aloma Path191/25ft. West Orange, Rinehart and Aloma saved
frames were inspected directly and show two yellow boundaries; Pleasant Hill has
owner-reviewed video and saved marked timing lines. This is scoped to those camera
samples, not every camera/year. Distances come from unique corresponding Path
reference values; source Excel/GIS data were not changed. Counts are study totals,
not15-minute counts. Evidence:`reports/timing_lines/qualified_locations_20261127.json`.

Eligibility now explicitly requires `visible_line_count >= 2`, rather than inferring
a pair from the generic visible status. Focused quarter-policy and timing-evidence
tests passed (8). No detector, speed, TTC/PET or trajectory calculations changed.


## November 27 — current submission restriction and faster merges

Owner tightened GPU selection: submit ONLY reviewed yellow-line cameras with
exactly one unique corresponding facility reference distance. This supersedes the
37-clip selection below. All37attempt02 jobs were cancelled before preparing the
restricted attempt03. ONLY Daniels Path qualifies in this batch:10positive
15-minute clips,11Excel cyclists,27ft reference. Winter Park32/67ft and
Baxter25/48ft are excluded; their27website entries and previous Slurm receipts
are retained with an explicit owner-stopped reason. Do not restart those entries
without new evidence satisfying the selection rule. No substitute sites were queued.

The quarter-batch creation/submission tools check visibility and distance evidence,
and the API refuses Retry for an ineligible positive-quarter entry. Retry retains
the selected900-second source window and the compatible cluster encoder settings.
Eligibility uses the owner's reviewed visibility record, scoped to the reviewed
footage; it does not establish clear stripes in every frame/year or supply endpoints.
Actual timing-line geometry still requires camera-view markings.

Batch remains `reports/positive_cyclist_hours/20261127T061629Z_7b67c560/`.
`attempt02_plan.json`, `code_attempt02.zip` and `_SUBMITTED_attempt02` preserve the
cancelled attempt. Current plan uses restricted03 remote directories and the same
Daniels website IDs. `selection_policy_audit.json` records eligibility/exclusions;
current `review_order.csv` now lists ONLY10Daniels clips; the superseded37-entry
list is `review_order_attempt02.csv`. Resume the current plan, not older snapshots.

ID merge, selected-object merge and undo now support compact responses. The frontend
receives only changed identities; merged source IDs get small hiding patches and the
kept ID receives combined trajectories. Full before/after audit snapshots remain on
disk and undo protections remain unchanged. Targeted speed analysis covers affected
IDs only; interactions are marked pending and refreshed separately. Stale assisted
paths for changed IDs are cleared so old identity paths cannot obscure the new track.
Untouched trajectory arrays retain their references and cached frame indexes.

Read-only Pleasant Hill benchmark:65,989,689byte saved state versus93,577byte merge
response; merge0.0046s, targeted calculation0.0913s (excludes load/save/network).
Original saved state hash unchanged. Actual in-memory merge→calculation→undo also
passed existing fingerprint guards. Report:`reports/review_performance/20261127/merge_benchmark.json`.
Verification:313Python tests, production frontend build, compact selected-merge
browser regression (including preserved estimated gap boxes) and frontend edit/undo
patch tests passed. API restarted with new code (PID63903,port8000).
Restricted submission verified:10Daniels receipts,2processing/8queued; all27
excluded remote jobs inactive. Current receipt `_SUBMITTED` lists only the10
allowed IDs plus27exclusions. See `restricted_submission_verification.json`.



## November 27 — authorized low-count 15-minute GPU batch

Owner requested the smallest count groups with speed evidence and quarter-hour
clips. After source audit, owner chose Baxter instead of Daniels Sidewalk because
no matching sidewalk speed reference was found. Submitted/prepared set:
Daniels Path:10 positive quarters/11 Excel cyclists; Winter Park Rd Speed:11/11;
Baxter:16/35. Total37clips,555minutes,57counted cyclists. These are targeted
positive-bin samples, not complete-recording detection evaluation. All37 GPU
submissions have durable Slurm receipts and are registered in the website; final
library check:2processing,35queued,37correct quarter-hour count labels.
See `_SUBMITTED` and `website_verification.json` in the batch directory. Nominal archive
clock mappings still require visible-clock confirmation.

Batch: `reports/positive_cyclist_hours/20261127T061629Z_7b67c560/`.
`plan.json` contains durable website IDs, remote directories and Slurm receipts;
`review_order.csv` lists chronological quarter-hour review order. Site-specific
`*_quarters.json` preserve workbook row numbers, original input hashes and offsets.
`speed_reference_audit.json` records source samples and distance ambiguities.

Use `cyclescope/.venv/bin/python -m tools.queue_positive_cyclist_quarters --resume
reports/positive_cyclist_hours/20261127T061629Z_7b67c560 --submit` on one line to
resume an interrupted submission without duplicating jobs. Existing transport
receipts and two afterany chains limit concurrency to two GPUs. The API monitors
registered jobs and imports their selected15-minute video/result. No CPU detector
fallback. API restarted before the corrected submission (PID59306,port8000).

New worker `prepare_video` extracts the requested source hour from archive if needed,
then decodes/trims only the requested900seconds inside Slurm with ffmpeg/4.3.1 and its compatible `-vsync 0` option.
Canonical source symlinks are replaced at the job path, never modified in place.
Content-hash receipts make retry safe. Session clocks begin at the selected quarter.
Original source-window metadata remains in remote_source and result meta.
The count-comparison service supports exact quarter manifests and rejects wrong
source windows/durations; the UI labels15-minute versus full-hour counts explicitly.
Repeated direction headers in Winter Park are summed without losing channels;
raw per-column counts are retained. Historical hourly total selection is unchanged.

Speed references: Daniels Path11samples,27ft; Winter Park travel lane13samples,
32/67ft candidates; Baxter travel lane14samples,25/48ft candidates. Sample totals
are not identity matches to count-workbook riders. No ambiguous distance is chosen,
no gate geometry is invented, and speed/TTC/PET formulas are unchanged. New camera
views still need actual timing-line endpoints; reuse only an unchanged camera view.

Verification:310Python tests, frontend production build, browser regression for
quarter/hour count labels, class filters and pedestrian speed exclusion passed.
Synthetic trimming verified exact duration, original-file preservation and retry
idempotence; no production review annotations were changed by tests.

Cluster compatibility correction: attempt01 used ffmpeg/n6.1, whose encoder list
lacks libx264. Initial encoding failed before inference; the remaining batch jobs
were cancelled. `attempt01_plan.json`, `code_attempt01.zip`,
`submission_attempt01.log` and `_SUBMITTED_attempt01` retain the original receipts.
The corrected attempt uses new retry02 remote directories and the SAME website
IDs. A CPU-only actual-source encoding check (Slurm52988904) completed successfully:
3requested seconds produced3.003seconds of H.264 video. Evidence is in
`encoding_check_result.json` and `encoding_check.log`. No detector inference ran on
a login node. The full310-test suite passed after compatibility changes.
Corrected attempt02 has all37durable Slurm receipts and the same37website IDs;
final verification:2processing/35queued,all37quarter labels correct. The first
GPU source-window receipt confirms899.9991seconds selected with zero truncated
end time; pipeline entered inference after trimming. See
`first_gpu_source_window.json` and current `website_verification.json`.


Source-hour duration in that check was3598.598589seconds, rather than3600.
Worker records requested/effective windows and any truncated_end_s, retains the
available boundary frames, and does not extend a video with invented frames.
Count differences are withheld for truncated15-minute coverage. This does not
verify or adjust filename-to-camera clock alignment. Generic local trimming keeps
its existing modern FFmpeg flags; legacy flags apply only to this remote request.



## November 27 — faster object review and source count ranking

Object selection previously triggered full observed/reconstructed interaction analysis
and returned the entire video state. The Pleasant Hill 08:00 state is 65,989,689
bytes. The frontend now requests compact patches for class/review edits and speed
contact clicks. Automatic review marking saves in the background, without freezing
object selection. Class changes recalculate only the edited object's speed and mark
interactions pending; opening Interactions or clicking Refresh interactions computes
fresh pairs. Two-click speed contacts recalculate only that object's speed. Existing
formulas, thresholds, original observations and audit histories are unchanged.

Array-backed frame indexes are cached, and paused overlays redraw only when their
frame, selection, canvas size or drawing state changes. Revision checks prevent an
older edit/interaction response from overwriting newer edits. Legacy full API
responses remain supported. Full state load/save still costs time; this is not a
database migration or an optimization of initial video loading.

Read-only benchmark: full analysis 4.332 s; metadata calculation 0.000080 s,
contact-speed calculation 0.207 s, class calculation 0.0023 s; compact responses
1,133 / 6,991 / 1,912 bytes respectively. These exclude network and disk writing;
JSON loading took 0.367 s and serialization about 0.39–0.47 s. Source state bytes
were unchanged. See `reports/review_performance/20261127/benchmark.json`.

Smallest exact Excel study groups: Daniels Path 11, Winter Park Rd Speed 11,
Daniels Sidewalk 12, Aloma Sidewalk 19, S Orange NB 25, Clay Ave 26. Source:
`Bike Lane Study Counts/ground_truth_bicycle_counts_v2.csv`; ranked export:
`reports/review_performance/20261127/lowest_cyclist_counts.csv`. These are totals
across each group's recorded date/facility/direction coverage, not comparable hourly
rates or a GIS-wide ranking. Keep separate facilities and recording periods labeled.

Verification: final full Python suite passed (306 tests, including six fast-edit
regressions); frontend production build and compact patch/index tests passed. Two-click browser entry, correction, red dots and reload
persistence passed with mocked writes.
Delayed-review responsiveness and selected-merge browser regressions also passed.
Service restarted after confirming no active processing jobs; API PID 54241, port
8000, jobs endpoint HTTP 200. Refresh the browser to use the updated frontend.




## Latest UI/data fix — Pleasant Hill speed comparison

Popup backdrop dismissal now requires the pointer to start and finish outside the
dialog bounds; selecting/dragging text or interacting with its controls does not
close it. Close/Escape and deliberate outside clicks remain available.

Current per-video cyclist gate speeds load lazily via GET `/api/current-speed-comparison`.
The new service reuses production gate-speed formulas and saved overrides, excludes
hidden/noncyclist tracks, reports sample size/missing reasons/source counts, and
invalidates cached summaries when saved states change. No interaction recomputation
or original data edits. No pooled site mean (overlapping videos may duplicate riders).
The dialog defaults to current results with a video selector and Refresh current
speeds; historical export is retained under a collapsed labeled section.

Verified Pleasant Hill08:00 job16f2efafd3:6 active cyclist tracks with speeds,
mean9.038262mph;3 reviewed two-click contacts +3 automatic gate speeds.
Old n=2/9.12automatic/8.99318reviewed describes one14.99-minute historical clip.
Excel9.87mph has41reference speed observations, not the current hour's population.
No original CSV/Excel/job annotations were modified. API PID19119, port8000,
`/tmp/cyclescope-api-recovery.log`. Current-speed unit/cache tests and live GET-only
popup/text-drag/video-select/refresh regression pass. Full verification:300 Python
tests, frontend build, current-speed browser test and full overview regression passed.

## Current status — read first (latest November 24)

- Authoritative current calculations and limitations:
  [Research briefing: current implementation](docs/RESEARCH_BRIEFING.md#current-implementation--latest-november-24-update).
- Assisted reconstruction and estimated TTC/PET now run by default for
  uncalibrated image-space videos with at least two usable anchors per object.
  This supersedes earlier display-only/opt-in statements below. Original
  observation-only metrics, calibrated calculations and two-click speeds remain.
- Default inference: timestamp-linear boxes, maximum 2 s anchor gap, maximum
  0.5 s final continuation. Estimated velocity is a retrospective two-position
  secant. Results are separate `estimated_metrics`; no reconstructed point is
  silently promoted to an observed sample. `analysis.assisted_paths` is a derived
  response for overlays. No global detector/model replacement was made.
- #11/#14: review bookmark131/3.925s; estimated TTC0.196854s; simultaneous
  image-overlap gap0s, **not sequential PET**. Observation-only timings remain
  insufficient. No validated physical clearance, mph or near-miss probability.
- Review defaults to whole image without timing lines/outline. Scope controls are
  collapsed under Advanced settings. Manual possible-near-miss flags and review
  bookmarks are audited and exported separately from scientific evidence.
- API last started PID16991 on8000, log `/tmp/cyclescope-api-recovery.log`.
  Verify the process rather than assuming this PID will remain current.
- Latest validation: **298 Python tests**, frontend build and estimated-metrics
  browser check passed. Live GET left saved state bytes unchanged.
- Latest exact evidence:
  [estimated_timing.json](reports/trajectory_recovery/20261124/estimated_timing.json).
  Earlier recovery experiments remain unsuccessful as visual tracking validation.
  Earlier PDF/LaTeX/source manifests are dated snapshots and have not been regenerated.

The dated entries below preserve operational history; current status above takes
precedence where behavior changed later on the same day.

## Bulk interaction Keep/Dismiss — November 24

Review → Interactions → **Select multiple interactions** now offers per-pair
checkboxes, **Select all shown**, **Clear interaction selection**, **Keep selected**,
**Dismiss selected**, and **Mark selected unreviewed**. Select-all follows the current
comparison filter. Filter or actual scope changes clear selection; errors retain it.
Successful batches clear selection and show a saved confirmation. The new Dismissed
filter allows restoring dismissed pairs. Single-pair actions remain available after
exiting selection mode. Keep is review triage, not a validated near-miss label.

`PUT /api/jobs/{jid}/events/bulk` validates all keys against one fresh analysis before
changing decisions. Missing candidates reject the whole batch. It saves once and
audits each changed pair with prior/new decision, batch ID, timestamp, anchor and
scope. Repeated identical decisions do not create duplicate audit entries. It follows
existing decision behavior by reopening review completion. Trajectories, speed and
TTC/PET calculations are unchanged. No production research decisions were changed
while testing; browser writes were mocked and backend tests used fixtures.

Validation: **256 Python tests passed**, frontend build passed, new bulk browser test
passed for scoped multi-selection, Keep/Dismiss/reset, failed-save retry, saved
confirmation and mobile layout. Existing scope and interaction-display browser
regressions passed. Four pre-existing FastAPI lifespan deprecation warnings remain.
The LaTeX/PDF methodology report is the earlier November24 snapshot; its statement
that bulk interaction controls are pending predates this implementation. Current
feature status is recorded here and in the maintained research briefing.


## Methodology and results report — November 24

Created `docs/CYCLESCOPE_METHODS_RESULTS.tex` and compiled the seven-page
`output/pdf/CYCLESCOPE_METHODS_RESULTS.pdf`. Share the PDF for professor/paper
planning and the LaTeX source for Overleaf or later editing. The maintained
`docs/RESEARCH_BRIEFING.md` now stores the detailed November24 source audit:
custom TTC/PET formulas and functions; physical versus image-space assumptions;
parallel-following cases; exact/rounded TTC zero; shared-cell overlap versus PET;
calibrated frame/FPS and centred-fit differences; three-common-fit PET restriction;
missing-box rendering and current quality-refresh limitations.

The report covers RT-DETR/ByteTrack/X-CLIP, human review, two-click gate speeds,
TTC/PET equations, scientific limits, references, source map and dated saved results.
The 373-pair /152-overlap /75-sequential /125-insufficient /21-no-shared-occupancy
snapshot is from November23. The facility-filtered historical speed export is from
November19:62 review rows (43 matched,14 excluded,5 unknown),21 usable manual and21
automatic entries. Aloma/University manual means19.37/16.98 and workbook references
13.58/9.49 were checked against their CSV sources. These are historical mapping
comparisons, not a fresh recomputation of current two-click annotations or rider-level
validation. No current model-quality percentage is invented.

`docs/CYCLESCOPE_REPORT_SOURCES.json` fingerprints the code, CSV/JSON evidence,
Markdown, LaTeX and compiled PDF. The working tree has pre-existing uncommitted
changes; HEAD alone is not the report's source snapshot. Compile with:
`tectonic --outdir output/pdf docs/CYCLESCOPE_METHODS_RESULTS.tex`.
Tectonic compilation passed without warnings; all seven pages were rendered and
visually inspected, with page bounds, numeric contents and reference links checked.
PDF inspection dependencies were installed in a temporary environment, not project
requirements. Application code, model outputs and original annotations were unchanged.

Still pending from the owner's preceding UI request: explicit model-quality Refresh,
bulk Keep/Dismiss, and investigation/fixes for missing interaction boxes. The owner
then requested a read-only audit and this documentation task; those implementation
requests have not been represented as completed.


## Plain-language interaction review and optional scope — November 23

The next implementation stage is complete: compact cards, one collapsed legend,
clear Watch / Keep / Dismiss actions, comparison-category filters, both selected
objects visible regardless of object filters, optional area overlay (off by default).
Technical evidence, sampling bounds, footprint sensitivity, review flags and raw
metric provenance remain available in collapsed details and full JSON exports.
Keep means a close interaction worth review, not a confirmed near miss. Existing
stored `confirmed` values remain compatible; exports now provide `kept_interactions`
and explain the historical `near_misses` alias. New decisions have timestamped audits.

Optional image-space scope: `PUT /api/jobs/{jid}/interaction-settings` accepts explicit
pair types and an optional convex polygon (3–32 corners), clipped to the yellow-line
strip. Defaults remain cyclist–vehicle and pedestrian–vehicle. Cyclist–cyclist and
cyclist–pedestrian are opt-in; no self-pairs or duplicate reversed pairs. Polygon
validation rejects nonfinite/outside/crossed/concave/empty outlines before changing
state. Scope has per-video provenance/audit and is included in JSON exports. This
endpoint rejects calibrated jobs; existing calibrated calculations are unchanged.
Existing speed / two-click crossing calculations, pixel kernels and numerical
thresholds remain unchanged. Saved annotations were not edited during verification.

Fresh current-state audit:14 videos,373 candidates,152 simultaneous overlaps,
75 sequential PET,125 insufficient PET and21 no shared occupancy. Default and
explicit legacy scopes have identical raw results; all14 raw event arrays also
match the prior audit. Some source-state hashes changed since the older audit,
so new hashes are recorded rather than pretending the old snapshot is current.
See [scope report](reports/interaction_review/20261123_scope/REPORT.md).
A frozen30-pair sample (seed20261123) and metric-hidden CSV are prepared; zero
new human labels, no measured candidate precision or near-miss rate. The sample
is not a completed blinded experiment. Current-metric cards expose values.

Remaining data-dependent phases: human candidate-category labels, an independent
scan for missed interactions, continued rider/speed review, and matching measured
same-plane landmarks for a calibration pilot. GIS points and the25-foot length
cannot supply a full homography or lateral clearance. No inferred road widths,
automatic ID merges, new model runs or HiPerGator submissions were made.


Validation for this interaction stage: **248 Python tests passed**, frontend build
passed, updated compact-card/overlap fixture and pixel-status fixture passed, new
scope/decision browser fixture passed (including polygon clicks, full-zone reset,
save confirmation and mobile controls), and bulk/identity/speed browser regressions
passed. Read-only live08:00 checks:22 candidates,14 overlap /2 sequential results,
excluded distant #3 pairings, correct context jump and refresh, zero API mutations.
Four pre-existing FastAPI lifespan deprecation warnings remain. The dev reload worker
stalled during backend reload; the stale worker was restarted and API checks passed.

## Bulk object corrections — November 23

Review → Objects now offers **Select multiple objects**. Check individual objects
(or click their rows), **Select all shown**, then **Delete selected** or choose a
class and **Apply class**. Selection respects the class filters; changing filters
clears selection. Checkbox/row selection in bulk mode does not auto-review objects.
Successful edits save immediately, show confirmation and clear selection; failed
saves retain selection. Deletion remains soft: exit selection mode, enable
**Show deleted and hidden**, select the object and use Restore. Bulk class changes
are relabeling, not ID merges. Tracking IDs remain separate.

`POST /api/jobs/{jid}/tracks/bulk` validates the entire selection before mutation,
rejects missing/hidden/merged tracks, and performs one analysis refresh/save per
batch. Each changed object has an audit entry with a shared batch ID, previous and
new values; edits mark objects explicitly reviewed. Original detector classes,
tracks, observations and speed contact records are retained. Existing derived
speed/count/interaction logic and review-completion invalidation run unchanged.
No saved research annotations were edited during testing.

Validation: **235 Python tests passed**, frontend build passed, new mocked bulk
browser test and existing identity/speed browser test passed. Coverage includes
filter-scoped selection, no incidental auto-review, relabeling, soft deletion,
retry after errors, mobile controls, atomic rejection and original-data retention.
Four existing FastAPI lifespan deprecation warnings remain.


## Simplified professor-facing Overview — November 23

Frontend-only redesign of Overview / Archive and study evidence. Default screen now
has three global totals (96 mapped study locations,9085 archive videos, rounded summed
playback hours) and one alphabetical paginated browse list. Three plain-language views:
Locations, Recordings, Speed comparisons. Search, accurately scoped count/recording-year
filters and bicycle-count filter remain.12 rows per page; unknown dated counts show
Not established rather than implying measured zero. Different devices/views stay separate.

New `ArchiveExplorer.jsx` provides focused native-dialog details: source counts and
workbook coverage, contextual count disagreements, reviewed yellow-line observations
with facility/direction distances, and candidate recording links. Raw attributes,
coordinates and notes are collapsed. Yellow-line observations remain study-group
observations, not proof for every camera; no automatic transfer of gate geometry.
Speed comparisons show the existing14 workbook reference groups /9 historical clip
comparisons, explicitly labeled exploratory and fixed historical exports. No means,
source conversions, count reconciliation, match confidence or metric formulas changed.

Full former overview lives in `ArchiveResearch.jsx` under a CLOSED-by-default
**Research data & downloads** disclosure. It is lazily rendered only when opened.
All180 raw evidence rows,96 named sites,97 GeoJSON records,32 attributes,14 timing
visibility groups, camera/site crosswalk,48 Lakemont hours,26-site reconciliation,
source manifests/fingerprints, caveats and existing downloads remain. Whole dashboard
JSON download is deep-equal to the API response. Lakemont detail links directly into
the hourly investigation. Analyze/upload/library/review workflows unchanged.

Mobile location/recording rows become compact cards; speed tables scroll within their
container. Native dialog traps focus, supports Escape and returns focus to its launcher;
arrow/Home/End keys switch browse tabs. Empty/error/loading states included. Reduced
repetition, filenames, technical fields and warnings on the main browse screen; necessary
limitations remain contextual in details or complete in the research area.

Validation: Vite production build passed; new GET-only overview browser check verifies
pagination, search, count/year filters, unknown dates, location/recording/speed dialogs,
keyboard/focus behavior, historical values, complete JSON equality, full research tables,
97-record GeoJSON, and390px mobile layout without page overflow. Existing coverage browser
check updated for the new research disclosure and passed (180/96/48,26 unmatched rows,
May2 counts108/104). Zero annotation mutations. SHA-256 check confirms all25 captured
backend/config source files unchanged. No Python/calculation changes or database migration;
previous224-test backend result remains the prior audit, not a new test run this turn.

## Complete candidate crosswalk and Lakemont source audit — November 23

Added Overview / Archive and study evidence / **Coverage & hourly counts**. All180
rows preserved:179 archive groups +1 reference-only row. Explicit curated aliases
in `data/site_crosswalk/recording_gis_candidates.json`; no fuzzy automatic join or
physical camera assertion.132 entries have one name candidate,11 weak corridor,
11 ambiguous alternatives,26 unmatched (19 distinct labels). GIS side:83 sites have
at least one single-name archive candidate,10 only weak/ambiguous candidates,3 no
saved linkage: US17/92 Maitland53, Shingle Creek Trail JYP68, Shingle Creek Trail
Obama Pkwy69. No independently verified physical camera/GIS matches claimed.
All180-entry /96-site tables, IDs, dates, caveats and downloads are available.

Lakemont: original Bicycles and Pedestrians each have192 quarter-hours over48h,
May1 00:00–May3 00:00,2019. Total238 bicycles /179 pedestrians; day1=130/75,
day2=108/104; bicycles137 southbound /101 northbound. Bike-lane113 (with108,
facing5), sidewalk125. GIS251/179 and sidewalk125 match only the latter components;
GIS roadway field126 vs workbook lane113 localizes the numerical13 difference,
but GIS alias says roadway(with), so category equivalence is not established.
GIS end time/duration, directions, camera identity and aggregation history absent.
No provenance explains the cause conclusively; do not invent a correction.

Primary cached channel totals match direct192-row sums. Sorted Bicycles(2) has the
same timed count rows, not additional observations. All48 May1–2 exact chunk paths
appear in saved ZIP listing and per-source nominal-hour inventory. Mapping score0.50
and clock filename-inferred; all48 unprobed and exists=0 at the old extraction path.
This is verified listing evidence, not physical camera identity/current remote existence
or decoded coverage. Initial inspection found April3 session too; checking the entire
listing resolved it: BL Lakemont has96 files across the two deployments, including
all48 May1-session chunks. SSH control session was unavailable; no fresh remote check,
Duo request, inference or HiPerGator job.

Audited original own-site bicycle channels across26 candidate GIS groups. All corresponding
CSV own-site totals match originals once embedded other-site channels are separated.
Same-start-date unresolved numeric differences: Livingston222 vs170 (+52), West Orange/
Park154 vs156 (-2), Pleasant Hill110 vs56 (+54, workbook only30.25h), and Lakemont(+13).
Other sites often span multiple start dates: do not pool them as matched truth.
Alafaya West all-channel496=own251+embeddedEast245 matches GIS496; S Orange NB79=
own25+embeddedSB54 matches GIS79. University North337=own95+embeddedother242 matches
GIS337, while its separate South workbook248 gives343 when dedicated files are pooled.
These are aggregation/version clues, not proven import history or detector errors.

Outputs: `reports/site_coverage/20261123/REPORT.md`, CROSSWALK.md, LAKEMONT.md,
OTHER_SITES.md; recording_to_gis.csv, gis_site_coverage.csv, lakemont_hourly.csv,
lakemont_original_channels_15min.csv, other_site_counts.csv, coverage.json. Reproduce
with `PYTHONPATH=. cyclescope/.venv/bin/python tools/audit_site_coverage.py --output
reports/site_coverage/20261123`. Original GIS/XLS/CSV/inventory sources hashed before
and after; unchanged. Read-only adapter `coverage.py`; no metric code changes.
Validation:224 Python tests passed (4 existing lifespan warnings), Vite build passed,
GET-only live browser verified180/96 rows,26 unmatched,48 hours, May2 totals108/104,
26-site comparison and full JSON download. Source data, models and annotations untouched.

## Yellow-line overview and storage/results clarification — November 23

Added a source-backed expandable table under Overview / Archive and study evidence:
`Yellow-line visibility & workbook distances`.14 study groups,8 owner-observed visible,
6 not observed in reviewed footage; all other sites unknown. Uses the saved November17
owner visibility review plus exact workbook reference rows grouped by facility/direction.
Pleasant Hill Path25ft; Baxter East25ft /West48ft; multiple lengths remain explicit,
never averaged or assigned to an unidentified gate. Owner instruction that corresponding
Excel distance equals visible lines is retained, not claimed as an independent survey.
Non-visible groups show workbook timing lengths only, not identified visible endpoints.
New `timing_evidence.py` payload is read-only and does not change speed/metric code.
Validation:9 targeted backend tests passed, Vite build passed, GET-only browser verified
all14 rows and the Pleasant/Baxter values.

Checked all14 current Pleasant Hill source state SHA-256 against the latest interaction
report baseline: no changes. The November23 interaction audit therefore includes the
human edits saved at that snapshot. Live job analysis recomputes from current edits;
static reports/older speed CSV and facility workbook do not update automatically.
Historical speed comparisons must not be called current two-click result exports.

Storage assessment:74 local state.json files total about766.1MiB (largest107.1MiB),
excluding media, snapshots and other exports. No database migration performed. Recommend
free local SQLite for mutable review metadata / audit events and pointers to immutable
track files, on one persistent application server; do not blindly import all snapshots
into a constrained hosted free database. JSON historical provenance remains useful.
Sharing current single-instance app does not itself require a database migration.
Cloudflare Access has a free50-user allowance, but a custom domain and always-on hosting
can have separate costs. No Cloudflare account, public endpoint or database created.

## Interaction review and invariance implementation — November 23

Owner authorized implementation after the documentation amendment. First stage now
adds `interaction_review.py` diagnostics to pixel results without changing any raw
metric, identity, candidate, threshold or saved annotation. UI separates simultaneous
image overlap from sequential PET, showing supported selected-cell observed spans,
entry/exit sampling bounds where available and unknown/truncated full duration when
not. Raw numeric0 and historical status remain under metric provenance. Zero is not
blanket-recoded; simultaneous_occupancy provenance determines the category.

Review flags: observed same-class end/start proximity (≤0.5s,≤mean box width), sustained
same-class proxy overlap (≥3 shared frames at IoU≥0.8), multiple vehicle neighborhoods
(≥3 IDs in±2s), and low image motion (≥10 samples /≥1 continuous second /≤10% box-width
extent). All are unvalidated screening heuristics with visible evidence; no merges,
lane inference, event collapse or leading-vehicle decisions. Confirm/reject labels
refer to interactions/candidates, preserving existing stored decisions.

Fresh14-hour audit:373 events exactly unchanged, including88 TTC and227 raw PET values.
PET categories:152 simultaneous overlap,75 sequential PET,125 insufficient,21 no shared
occupancy.114 candidates flagged possible fragmentation,4 possible duplicates,221
multi-vehicle neighborhoods; counts overlap. No low-motion flags passed; sparse tracks
mean this is not proof no queued vehicles exist. 08:00 remains22 candidates with14
overlap /2 sequential /6 insufficient PET; unrelated #3–#1249..1259 remain absent.
All source-state hashes unchanged. See `reports/interaction_review/20261123/REPORT.md`,
summary.json, baseline.json and after.json; rerun tool refuses changed source states.

Scale tests distinguish ideal consistent geometry/grid scaling from actual fixed
footprint/grid sensitivity. Uniform factors0.5,0.75,1.25,1.5; axis factors0.8/1.2;
crossing/parallel/sequential/overlap/missing/no-conflict fixtures; calibrated kernels
and full calibrated estimator sensitivity. RTTC unavailable, not invented. Calibration
page explicitly rejects GIS-only camera calibration and raw degrees as ground metres.
No aerial measurements, homography, optional conflict polygon or blinded labels created.
Those data-dependent research tasks remain pending. Two-click speed code unchanged.


Validation: **218 Python tests passed**, four existing FastAPI lifespan deprecation
warnings; Vite production build passed. Synthetic browser test verifies overlap vs
sequential PET (including numeric-zero provenance), unknown/truncated duration,
review flags and no writes. Read-only live08:00 checks verify22 candidates,14 overlap
labels,2 sequential results, review flags, correct frame/PTS jumps, Refresh, exclusion
of unrelated #3 pairs and zero annotation mutations. Metric code diff is limited to
two lines appending diagnostics after existing pixel event computation.

## Owner-approved research-plan amendment — November 23

Updated `CURSOR_TASKS_CYCLESCOPE_v2.md` with a dated precedence amendment and revised
C/E requirements: retain two-click front-tire speed review; distinguish simultaneous
image occupancy from sequential PET in future presentation/reporting; flag possible
ID fragmentation without automatic merges/event collapse; specify uniform-scale,
affine and fixed-grid/footprint sensitivity tests; explicitly rule out GIS-only
camera calibration. Historical Part D bracket tiers remain identifiable as historical,
with no retrospective promotion of two-click labels into primary P/M analysis.

Only documentation changed. Scale-invariance tests are **planned specifications**,
not implemented or executed tests. Existing speed/TTC/PET formulas, thresholds,
statuses, numeric PET0 behavior, code and saved data remain unchanged. New UI,
calibration helpers, diagnostics and inference still require separate authorization.
Checked Markdown whitespace and amendment coverage; no runtime tests needed for
this documentation-only change.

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


## November 24 — look.md practical TTC/PET reliability stages

Phase 1 implemented: detailed observed-support and PET boundary diagnostics inside
expandable evidence, cross-class duplicate/class-confusion flags (human review only),
TTC-zero image-overlap explanation, and recorded-PTS exact event / separate TTC/PET
anchors. Bulk Keep/Dismiss/reset remains intact. Speed editing retains nominal-FPS
legacy behavior and the existing two-click calculations; interaction PTS navigation
is scoped to interaction review. New GET endpoint: `interaction-frame-times`.

Phase 2 implemented as offline opt-in experiments, not default calculations:
neighbor-cell occupancy episodes retain supported and uncertain evidence;
`calibrated_pair_experiment()` evaluates sequential occupancy without simultaneous
velocity-fit gating and retains legacy output. Default calibrated source untouched.

Phase 3 compared footprint 75%/125%, contact-up-5%-height sensitivity, timestamp-aware
offline linear smoothing, and two-observation velocity sensitivity. No production
interpolation, threshold relaxation, automatic merge or tracker replacement. Learned
contact and association work is pending suitable weights/raw detections/independent
identity, contact, visibility and occupancy labels.

Fresh 14-video offline replay: 373 candidates; production TTC 88 calculated / 164
insufficient / 40 no predicted collision / 81 different times. PET 75 sequential /
152 image overlaps / 125 insufficient / 21 no shared occupancy. All 14 state hashes
unchanged, and all legacy numerical results preserved. Thirty-six candidates have
cross-class review flags. Experiments changed 522 pair-variant combinations across
214 distinct pairs; this is sensitivity, not improved accuracy. The two-point fit's
147 calculated TTC values are not grounds for promotion. PET component aggregation
is overly uncertain for a default (329/373); validate boundaries/geometry first.

Results: `reports/trajectory_reliability/20261124_final/RESULTS.md`, `summary.json`,
`pairs.json`, `changes.json`. First comparison in `20261124/` predates final richer
boundary diagnostics; use `20261124_final/` for current evidence. Reproduction:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. cyclescope/.venv/bin/python -m tools.compare_interaction_reliability --output NEW_DIRECTORY`.

Do not promote any experimental estimator without independent validation. Existing
manual speed annotations, object edits, interaction decisions and audit histories
were not rewritten. No inference or HiPerGator submission was required.

Validation: 268 Python tests passed, frontend build passed, irregular-PTS helper
passed. GET-only exact-evidence/both-box/diagnostic browser check passed; mocked
bulk Keep/Dismiss/reset and two-click speed/contact correction/reload tests passed.
Browser media fixtures require HTTP range-support headers for Chrome seeking.
All 14 source states were also checked against the preceding read-only audit and
remain unchanged. Existing FastAPI lifecycle deprecation warnings remain.

### Runtime recovery after the website stopped responding — November 24

The frontend served HTTP 200, but the existing long-running Uvicorn reload parent
held port 8000 while its child no longer had a listening socket. Even OpenAPI and
library requests timed out. No queued or processing jobs were present. Graceful
termination did not release the stale processes; the identified parent/child were
terminated and the API restarted with the project virtual environment, without
auto-reload, logging to `/tmp/cyclescope-api-recovery.log` (PID at recovery: 78139).
The current frontend process was retained.

Live checks, beyond mocked regression fixtures: API OpenAPI and job library return
HTTP 200; actual Overview renders study data and video folders; actual Pleasant
Hill `16f2efafd3` opens its 22 interaction cards without browser errors. Its tab
badge is zero because all pairs are currently dismissed; the All filter still
shows 22, which is expected. All 14 saved research state hashes remain unchanged.
The earlier completion checks did not establish the health of the already-running
reload service. No metric or annotation rollback was needed for this recovery.


## November 24 — missing uploaded video, GPU packaging and model-confidence display

Located upload `aa375a3a2d`, “Screen Recording 2026-11-24 at 10.50.01 AM.mov”,
6.026667 selected seconds. It was retained under Other videos, but Slurm job
52594646 failed before inference: the remote code ZIP contained only three service
modules, while repository.py imported site_inventory/timing_evidence/coverage.
Bundle now includes all service `.py` source modules (no job data, configuration,
credentials or weights), plus the existing scientific code snapshot. An isolated
unzip/import regression validates repository import outside the local source tree.

Retried this preserved failed upload using the normal reprocess endpoint; its
pre-retry state was archived by that endpoint. New Slurm receipt: **52596338**,
observed running; final processing/review readiness is not claimed yet. No other
failed batches were retried. Current API process after loading fixes: 92289;
`/tmp/cyclescope-api-recovery.log`, no auto-reload. Avoid restarting while monitoring
this upload unless necessary; remote identity is persisted for recovery.

Video library now exposes Recent uploads above the location folders, sorted by
local job-directory creation time (not camera recording time), with status, Slurm
receipt and failed-upload details/retry link. Failed and processing rows remain
in their original folders too. Library summaries carry the preserved error.

Object Class & tracking has Model confidence & how classification works. New imports
retain original RT-DETR track mean and height-weighted X-CLIP bicyclist/pedestrian
scores. Existing remote results recover these read-only from remote-evidence.zip;
no annotations are rewritten. Original merged-member scores are shown separately.
Manual objects have no invented model score; unavailable/unscored values stay missing.
Vehicle RT-DETR confidence comes from the vehicle section of track_stats.csv; X-CLIP
is not applied to vehicles. Do not trust the old tracks.csv `xclip_label` column as
pre-rule X-CLIP winner: that exporter wrote the final label there. UI explicitly
separates weighted scores, original final label and current human class.

Method details describe RT-DETR → ByteTrack → 8-frame X-CLIP people clips, prompt
softmax/class sums, box-height-weighted track mean, and subsequent enabled rules.
Scores are neither combined multiplicatively/additively nor calibrated accuracy;
they are not per-paused-frame confidence. Speed and TTC/PET remain separate.

Clean source of the linked Colonial reference is already local:
`reports/near_miss/inputs/colonial_1708_pedestrian_car.mp4` (~60.03 s; inspected frame
has original camera timestamp and no model overlays). Fixed download endpoint:
`/api/reference-videos/colonial-1708/clean`. Historical GPU source path is recorded in
`reports/near_miss/inputs/pedestrian/pipeline_task.json` VIDEO_OVERRIDE, under
`exp_results/CLEARANCE_PILOT_20261109_203226_368050/inputs/`.

Validation: 273 Python tests pass, frontend build passes, isolated bundled import
passes. Live GET-only browser check showed the upload at top of Recent uploads,
and real reviewed Pleasant Hill #12 showed RT-DETR 78.2%, X-CLIP bicyclist 99.8% /
pedestrian 0.2%, without browser errors. Clean download returns HTTP 206 with MP4
content and attachment filename. Existing human review, speed and interaction
calculations were not changed by these fixes.

### November 24 — restore kept car #76 after merge #97 → #76

Owner reported both IDs missing in `fce6fd82f4` (clean Colonial clip). Saved merge
`b6ff9f5a769b475694a60865c7ac1d71` correctly kept #76 active as a car with both tracks.
Subsequent review audit records show #76 changed car→cyclist at 16:21:57 UTC and
bulk-deleted with #96 at 16:22:16 UTC. This was not both tracks being deleted by the
merge function. Restored only #76 to car, active/unsuppressed, using the normal audited
PATCH endpoint at the owner's request. Its 121 combined boxes and merge history are
intact; #97 remains deleted/merged_into=76. Other deletions and edits were preserved.

UI merge completion now explicitly names source and kept IDs, selects the kept ID,
opens Class & tracking, includes its class in the visible filters, clears residual
bulk selections, and jumps to the combined start. No automatic identity or measurement
calculation changed. Added a manual-car-97→76 merge regression and mocked browser
visibility/selection/confirmation coverage. Five identity tests and frontend build
passed; real review visibility also checked separately.


## November 24 — Colonial person #1 / car #76 interaction and disappearing boxes

Root causes: `fce6fd82f4` has neither timing gate nor calibration. Pixel analysis
previously returned before evaluating any pair. Review's Interactions overlay drew
only a selected candidate pair, so no candidates meant zero boxes. Closeness was
not rejected by TTC; this encounter had never reached the calculation.

Fixes: Interactions draws all active boxes by default, independently of object-class
filters; optional “Only show selected pair” narrows them. No-candidate views keep
boxes and distinguish “not evaluated” from no supported pairs. Optional “Show selected
pair trajectories” draws recent observed bottom-contact proxies only, splitting
missing frames/time gaps and excluding coasted/predicted/interpolated observations.
Manual keyframes are separate dots; no reconstructed path is invented. Trails use
recorded PTS when available and do not affect measurement inputs.

Explicit `conflict_polygon_px` can now define an image-only ROI when timing gates
are absent. No ROI is silently selected by default; no fake gates or physical scale
are created. Existing gate+ROI behavior remains clipped to the original strip;
valid calibrated calculations and all speed calculations are unchanged. The scope
editor supports Select whole image for a no-gate video, then Save interaction scope.

For this owner-requested Colonial example, saved the whole 720×480 image ROI using
the normal audited interaction-settings endpoint. There are now 12 candidates.
Pair **1-76** has approximate pixel TTC **0.2937826954 s**, observed anchor frame
**1389** (zero-based), **46.346300 s** PTS. There are 113 simultaneous velocity fits.
PET stays insufficient: 39 shared cells, with missing entry/exit boundary evidence
around the actor occlusion/track gaps (23/35 cell-passage records respectively,
not distinct encounters). Do not interpolate to manufacture PET.

A near-miss confidence percentage is not implemented: there is no validated risk
model or independent labelled set supporting that probability. Detector/X-CLIP
confidence must not be reused as a risk score. Pair remains an unreviewed candidate;
no automatic confirmation or physical near-miss claim. Snapshot and diagnostics:
`reports/interaction_review/20261124_colonial_roi/diagnosis.json`.

Validation: 276 Python tests passed, build passed, observed-trail tests passed.
Live read-only browser showed both #1 and #76 boxes plus trails at frame 1389,
12 cards, and no browser errors. Added a no-candidate overlay browser regression;
existing bulk-interaction regression also run. API restarted without active jobs
(new PID at restart: 559), logging `/tmp/cyclescope-api-recovery.log`.


## November 24 — selection-based merges and bounded display-gap estimates

Objects → Select multiple objects now offers Keep object (dropdown over selected
objects), Estimate short display gaps (default on, 2 seconds), and Merge selected.
No ID typing is needed. Supports 2–50 active same-class objects. The service validates
all sources/kept ID and reviewed-speed conflicts before committing a single result;
per-merge original snapshots, undo protection, batch membership, existing decisions,
and source identities remain preserved. Kept overlap wins. After merge, kept object
is selected, class visible, bulk selection cleared and confirmation shown. Original
advanced ID merge remains available for compatibility.

New module `cyclescope/service/gap_preview.py` interpolates ONLY display boxes between
observed sightings using recorded PTS. It does not add observations, change original
boxes, extrapolate before/after sightings or bridge intervals above the selected
limit (default 2 s, manually adjustable up to 10 s). It is endpoint interpolation,
not optical-flow or a newly trained tracker, and cannot recover hidden/turning motion.
Existing LK/RANSAC manual forward tracking remains unchanged. Derived boxes live in
`display_gap_proposal`, render dashed with “estimated gap”, and never enter speed,
TTC/PET or original trajectory observations. Observed trajectory trails stay observed.

Existing merged objects expose Estimate missing display boxes / Clear gap estimates
under Class & tracking. Display assistance has its own audit; updating a just-merged
object's preview maintains merge undo only if no intervening real edits changed the
recorded identity hash. A subsequent identity merge invalidates old display proposals
and the selected-merge flow recomputes them. Undo preserves original human data.

Endpoints: POST `/api/jobs/{jid}/merge-selected`; POST
`/api/jobs/{jid}/tracks/{tid}/display-gaps`. Current API PID at restart: 3393, no
active jobs at restart, `/tmp/cyclescope-api-recovery.log`.

Applied 2-second preview to the owner's existing Colonial car #76 in `fce6fd82f4`:
4 estimated display frames across 2 gaps. Explicit before/after comparison verified
original box arrays, observations, speeds and raw TTC/PET results unchanged. No new
identity merge was applied to existing user data during tests.

Validation: 287 Python tests pass, frontend build passes. Display-only assistance also preserves the video review-completion check mark. New mocked selection-merge
browser check covers dropdown keep choice, gap option, active kept ID, hidden source,
and dashed/labeled estimated frames. Existing bulk object actions were checked.
Live GET-only review checks the estimated-gap label for #76 at frame 1390.
Final API restarted to load the review-completion preservation fix (no active jobs),
PID 4830. OpenAPI responds and includes the selected-merge route. Live #76 estimated
gap at frame 1390 rendered with the expected label and no browser errors.

## November 24: manual corrections hidden after #15 → #11 merge
- Reproduced in job `aa375a3a2d` (6-second nighttime screen recording). #15's manual box overlapped #11's model frames; unconditional kept-ID precedence hid it. LK forward/backward/RANSAC tracking stopped after two assisted frames. This is separate from detector replacement.
- Merge now preserves both IDs in history, retains manual keys/tracking assistance, and prioritizes explicit manual corrections over detector display boxes. Intermediate manual-key boxes are display estimates; only explicit manual keys replace observation rows. Existing speed/contact formulas and interaction thresholds are unchanged.
- Merged objects retain Add keyframes / Track forward controls. Updating a merged object preserves its other detector boxes. Assisted/interpolated frames are dashed and labeled assisted; no extrapolation was added. Manual-key updates append `manual_box_audit`.
- Reapplied existing #11 keys (121,130) via audited API to repair saved display. #11 remains active; #15 remains merged into #11. Before/after copies: `reports/interaction_review/20261124_merge_manual_repair/`. Do not automatically merge other IDs or rerun detection.
- API restarted PID 7514, port 8000, `/tmp/cyclescope-api-recovery.log`. No active processing jobs at restart.

## November 24: cyclist #11 / car #14 empty interactions diagnosis
Read-only inspection of `aa375a3a2d`: no timing gate, calibration or image-review ROI is saved, so pixel analysis exits before evaluating pairs. Whole-image diagnostic replay only (not saved) finds shared occupancy for #11/#14, but insufficient TTC/PET evidence. #11 has 46 accepted observed points, 33 velocity fits, last accepted observation frame130/3.891667s; 61 coasted rows excluded. #14 is manual, with five actual keys frames130/134/143/149/161, zero continuous velocity fits. Display interpolation is not observation evidence. Their accepted observation time ranges overlap only at frame130. PET has shared cells but entry/exit boundaries missing. No evidence of merge deletion here. Detailed immutable diagnostic output: `reports/interaction_review/20261124_cyclist11_car14/diagnosis.json`. Do not relax thresholds or treat assisted boxes as observed to force a score. Next: choose explicit image review scope, and obtain reviewed motion evidence around the encounter for both participants; alternatively develop and independently evaluate a separate sparse-manual trajectory estimator with explicit uncertainty.

## November 24: whole-image default, manual encounters, recovery feasibility
Implemented owner-requested default whole-image interaction scope when neither matching timing lines nor saved ROI exists. Explicit outlines remain configurable; calibrated branch and timing-speed formulas unchanged. Added distinct not_performed / insufficient_evidence / evaluated UI states, incomplete pair counts, provenance labels for observed/manual/predicted/assisted/interpolated boxes, and direct Add correction box control for manual/merged objects. POST `/possible-near-misses` saves manual IDs/frame/note with null metrics and separate audit; JSON export includes flags. No automatic user flag was created.

Tested #11/#14 on real saved video with two-anchor forward/backward LK and installed OpenCV MIL, entirely offline. LK recovered zero mutually supported intermediate frames. MIL supports only car130–134 (3 frames), drifts across other intervals, and fails cyclist recovery. Original car130 box exceeds image bounds; experiment clips initialization only and records original. No reconstruction was promoted, no job data modified, no metric thresholds loosened. #11/#14 now appears after Refresh interactions but TTC/PET remain insufficient. See `reports/trajectory_recovery/20261124/RESULTS.md` plus both JSON outputs and `tools/test_*anchor_recovery.py`.

289 Python tests, build, and mocked interaction recovery-controls browser test pass. API PID10776, port8000, `/tmp/cyclescope-api-recovery.log`; no active processing jobs at restart. Live GET verified default whole image and preserved saved state bytes. Recovery remains experimental, not enabled globally.

### November 24: #11 jumps back after manual correction
Confirmed merged display fell back to original coasted boxes after corrected/assisted frames ended (through frame160 at the earlier location). `manual_tracker.update_display` now suppresses coasted/predicted/interpolated base display boxes from the first manual key onward, retains actual detections and original observation rows/base boxes, and records superseded prediction frames. No extrapolation is invented. Manual-box follow now starts from the edited key, not always max(keys). Reapplied #11's existing final key via audited API with tracking disabled: keys and observations unchanged, ID11 active, stale predictions hidden. Before/after: `reports/trajectory_recovery/20261124/stale_prediction_display_repair.json`. API PID12452. Speed still lacks site-specific timing lines/distance or calibration; do not transfer another video's25ft scale.

### November 24: simplify interactions and correct review playback
#11/#14 automatic anchor is frame143/4.325s (later PET shared-cell evidence), while owner identifies frame131/3.925s. Added separate audited interaction-review bookmarks, PUT `/interaction-moments/{key}`; set this pair to131. UI Show moment and pair-row playback use the review bookmark; raw event/metric anchors and values remain unchanged. Use current frame as moment lets users correct review navigation. JSON export includes bookmarks/audit. Removed confusing Exact event/three-second-preroll controls from primary actions; technical metric evidence remains in collapsed details. Pair types/review area now under collapsed Advanced settings, with whole-image default unchanged. Added concise explanation when both timing metrics lack observations. Scope/bookmark tests and frontend build pass; live API verified tracks and metrics unchanged. API PID14242.

### November 24: owner-authorized inferred assisted paths
Added explicit per-object Infer assisted path / Clear inferred path controls and POST `/tracks/{tid}/assisted-path`. Separate `assisted_path` field uses recorded timestamp interpolation between reliable observed/manual anchors, skips gaps>2s by default, and allows ≤0.5s bounded constant-velocity continuation after last anchor (API maximum1s). Display boxes clip to image bounds and stop when no visible box remains. No hidden original data replacement. Render/picking uses inferred overlay only on proposed frames; dashed inferred trails available with selected-pair trajectory toggle. Labels say inferred path. measurement_eligible=False; production TTC/PET excludes reconstruction. Manual key edits and merges invalidate stale proposals; clear/apply actions audited. Applied only to owner-requested #11 and #14; saved output `reports/trajectory_recovery/20261124/enabled_assisted_paths.json`. Both have inferred boxes at131. Live assertions: original boxes, observations, keys, IDs, speed contacts and all metric values unchanged. API PID15225. Build and focused inference tests pass.

### November 24: default reconstructed TTC/PET estimates (owner requested)
Added `service/estimated_interactions.py`: separate reconstructed calculation runs by default for image-space videos. At least two reliable/manual anchors per track; timestamp-linear interpolation with maximum2s anchor gap and bounded0.5s continuation. Estimated motion uses a retrospective two-position secant, explicitly separate from unchanged observation-only causal3-sample/0.10s OLS. Same footprint/zone/swept-overlap and occupancy kernels reused; no metre conversion or threshold changes. Inference does not make observations verified. Private derived tracks exist only in estimated calculation; original tracks/annotations/metrics/speeds untouched. Results attach as `estimated_metrics` and automatic response-only `analysis.assisted_paths`; estimate-only supported pairs can appear without losing Keep/Dismiss decisions. Calibrated calculations remain unchanged. Overlay uses automatic paths and labels inferred positions. Primary UI uses observed numeric results when available, otherwise estimated result/status. Simultaneous overlap is shown as estimated0.00s image overlap, not sequential PET or physical collision.

Live #11/#14: estimated TTC0.196854s at134/4.033333s, simultaneous image overlap at137/4.125s. Original TTC/PET remain insufficient. Footprint sensitivity at75/100/125% gives0.357802/0.196854/0.035907s; not confidence intervals. No validated risk percentage. GET verified saved state bytes unchanged. Detailed report `reports/trajectory_recovery/20261124/estimated_timing.json`. No forced numbers for nonconflicting paths, missing boundaries, long discontinuities or fewer than2anchors. JSON exports include estimates/provenance. API PID16991. Added sparse-crossing, parallel, sequential, two-point, state-preservation and real-pair tests plus estimated-metrics browser fixture.

### November 24: owner corrects #11/#14 encounter interpretation
Owner identifies #11/#14 as sequential passage, not simultaneous physical occupancy.
Keep this human interpretation separate from the current algorithm's zero image-
footprint occupancy gap. No reliable sequential PET value is established, and zero
must not be substituted for it. Deck v13 corrects the example and flags proxy/event
interpretation disagreement. No trajectory/threshold/metric code or original
annotations changed in this correction. Also corrected a PPTX export issue: range
edits changed previews but left stale imported inline text in v12; v13 commits edits
through structured text setters and verifies actual exported XML/reimport renders.
