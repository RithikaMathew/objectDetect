# CycleScope research briefing — November 24, 2026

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
[hosting and storage instructions](CYCLESCOPE_HOSTING.md) (from repository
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


This is the single research overview to share with Claude or a collaborator.
It covers the current implementation, assumptions, human review, results and open
questions. [HANDOFF.md](../HANDOFF.md) is the operational change log, with exact
report paths. [The task file](../CURSOR_TASKS_CYCLESCOPE_v2.md) contains proposed
research protocols, some superseded by later owner instructions; it is not a list
of completed features. The dated historical material below preserves earlier
experiments and must not override this current overview.

## Current implementation — latest November 24 update

**Read this section first.** It supersedes earlier same-day descriptions of opt-in
whole-image review and display-only assisted paths. Earlier reports remain dated
snapshots; their counts and numeric results have not been recomputed for the new
estimated layer. The current source of truth is the code and saved annotations,
not the earlier LaTeX/PDF snapshot.

### Detection, identity and correction

RT-DETR supplies detections, ByteTrack supplies track identities, and X-CLIP helps
classify person/rider tracks with the existing pipeline rules. These were not
replaced. Model class confidence is not a near-miss probability. Human review can
correct classes, add bounding-box anchors and explicitly merge IDs. Original merge
snapshots, manual annotations, speed contacts and interaction decisions are retained.

Manual keys override overlapping detector display boxes after a merge. After the
first manual correction, stale coasted/predicted base boxes are suppressed from the
merged display so the box does not jump back to its old position. Original rows
remain stored. Editing a key starts the existing LK/RANSAC tracking assistance at
that frame; tracking can stop on uncertainty. This is distinct from path inference.

### Two interaction layers

| Layer | Inputs and motion | Meaning |
|---|---|---|
| Observation-only | Reliable detections and explicit manual anchors; causal local OLS on at least 3 consecutive samples spanning 0.10 s, within a 0.5 s history | Original image-space result; predicted/coasted/interpolated rows excluded |
| Reconstructed estimate | At least 2 usable anchors per object; timestamped linear box interpolation and retrospective two-position secant velocity | Separate estimated image-space result; positions and motion between anchors are assumptions |

The reconstructed layer now runs **by default for uncalibrated videos**, without
changing the calibrated calculation branch or promoting reconstructed rows to
verified observations. It can add supported estimated-only candidates. It preserves
review decisions by pair key and stores values separately as `estimated_metrics`.
The UI shows an observation-only numeric result when available; otherwise it shows
the estimated result or an explicit failure/no-conflict status. JSON exports include
both layers and reconstruction provenance.

For anchors at actual decoded presentation times `t0`, `t1`, each bounding-box
coordinate is inferred as `b(t) = b0 + (b1 − b0)(t − t0)/(t1 − t0)`. Gaps longer
than **2 seconds** are not bridged by the default estimated calculation. A final
constant-motion continuation is limited to **0.5 seconds**, clipped to the image,
and stops when the visible box becomes too small. These are modeling limits, not
validated visibility or safety thresholds. Two anchors do not establish the path
through an occlusion, an identity match, or real-world distance.

Estimated velocity uses `v = (p1 − p0)/(t1 − t0)` for adjacent positions on the
reconstructed path, including a forward difference at a run's first position. This
is a retrospective secant calculation, not the observation-only velocity fit and
not an online tracking claim. The anchor inference can use later human corrections.
No independently validated geometry-error or probability interval is available.

### TTC, PET and review timing

Both image-space layers reuse the existing numerical footprint/occupancy kernels:

- Footprint proxy: box width × bottom 15% of box height, centered at its bottom
  contact proxy. These are image rectangles, not measured physical footprints.
- TTC: find the earliest future overlap of two constant-velocity footprint proxies
  inside the review zone, within a **5-second** horizon. Equivalently, intersect the
  per-axis time intervals satisfying `|r_i + v_i τ| ≤ hA_i + hB_i`, with `0 ≤ τ ≤ 5`.
  The footprint sensitivity calculation uses 75%, 100%, and 125% sizes; it is not a
  confidence interval. Zero can mean existing image overlap, not physical collision.
- Sequential PET: build shared grid-cell occupancy episodes. Grid width is
  `max(2, min(image_width, image_height)/60)` pixels, i.e. 8 px at 720×480.
  Search passages up to **10 seconds** apart. With exit bracket `[e0,e1]` and entry
  bracket `[i0,i1]`, the sampling bounds are `[i0−e1, i1−e0]`; the existing kernel
  reports the midpoint of `[max(0,i0−e1), i1−e0]` only when ordering is supported.
  In the estimated layer these boundaries can be reconstructed, not observed.
- Simultaneous image occupancy is presented separately from sequential PET. A zero
  image-overlap gap must not be reported as a measured sequential PET or collision.

No timing lines or saved outline now means **whole-image review by default**.
Matching yellow lines still define the existing monitoring strip; saved outlines
can restrict it. Pair types and area restriction are optional Advanced settings.
No image outline or GIS point supplies physical calibration.

Analysis not performed, insufficient tracking evidence, and completed analysis with
no supported interaction have different states. Two points can define a proposed
path but cannot guarantee finite TTC/PET: parallel separated paths may not collide,
tracks may be discontinuous, boundaries may be truncated, and no shared area may
exist. The system does not force a numeric value to classify every pair.

A separate audited **review bookmark** controls where Show moment opens the video.
It does not alter the frame used as calculation evidence. A reviewer may save a
**possible near miss** with pair IDs, frame and note even without timing metrics;
this record has no invented metric or confidence value. Keep/Dismiss remains review
triage. No universal TTC/PET near-miss threshold or risk percentage is validated for
this footage.

### Speed remains separate

Existing two-click speed workflow is unchanged: mark the front-wheel crossing of
each timing line and use their supported physical separation. Average speed is
`distance_feet / elapsed_seconds × 3600/5280` mph. It is available for cyclists and
vehicles, not pedestrians. A supported calibration can supply the existing other
speed calculations. Assisted pixel paths alone do not provide mph, and another
camera's 25-foot distance must not be transferred to an uncalibrated video.

### Current versus historical site speed comparisons

Overview speed comparisons now separate the Excel study reference, current saved
per-video crossing speeds, and a collapsed historical selected-clip export.
`current_speed_comparison.summarize` reuses `gate_speed.apply` on active cyclist
tracks only, then applies explicit saved speed overrides. It does not run the
reconstructed interaction layer or infer mph from pixels. Deleted/suppressed tracks
and pedestrians are excluded. Each mean's sample size is the count of active
cyclist track IDs with a usable speed, not video hours, all detections, or proof of
independently matched riders. Opening/reviewing a track alone is not a speed annotation.
Automatic coarse crossing estimates are identified in the source breakdown.

For Pleasant Hill, the old **9.12 mph automatic / 8.99318 mph manually reviewed,
n=2 each** comes from one **14.99-minute** historical selected clip in
`manual/analysis/same_video_comparison.csv`. It does not automatically include
later human-in-the-loop hour reviews. The Excel reference is **9.87 mph, 41 speed
observations**, a different reference sample; the historical CSV's study mean9.86
uses an earlier conversion and is not silently substituted for the current reference.

Current job `16f2efafd3` (November12,2019,08:00–09:00) has **6 active cyclist tracks
with speeds, mean9.038262 mph (display9.04)**. Three use explicit two-click crossing
contacts and three use automatic line crossings. This is a current mixed-source
crossing-speed mean, not an exclusively manual mean or a validated accuracy score.
The selector keeps videos separate because uploads can overlap and contain the
same riders. Site matching uses the existing recording-camera alias mapping; it
does not establish rider correspondence to Excel. Refresh current speeds rereads
saved edits, with cache invalidation by state-file modification time/size. Historical
CSV and Excel data are preserved. See `cyclescope/service/current_speed_comparison.py`
and GET `/api/current-speed-comparison?location=Pleasant%20Hill`.

### Current cyclist #11 / car #14 example

**Latest owner interpretation:** the cyclist and car pass through the conflict area
sequentially. Do not describe the physical encounter as confirmed simultaneous
overlap. The software's zero proxy-occupancy gap below is a conflicting image-space
model output, not a valid sequential PET measurement or a verified event label.
A reliable numeric sequential PET for this encounter has not yet been established;
conflict-area definition and entry/exit evidence need validation. The slide example
now presents this discrepancy explicitly. No numeric metric was overwritten.

Job `aa375a3a2d`, nighttime screen recording: the review bookmark is **frame 131,
3.925 s**. The observation-only TTC/PET remain insufficient. The reconstructed layer
returns **estimated TTC 0.196854 s** at frame 134 / 4.033333 s. Footprint sensitivity
is **0.357802 / 0.196854 / 0.035907 s** at 75% / 100% / 125% sizes. Estimated shared
footprints overlap simultaneously at frame 137 / 4.125 s: the raw occupancy gap is
**0 s**, explicitly not a sequential PET measurement or proof of physical contact.
The review frame, TTC evidence frame and occupancy evidence frame have different
purposes and need not coincide.

Existing LK and available OpenCV MIL forward/backward recovery experiments did not
reliably recover both trajectories. The enabled estimates are therefore kinematic
reconstruction, **not a claim that visual tracking was repaired or validated**.
Physical clearance, calibrated speed and calibrated TTC/PET remain unavailable for
this example. Original job state bytes were unchanged by the latest GET verification.

### Implementation and evidence map

- [`assisted_path.py`](../cyclescope/service/assisted_path.py): `infer`, `apply`;
  timestamped anchors, bounded continuation, separate proposal/audit.
- [`estimated_interactions.py`](../cyclescope/service/estimated_interactions.py):
  `secant_motion`, `analyze`, `attach`; separate reconstructed timing and candidates.
- [`pixel_interactions.py`](../cyclescope/service/pixel_interactions.py): `samples`,
  `motion`, `swept`, `occupancy`, `pet_result`, `evaluate_pair`, `analyze`.
- [`repository.py`](../cyclescope/service/repository.py): `analyze` and its
  `pixel_fallback`; attaches estimates without changing the calibrated branch.
- [`manual_tracker.py`](../cyclescope/service/manual_tracker.py): `follow`, `apply`,
  `update_display`; existing optical flow, correction precedence and stale predictions.
- [`interaction_settings.py`](../cyclescope/service/interaction_settings.py):
  `review_zone`; whole-image fallback, saved polygon and yellow-line scope.
- [`main.py`](../cyclescope/service/main.py): `infer_assisted_path`,
  `set_review_moment`, `flag_possible_near_miss`; API, persistence and audits.
- [`estimated_timing.json`](../reports/trajectory_recovery/20261124/estimated_timing.json):
  exact #11/#14 results, original metric values, provenance and source-state hash.
- [`recovery experiments`](../reports/trajectory_recovery/20261124/RESULTS.md):
  historical display-only experiment conclusions; the newer estimated timing layer
  does not overturn their reliability findings.

Latest verification: **300 Python tests passed**, frontend production build passed,
and a GET-only browser fixture verified the displayed estimated TTC and explicitly
labeled zero image-overlap gap. Synthetic tests cover sparse crossing, parallel,
sequential passage, insufficient anchors, two-point derivatives and preservation of
original tracks/metrics/speeds. This is implementation validation, not independent
physical near-miss validation.

## Earlier November 24 snapshots

The following sections are retained for provenance. Their opt-in/full-image and
display-only statements describe earlier versions; the current overview above wins.

## Selection merges and display-only continuity — November 24

Objects can now be merged by checking sightings in Select multiple objects and
clicking Merge selected, with the kept object chosen from a dropdown. The operation
is explicit human identity correction, not automatic ID association. Original
per-merge snapshots and reviewed measurements remain preserved.

Optional display assistance estimates missing boxes between observed sightings using
**timestamp-weighted endpoint interpolation**. The default maximum gap is 2 seconds;
the user may adjust it up to 10 seconds. These are UI assistance limits, not validated
observability or near-miss thresholds. There is no extrapolation outside sightings.
Longer/occluded/turning motion needs a new anchor; interpolation is not recovered truth.
No new detector/tracker model is used, and existing RT-DETR/ByteTrack/X-CLIP and manual
LK/RANSAC tracking are unchanged.

Guessed boxes are stored separately, dashed and labelled “estimated gap”. They never
become observed trajectories or inputs to speed/TTC/PET. The existing merged Colonial
#76 received four display estimates across two short breaks; before/after comparisons
verified identical original boxes/observations, speed results and raw TTC/PET values.
No experimental scientific estimator has been promoted. Display-only assistance preserves
the video review-completion flag. Validation: 287 Python tests,
frontend build, and selection-merge/dashed-overlay browser regression passed. See
HANDOFF.md for API, audit and operational details.

## No-gate image review and Colonial close encounter — November 24

Pixel TTC/PET now accepts an **explicit image review outline without timing lines**.
This is an opt-in unscaled ROI, not a physical calibration. Without an outline or
valid timing-line area, interactions remain not evaluated; no full-image default
is silently applied. Existing gate-based regions remain clipped to their strip.
The calibrated branch, metric kernels, observation eligibility and two-click speed
calculations are unchanged.

Colonial `fce6fd82f4` previously had no area and therefore zero evaluated candidates.
The Interactions overlay also hid every box when no candidate was selected. It now
retains all active boxes by default, with optional pair focus and observed-only
trajectory trails. Trails are display aids and do not interpolate measurement gaps.

At the owner's request, a whole-image ROI was explicitly saved for this Colonial
clip. It yields 12 candidates, including person #1/car #76: approximate image TTC
**0.2938 s** at frame **1389**, **46.3463 s** elapsed. PET remains insufficient because
shared-area entry/exit observations are missing around occlusion. Neither this
value nor the screenshot establishes physical clearance or a validated near miss.
No near-miss probability is available; detector confidence is not risk confidence.
No reviewer interaction decision was automatically changed.

See [case diagnostics](../reports/interaction_review/20261124_colonial_roi/diagnosis.json)
and HANDOFF.md. Validation: 276 Python tests, frontend build, observed-trail unit
checks, and live paired-box/trajectory navigation check passed. This no-gate case
is separate from the earlier 14-video Pleasant Hill replay; its scope change does
not rewrite that replay or validate the experimental estimators.

## Model-score display and GPU upload repair — November 24

The pipeline still uses fine-tuned **RT-DETR**, ByteTrack and X-CLIP
(`microsoft/xclip-base-patch32`), with the existing reference-profile rules.
Review → Class & tracking now displays available original RT-DETR mean detection
confidence and box-height-weighted X-CLIP bicyclist/pedestrian scores, including
read-only recovery from retained remote evidence. Merged members remain separate;
manual objects and missing scores have no fabricated confidence. These summaries
are not per-frame confidence, calibrated correctness probabilities or detection
accuracy. X-CLIP scores people clips; it is not a vehicle classifier.

For each scored people clip, softmax is applied over prompt similarities and the
prompt scores are summed into the two classes. Track X-CLIP score is
`Σ(box height × class score) / Σ(box height)`. RT-DETR confidence is averaged over
observed detections. Enabled fusion/motion/duration/static rules can affect final
labels/count eligibility; human edits remain distinct. Model scores are not added
or multiplied together, and do not determine measured crossing speed or TTC/PET.
The old CSV `xclip_label` field actually records the final label in this exporter;
UI does not misrepresent that field as a pre-rule classifier result.

A newly uploaded screen recording failed because the GPU ZIP omitted service
module dependencies. Source-only bundling and an isolated import test now prevent
that omission. Its preserved upload was retried as Slurm 52596338 (running when
checked; completion not yet asserted). Recent uploads/status/errors now appear
above library folders. 273 Python tests and the frontend build passed; live review
and library checks succeeded. No scientific calculation or existing human label
was changed. See HANDOFF.md for job and clean Colonial reference download paths.

## Trajectory reliability implementation and controlled experiments — November 24

Implemented the practical stages authorized in `look.md`. Current production TTC/PET
numbers and two-click speeds are preserved. Interaction details now explain observed
support, run lengths, gaps and PET boundary failures, flag possible cross-class
duplicate/class confusion without automatic action, and distinguish TTC-zero image
footprint overlap from physical collision. Exact-event and separate TTC/PET evidence
navigation use recorded frame timestamps; bulk Keep/Dismiss remains available.

Fresh comparison: **14 Pleasant Hill videos, 373 candidates**. TTC: 88 calculated,
164 insufficient, 40 no predicted overlap, 81 no temporal overlap. PET: 75 sequential,
152 simultaneous image overlaps, 125 insufficient, 21 no shared occupancy. Production
values are unchanged; all 14 job states remained byte-identical. These are not
validated near-miss counts. Thirty-six cross-class duplicate flags await review.

Offline PET episodes group 45,350 cell-passage records into 4,984 provisional
components. Their global summaries are mostly uncertain (329/373). Supported timing
is retained separately rather than hiding uncertain episodes. This prototype and
an opt-in calibrated sequential-PET eligibility correction are **not production
defaults**. Default `clearance_metrics.pair_metrics()` remains unchanged.

One-factor offline comparisons cover footprint size, a contact-proxy perturbation,
local linear smoothing and a two-point velocity sensitivity. The latter increases
calculated TTC from 88 to 147 but has no validated accuracy advantage and stays
experimental. Software validation: 268 Python tests, the frontend build, exact-evidence and bulk
review browser checks, two-click speed browser regression, and irregular-PTS tests
passed. These are software checks, not estimator accuracy validation.

No new interpolation, tracking replacement, automatic merges, physical
scale or near-miss thresholds were enabled. Learned contact points and association
improvements still require suitable models/detection proposals and independent
annotations; perturbation tests are not their validation.

See [implementation and results](../reports/trajectory_reliability/20261124_final/RESULTS.md),
[per-pair changes](../reports/trajectory_reliability/20261124_final/changes.json), and
[summary](../reports/trajectory_reliability/20261124_final/summary.json). These fresh
results supersede the earlier 22-pair audit's *scope*, not its diagnoses. The LaTeX/PDF
snapshot predates these changes. Independent identity/contact/visibility references
and real calibration evidence remain required for accuracy/physical claims.

## Bulk interaction review implemented — November 24

Interactions now supports selecting several pairs and saving **Keep selected**,
**Dismiss selected**, or **Mark selected unreviewed** in one batch. **Select all shown**
follows the current comparison filter; changing filters or scope clears selection.
The Dismissed filter makes decisions reversible. Batches validate current candidates,
save once and preserve per-pair audit provenance. Keep remains a review label, not a
scientifically confirmed near miss. Existing speed and TTC/PET calculations are unchanged.

256 Python tests, the frontend build and mocked browser checks passed. No saved
research labels were changed by tests. The LaTeX/PDF report below is a frozen snapshot
from earlier November24, before this feature; use this Markdown for current UI status.
Its numerical results retain their original audit dates and have not been regenerated.

## Methodology report and source audit — November 24

Shareable report: [LaTeX source](CYCLESCOPE_METHODS_RESULTS.tex) and
[compiled PDF](../output/pdf/CYCLESCOPE_METHODS_RESULTS.pdf).
This briefing remains the maintained research reference; the report is a dated
snapshot. Numerical results retain their export dates and do not automatically
refresh from later website corrections. Source fingerprints are in
[CYCLESCOPE_REPORT_SOURCES.json](CYCLESCOPE_REPORT_SOURCES.json).

### What is implemented, rather than merely cited

Both TTC/PET branches are custom Python implementations using NumPy/OpenCV, not
an SSAM or specialized TTC/PET library. `repository._analyze()` selects the pixel
fallback if valid ground-plane calibration is absent. `repository.run()` invokes
the existing RT-DETR/ByteTrack/X-CLIP pipeline. No direct replication of one
published estimator is documented in these metric source files. The literature
below supports general surrogate-safety concepts, not validation of our choices.

For pixel TTC, `motion()` fits `p_k ≈ a + v (t_k − t_0)` by ordinary least squares
within the past 0.5 s. It needs three continuous observations spanning 0.10 s.
`swept()` uses relative position `r = p_B − p_A`, relative velocity
`u = v_B − v_A`, and summed footprint half-extents `H`. It solves, on both axes,
`abs(r_j + u_j τ) ≤ H_j`, with `0 ≤ τ ≤ 5 s`. For nonzero relative velocity the
interval endpoints are `(-H_j − r_j)/u_j` and `(H_j − r_j)/u_j`. The two axis
intervals must overlap simultaneously, with overlap inside the review area.
Exceptional overlap entering the area from outside is sampled every 0.05 s.
`evaluate_pair()` keeps the minimum TTC across eligible observed times.

Therefore parallel following can have a TTC if the follower catches the leader;
separated side-by-side trajectories do not have collision TTC. Exact TTC zero
means the assumed rectangles already overlap at an evaluated observation. A later
zero can replace an earlier positive TTC in the minimum summary. Displayed 0.00
can also be a small positive value rounded to two decimal places. It is not proof
of physical contact.

For pixel PET, `occupancy()` builds continuous occupied-cell episodes.
`pet_result()` uses last occupied exit sample `e−`, next observed sample `e+`,
preceding entry sample `i−`, and first occupied entry sample `i+`:
`L = i− − e+`, `U = i+ − e−`, and accepted `PET = (L + U)/2` for `L ≥ 0`.
Missing boundaries remain insufficient; overlapping sampling bounds mean uncertain
ordering. The function first chooses the smallest candidate; if its lower bound
is negative it returns insufficient data rather than trying another episode.
Simultaneous occupied spans return raw zero with an explicit flag and are shown
as image overlap, separately from sequential PET. Sharing an 8-pixel cell need not
mean touching or even sharing identical pixels. Grid size is resolution-dependent,
not universally 8 pixels. TTC does not use that grid. Sequential PET requires no
simultaneous observations or velocity fits.

### Important calibrated-branch differences

`clearance_metrics.prepare()` uses `(frame−1)/FPS`, unlike the pixel branch's
presentation timestamps. Default `local_motion()` uses a centred 0.5 s fit,
including future observations within that window. `collision_ttc()` solves swept
rectangle overlap in road coordinates. `dimensions()` supplies assumed physical
sizes, e.g. a 1.8 m cyclist with default 0.8 m width and a 4.5 m × 1.8 m car.
`pet_cells()` uses 0.5 m cells and sampled exit/entry gaps, without the pixel
branch's observation-bracket midpoint scheme. It merges occupancy samples no
more than 0.20 s apart, so it is not the pixel branch's strict missing-frame rule.
`pair_metrics()` requires at least three common fitted frames before calculating
TTC **or PET**, and rejects pairs always farther than 20 m at compared samples.
Thus the calibrated branch cannot currently calculate purely sequential PET with
no common fitted observations. `road_axis()` needs at least two moving vehicle
paths (at least five samples and displacement above 2 m each). Failure to establish
this axis stops calibrated interactions rather than invoking the pixel fallback.
A numerically valid homography alone is not independent physical validation.

### UI findings and quality refresh, inspected November 24

`quality.scorecard()` recalculates from current saved tracks; the cached baseline
is hash-verified original evidence, not a frozen final score. `Quality.jsx` has no
explicit refresh button. It loads on mount and when review-completion time changes;
it does not subscribe to every track edit. `main.refresh()` clears completion after
corrections, and finalized assisted scores require completing the focus-class
review again. Independent detector metrics remain a different evaluation.

`Review.jsx` selects both interaction IDs for rendering, independently of object
class filters, but requires an exact-frame box for each ID. It does not interpolate
missing detection boxes for this display. `Stage.jsx` selects display frames using
video time × reported FPS, which can disagree with actual frame timestamps on VFR
video. Context jumps start three seconds before the anchor. Sequential PET pairs
may not be visible together. These are source-code explanations to investigate,
not a confirmed diagnosis for every missing-box report. Bulk interaction Keep/Dismiss
is not yet implemented; existing object bulk controls are a separate feature.

The audit and this documentation update do not implement those UI requests.
Physical TTC accuracy, near-miss rate, lateral clearance and collision probability
remain unvalidated. Manually timing a verified shared physical conflict area can
support PET without full camera calibration, but automatic image-cell sharing has
not established that physical correspondence in this project.

## How interactions work, and what they mean — November 23

The saved RT-DETR / ByteTrack observations provide positions, box dimensions and
actual video presentation timestamps. `pixel_interactions.py` rejects predicted,
interpolated/coasted and invalid samples. A gap of even one missing observed frame
splits a continuous segment; a time gap above0.20s also splits it. A causal velocity
fit needs at least3 observations spanning0.10s within a0.5s window. These conditions
were not relaxed to generate more results.

**TTC:** project both bottom-contact footprint proxies at their fitted image
velocities and find the earliest overlap inside the review area within5s. This
constant-motion image projection can be wrong under perspective or turning.
**PET:** rasterize observed footprints into shared cells and time the first exit
and subsequent entry, searching passages up to10s apart. Missing boundary samples
remain insufficient. Simultaneous occupancy is an image-overlap category, not
sequential PET or proof of a physical collision.

There is no universal near-miss pixel-radius rule. For480px-high video the current
shared grid is8px; the general rule is max(2, min(width,height)/60). That is a spatial
approximation, not a danger threshold. Footprints use detected box width and15%
of box height, centered at a bottom-contact proxy. Perspective can make physically
separated road/path users overlap in this representation. A pair can also share
an area at different times or have an approach predicted several seconds ahead.
The extended-line strip includes adjacent road/grass. Thus distant-looking pairs
can appear in a screening list even when they are not close physical interactions.
Same-direction overtaking especially needs credible lateral geometry for physical
clearance; the longitudinal25-foot speed reference does not provide it.

The simplified UI separates predicted approach, sequential passage and image overlap,
with a single legend and optional evidence. Watch moment jumps3s before the anchor;
Keep records a close interaction worth review; Dismiss records an unrelated pair.
These decisions do not adopt a validated near-miss definition. Extra cyclist–cyclist
and cyclist–pedestrian pair types and a convex conflict polygon are available as
explicit per-video image-scope options. The polygon is clipped to the yellow-line
strip; it is not camera calibration or proof that shared pixels denote shared ground.
Defaults and existing metric/speed formulas remain unchanged; calibrated jobs keep
their existing calculation branch. Scope and decisions are audited/exported.

**Research context, not adopted thresholds:** [FHWA SSAM](https://www.fhwa.dot.gov/publications/research/safety/08051/02.cfm)
uses a1.5s default TTC threshold for vehicle-conflict screening. This is not a
validated pixel-based cyclist/pedestrian near-miss cutoff. A
[bicycle–vehicle PET study](https://www.mdpi.com/2071-1050/12/23/9867)
selected crossed trajectories and excluded PET>3s. A
[shared-path study](https://www.mdpi.com/2071-1050/17/9/4095)
examined bicycle–bicycle and bicycle–pedestrian pairs, screening with TTCmin<4s and
combining TTC with yaw-rate/behaviour analysis. These differing methods support
pair-specific, scene-checked screening and human review, not importing one severity
threshold into uncalibrated CycleScope as a scientific near-miss definition.

The fresh14-video audit and frozen30-candidate sample are in
[the scope report](../reports/interaction_review/20261123_scope/REPORT.md).
All373 raw pair results still match the earlier audit; this proves regression
compatibility only. New human labels, independently found missed interactions and
measured image/ground landmarks are still needed. No near-miss accuracy, rate or
physical-clearance claim is currently supported.

## Website navigation update — November 23

Overview now starts with a short location browser, three archive totals and focused
location details. Recordings and historical Speed comparisons have separate simple views.
Complete tables, GIS attributes, crosswalk, hourly counts, filenames, caveats and source
fingerprints remain under the collapsed **Research data & downloads** area. The underlying
research data, backend calculations and model/review workflows are unchanged. Necessary
source/coverage limitations remain visible in the relevant detail view; the simplified
screen does not turn proposed matches or historical comparisons into validated results.

## Latest source-coverage audit — November 23

The website now exposes a full180-entry /96-site candidate crosswalk and48 Lakemont
hourly references under Coverage & hourly counts.83 GIS sites have a single-name
recording candidate,10 only ambiguous/weak candidates,3 no saved linkage (US17/92
Maitland; Shingle Creek JYP; Shingle Creek Obama Pkwy). These are source-name
associations, not independently verified physical camera positions.26 recording rows
have no curated GIS candidate. All original evidence rows and source data are retained.

Lakemont Excel192 quarter-hours:238 bicycles /179 pedestrians, May1–2,2019;
day1=130/75, day2=108/104. All48 nominal archive chunks are listed, but camera mapping
score0.50, clock alignment and individual decoding remain unverified. GIS251/179 has
no duration/direction breakdown. Sidewalk125 agrees; GIS roadway126 vs Excel lane113
localizes the13 difference without explaining it. All original rows, cached totals
and duplicate-sheet checks support238; no correction invented.

This is not unique: same-start-date Livingston differs by52, West Orange/Park by-2,
Pleasant Hill by54 (available workbook30.25h). Other discrepancies involve multiple
dates or embedded other-site channel blocks; neither numeric equality nor discrepancy
alone establishes a detector accuracy result. Full tables and source hashes are in
[the coverage audit](../reports/site_coverage/20261123/REPORT.md).224 Python tests,
Vite build and GET-only browser coverage checks passed. No original source modified.

## Latest implementation — November 23

Following owner authorization, the first amendment stage is implemented: simultaneous
image overlap is displayed separately from sequential PET, with selected-cell observed
span/boundary diagnostics and raw-zero provenance retained. Possible duplicate and
fragmented IDs are flagged for review without any automatic merges; stationary and
multi-vehicle neighborhood diagnostics are separate heuristics. Calibration UI now
explicitly distinguishes GIS site coordinates from measured camera calibration.

A fresh14-video audit preserved all373 raw events,88 TTC and227 numeric PET results.
The latter split into152 simultaneous overlap and75 sequential PET;125 additional
candidates have insufficient PET evidence and21 no shared occupancy. Possible fragmentation
flags occur on114 candidates; possible duplicates on4; these are not validated identities.
Scale tests now cover consistent uniform/axis scaling and existing fixed-grid/footprint
sensitivity; no physical calibration or universal invariance is claimed. Two-click gate
speed calculations and both TTC/PET calculation paths remain unchanged.
Validation:218 Python tests, Vite build, synthetic browser and live GET-only08:00 checks passed.
See the [implementation audit](../reports/interaction_review/20261123/REPORT.md).
Older “not implemented yet” statements below describe the pre-amendment state and are
superseded for presentation/flags/tests only, not for raw metric behavior.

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
The UI now displays it separately while preserving this raw result.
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

**Update:** the owner approved a documentation-only amendment implementing the five
plan revisions below. The task file now preserves two-click timing, separates future
simultaneous-overlap reporting from sequential PET, requires ID flags without auto
merges, specifies estimator-aware invariance tests, and excludes GIS-only calibration.
These are plan changes, not implemented metric/UI/test changes. Historical bracket
protocols remain explicitly historical; no existing speed or TTC/PET code changed.
The recommendations below record the rationale for that amendment.

The design correctly separates exploratory agreement from individual-rider accuracy,
protects the main model, and requires facility/session/window matching. Part E is
useful planning, not completed work. Paper-specific counts/thresholds quoted there
have not been independently reverified for this documentation update.

Amendment rationale and remaining requirements for future implementation:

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

### November 24 update: manual corrections across identity merges
Manual correction keys now take precedence over detector boxes on their frames after an identity merge; other overlapping detections retain the kept-ID policy. Merged tracks remain editable using manual keyframes and existing LK/RANSAC tracking assistance. Manual-key interpolation is a display aid, not observed trajectory evidence. Dashed assisted boxes are excluded from metric observations; explicit human keyframes can correct the observed contact proxy. Original merge snapshots and subsequent manual-box audit entries preserve provenance. In the nighttime screen-recording example #15→#11, the original assisted tracker stopped after two frames, so this fix does not establish continuous visibility or successful autonomous tracking beyond its evidence.

### November 24: whole-image fallback and isolated anchored recovery
At the owner's request, pixel interactions now default to the whole image when no matching timing gate or saved conflict outline exists. An outline can restrict the scope afterward; no physical calibration is inferred. Calibrated metrics and two-click crossing-speed formulas are unchanged. Analysis-not-performed, insufficient-evidence and evaluated/no-supported-candidate states are distinguished. A separate manual possible-near-miss record can preserve the reviewer's observation without numerical metrics or a probability.

Observed detections, explicit human keys, coasted/predicted positions, LK assistance and interpolation have separate display provenance. Merging identities does not make reconstructed positions observed. In a read-only #11/#14 recovery pilot, independently anchored forward/backward LK passes recovered no mutually supported frames. Installed OpenCV MIL supported only one short car interval and failed reliable cyclist recovery. A partially out-of-image car annotation was clipped for experiment initialization only. No experiment was promoted to production metric observations. TTC/PET remain insufficient for this encounter; that is not evidence that no close encounter occurred. Full results, frame-level proposals, endpoint agreement and limitations: `reports/trajectory_recovery/20261124/RESULTS.md`. No global detector replacement or threshold relaxation was made.

### November 24: stale prediction display after corrections
Merged manual corrections no longer fall back to original coasted/predicted base boxes after their corrected sequence ends. Those display positions are suppressed from the first manual anchor onward while original observation rows and base display snapshots remain preserved. Actual detections remain visible and explicit corrections retain priority. Tracking from an edited anchor starts at that frame. This is a display/initialization correction, not new trajectory evidence; it does not supply missing TTC/PET samples or physical speed calibration.

### November 24: review bookmark versus metric evidence
A manually selected review moment is now stored separately from TTC/PET evidence anchors, with an audit trail. Playback and card times can use this bookmark; no metric value or evidence frame is rewritten. The owner's #11/#14 review bookmark is frame131/3.925s; the automatic shared-cell evidence remains frame143/4.325s. Scope controls remain available under Advanced settings rather than as required setup. Inferred paths still do not supply verified velocity or occupancy boundaries.

### November 24: explicitly enabled inferred-path display
Owner requested assisted path inference after reviewing failed optical-flow/MIL recovery. A separate, per-object opt-in display proposal now connects reliable observed/manual anchors using actual presentation timestamps and linearly interpolated image boxes; default maximum anchor gap2s. Optional bounded constant-velocity continuation uses the final two anchors for at most0.5s (configurable up to1s), clipping to image bounds. These are kinematic guesses, not successful visual tracking, verified observations, physical trajectories, calibrated speeds or TTC/PET evidence. Dashed boxes/trails carry inferred-path labels. Original annotations/observations and metric inputs remain unchanged; proposals and changes have separate audit records. Enabled for #11/#14 only, with frame131 coverage verified. New manual corrections/identity merges invalidate stale proposals. This does not supersede the failed recovery experiment or validate near-miss probabilities.

### November 24: reconstructed timing estimates enabled by owner request
This update supersedes the previous display-only policy for the *separate estimated result layer*, not the observation-only calculation. For uncalibrated image-space analysis, reliable detection/manual anchors now feed automatic assisted-path reconstruction and estimated interaction calculations. At least two usable anchors are required. Linear image-box interpolation uses actual PTS, skips anchor gaps>2s, and limits continuation after the final anchor to0.5s. A separate retrospective two-position secant supplies estimated pixel velocity; it can use future human anchors, so it is not an online tracking claim. Original causal OLS, physical speed calculations and calibrated interaction branch are unchanged. Derived positions are not installed as verified observations.

Estimated timing reuses existing image-footprint overlap/grid-occupancy kernels but is stored as `estimated_metrics`, with reconstruction method, limits and unvalidated assumptions. Automatic inferred paths are returned separately for display. Observed results remain available unchanged; estimated-only pairs can be reviewed with existing decisions preserved. The displayed primary result uses an observed numeric timing when supported, otherwise a clearly labeled estimate. Zero simultaneous image occupancy remains distinct from sequential PET. Missing boundaries, discontinuities, no conflict and insufficient anchors can still prevent numeric results; two points do not guarantee a finite TTC/PET. No thresholds were loosened to manufacture conflicts, and no probabilities are assigned.

On the owner's cyclist11/car14 example, reconstructed TTC is0.196854s, with footprint-size sensitivity0.357802/0.196854/0.035907s. The reconstructed footprints overlap simultaneously (zero image-space occupancy gap); this is not a sequential PET measurement or proof of physical contact. Observation-only TTC/PET remain insufficient. These values depend on inferred trajectories and assumed image footprints and have not been independently validated as physical near-miss measurements. Detailed saved output: `reports/trajectory_recovery/20261124/estimated_timing.json`. Existing raw state, manual corrections, merges, speed contacts and review decisions were preserved.
