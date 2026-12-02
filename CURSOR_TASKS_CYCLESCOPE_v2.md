# CycleScope: research plan (combined 2026-11-18; amended 2026-11-23)

**One file for Codex.** Part A is the study design and rules (formerly v4). Part B is the findings from the first results and the next tasks (formerly v5).

## Latest implementation status — November 24, 2026

The owner subsequently requested and authorized default assisted-path timing
estimates across uncalibrated videos. The current implementation is documented in
[the research briefing](docs/RESEARCH_BRIEFING.md#current-implementation--latest-november-24-update),
which takes precedence over historical plans and display-only restrictions below.

Implemented: whole-image fallback; optional scope under Advanced settings;
manual/merged position correction; suppression of stale coasted display boxes;
audited review bookmarks and manual possible-near-miss flags; separate default
reconstructed paths and estimated TTC/PET. At least two usable anchors per object,
2-second maximum interpolated gap, 0.5-second bounded continuation and retrospective
secant velocity define this estimated layer. Original observation-only formulas,
calibrated branch, human decisions and two-click physical-speed workflow remain.
No reconstructed position is relabeled as a verified observation.

#11/#14 estimated TTC is0.196854s; simultaneous image occupancy has zero gap,
which is not sequential PET. Raw observation-only timings remain insufficient.
These results are not physical validation. Current tests (298 passed) establish
implementation behavior, not scientific accuracy on independently reviewed events.

Research work still needed: independently evaluate reconstructed paths against
held-out human positions; quantify sensitivity to anchors, continuation, gaps,
perspective and footprints; test physical event interpretation before claiming
calibrated TTC/PET, clearances or validated near-miss thresholds. Existing LK/MIL
experiments did not reliably recover this cyclist. Never force a numeric result
for nonconflicting or truncated paths, or treat two anchors as proof of identity
or uninterrupted visibility. Do not overwrite original observations or corrections.

## Implementation progress — November 23, 2026

The owner subsequently authorized beginning implementation. Completed the first
stage of the five-point amendment: separate simultaneous-overlap presentation from
sequential PET; observed-span/duration-bound diagnostics; possible duplicate and
fragmented-ID review flags (no auto-merges); stationary/temporal-neighborhood flags;
scale-invariance/sensitivity tests; explicit GIS-calibration guidance in the UI.
Two-click speed review remains unchanged. Raw speed and TTC/PET calculations,
thresholds, candidate sets and saved annotations are preserved. The documentation-only
scope below records the earlier amendment request, not the later implementation authorization.

Fresh14-video audit:373 candidates unchanged;227 raw PET calculations separate into
152 simultaneous overlaps and75 sequential PET.114 candidates flagged possible
fragmentation,4 possible duplicate IDs,221 multi-vehicle temporal neighborhoods.
These are unvalidated review flags and overlapping counts. Full audit and reproduction:
[reports/interaction_review/20261123/REPORT.md](reports/interaction_review/20261123/REPORT.md).

E.3 tests cover consistent uniform scaling, axis scaling of full rectangles, fixed-grid
sensitivity and the existing calibrated estimator's fixed-footprint sensitivity.
RTTC is unavailable; no estimator or physical geometry is declared universally
scale-invariant. Optional conflict polygons, aerial landmark calibration and blinded
research annotation/sampling remain pending; no ground truth has been invented.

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

## Documentation amendment — November 23, 2026 (owner approved)

This amendment takes precedence over conflicting earlier requirements below.
**Scope: research plan and documentation only.** Preserve the existing speed,
calibrated TTC/PET, pixel fallback, thresholds, candidate eligibility and saved
annotations. No implementation, test execution, inference or HiPerGator work is
authorized by this amendment. Proposed tests and presentation changes below are
specifications for a separately authorized implementation, not completed features.

1. **Keep two-click speed review:** one selected front-tire ground-contact crossing
   frame at each yellow line. Do not restore four before/after markings. Keep the
   owner-confirmed workbook-distance correspondence and existing formula. Selection
   allowances are not observed brackets. Historical P/M/C analyses remain historical;
   two-click data is a distinct exploratory timing method, not retrospectively P/M.
2. **Separate simultaneous overlap from sequential PET:** shared image occupancy
   is an overlap diagnostic, not a sequential PET value or evidence of a collision.
   Current code still returns numeric zero for this category; future presentation
   and reporting must distinguish it without silently changing historical results.
3. **Flag possible duplicate/fragmented tracking IDs:** preserve all IDs and pairs.
   Proximity and timing alone do not authorize merging, lane assignment, event
   collapse or leading-vehicle selection. Any merge remains an explicit human action.
4. **Specify estimator-aware scale-invariance tests:** distinguish ideal geometric
   invariance from changes caused by grids, footprint construction and fixed
   thresholds. Tests are planned in E.3; no calculation changes or new tests now.
5. **GIS points are location aids only:** they do not provide verified camera pose,
   road widths, a homography or calibration. Same-plane matched image/ground
   landmarks, projected coordinates and validation are still required (E.2).

The current implementation and limitations are summarized in
[docs/RESEARCH_BRIEFING.md](docs/RESEARCH_BRIEFING.md); operational results are in
[HANDOFF.md](HANDOFF.md). Earlier stop gates describe earlier work, not authorization
for new runs. This file must not be used to relabel existing exploratory results as
validated, independently measured, or pre-specified after the fact.

## Order of work (historical gates; new work requires its own authorization)
1. **Reconnaissance: done (2026-11-18, read-only, no changes, no jobs).** Results are recorded in B.8.
2. **Report missing evidence and stop: done (B.8.2).** Rithika reviews it and approves the next step.
3. **After Rithika's approval, run T1 (B.8.3, revised after reconnaissance), report the matched and excluded riders, and stop again.** No new GPU processing and no HiPerGator jobs.
4. **Only after a further go-ahead,** proceed with the workbook fixes (B.2), the site diagnostics (B.3), T2/T3 (B.7.3), the annotations and the UI work in C.10.
Do not start a later step during a stop.

Part A (section 5) is the framework, Part B updates it, and Part C defines the timing-line protocol and UI requirements (planning only until step 4). Parts D and E are planning-level additions (a pre-specified Pleasant Hill analysis; landmark-based map scale, scale-invariant time measures and interaction-candidate review): implement an item only when Rithika approves it.

## Where Part B overrides Part A
- **Wilson's reference data is rider-level**, so use the real rider SD and N for the Wilson side. The assumed-spread fallback in Part A section 2.1 applies only where rider rows are missing.
- **Half-speed convention: supported, awaiting Wilson's confirmation** (B.1.7). Only the Silver Star sheet halves Seconds in its formula; the other sheets' Seconds appear to be real-time already. Do not apply any extra factor in the meantime.
- **Facility matching is mandatory** (B.7.2): compare riders only with the facility Wilson timed at that site.
- **Playback-offset clock times are unverified** until the continuity check (B.7.3, T3) is done.
- **Do not** apply any scale factor, edit Wilson's values, or treat the yellow lines as measured geometry.

Section numbers in Part A are plain (for example "rule 8", "2.1", "section 5"); in Part B they are prefixed with "B.".

---

# Part A: Study design and rules

*(This part was v4. It applies a second external review: clustered uncertainty, three separate match fields, an explicit second estimator, a much smaller first build, and stricter geometry and near-miss wording. Email draft and links are in its appendices.)*

Evidence labels: **[verified]** = I opened the source. **[my calc]** = my arithmetic under stated assumptions. **[proposal]** = an idea, not a finding.

**Recommended first study (this is what to implement first):** (A) recon, an 18-clip manifest and reconciliation of existing results; (B) independent evaluation labels on a small sampled set; (C) investigate **one** additional geometry source on **one** camera. Nothing else runs until those results name a specific question.

---

## 1. Rules for Codex

1. **Verify before assuming.** Paths come from notes and may be stale; fix them in A0.
2. **Do not change the scientific defaults** (`b4_combo_static5` in `run_batch4.sh`: detection, tracking, X-CLIP, rules). Add wrappers or flags that default to off.
3. **Never overwrite** `rtdetr_v3` (`vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt`) or existing results. Any fine-tune uses a new model name.
4. **Per-run folder.** `RUN_ID=$(date -u +%Y%m%dT%H%M%SZ)_$(python -c "import uuid;print(uuid.uuid4().hex[:8])")`; `OUT=<test_colonial>/exp_results/scale_validation/$RUN_ID`. Never reuse a folder.
5. **Completion checks, not only `afterany`.** Each job writes `$OUT/<job>/_SUCCESS` (input hashes, row counts, git/file hash) or `_FAILED` (reason). Downstream jobs verify upstream `_SUCCESS`, non-empty inputs and expected row counts, else write `_FAILED` and exit non-zero. The workbook builder reads all markers; anything failed or missing makes the file `..._INCOMPLETE.xlsx` with a banner in `README`. Keep `afterany` for scheduling (`afterok` was unreliable on this cluster).
6. **Slurm header:** `grep -h '^#SBATCH' code/*.slurm | sort | uniq -c | sort -rn`. Launchers are in `code/`; commands run from `test_colonial`.
7. **HiPerGator quirks (from notes).** Venv `/orange/xiangyan/rithika/vision/yolo_env` (never install into it; new tools get new venvs). HuggingFace weight downloads on the **login node**; GitHub-hosted weights are fine from compute nodes.
8. **Scope and matching fields.** In scope: 2019 clips at sites with workbook speed information. Having a reference does not mean matched truth. The manifest keeps these **separate** fields:
   - `site_facility_reference_present` (true/false) and `reference_N`, `reference_mean_mph` from the workbook;
   - `session_correspondence`: `not_established` | `evidenced` (cite the evidence: dates, device, time);
   - `rider_matching`: `none` | `partial` | `full`;
   - `measurement_window_matching`: `none` | `partial` | `full`;
   - `individual_speed_accuracy_available`: true **only if** `rider_matching = full` and `measurement_window_matching = full`; otherwise false.
   Out-of-scope clips are listed with a reason, never dropped silently. Results are reported by these fields; with current data, individual-rider accuracy is **not available**.
9. **Provenance for every scale number:** `{source, class, value, uncertainty, plane, matched_evidence, provenance}`. No invented lane widths; typical vehicle sizes are priors with a spread.
10. **Smoke test** every job on one clip (`--limit 1`). If Codex cannot run on HiPerGator, print one copy-paste block per job.
11. Low-confidence candidate detections (conf about 0.05, after NMS) are a **separate export** from the unchanged tracking stream; do not call them "every box before thresholding".

---

## 2. Analysis specifications

### 2.1 Distributional agreement with Wilson's workbook
This compares **our** per-site speed distribution with **his** per-site means. It is not validation of individual speeds and does not isolate scale error: differences can come from sampling, facility and direction mix, time of day and season, which riders our detector finds, and scale.

- **Cluster = site.** Units within a site (facility×direction) share a camera and conditions and are correlated. Facility×direction results are descriptive within site.
- **Two uncertainty components, reported separately:**
  - *Our side:* cluster bootstrap (resample videos within site, then riders). This captures uncertainty in **our** mean only.
  - *Wilson side:* we may only have his mean and N. Unless the workbook has rider-level values, use an **assumed** spread: his Table 6 85th percentile minus mean, divided by 1.04, by facility (about 3.0 to 4.4 mph), as `sigma/sqrt(N)`. Label it an assumption.
  - A combined interval is shown only as "conditional on the assumed spread and independence".
- **Pooled estimate:** descriptive, with site as the cluster (random effect, or cluster bootstrap over sites). With about 9 sites the interval is unreliable; say so.
- **Association check:** permute Wilson's site-level values **across sites** (sites exchangeable under the null of no association); statistic = Spearman correlation between our site means and his; keep each site's facility units together; stratify by facility only where enough sites have it. This tests association, not scale, and has low power at this sample size.
- **Noise-floor expectation (illustrative only):** about `0.80·sigma·sqrt(1/n+1/N)` under independence and equal populations; shown beside the observed differences, never used to say they are "explained".
- **Do not fit any scale correction here.** If one is ever fitted, fit on other sites and test on a held-out site (guards overfitting only, not the confounders).
- Existing manual 2.56 mph and automatic 3.39 mph are location-level differences across six locations, not rider-level errors, and are not comparable with per-vehicle or per-frame errors in the literature.

### 2.2 Estimators (two, both required in the Speeds output)
**Legacy estimator:** unchanged (median of 1 s local-fit velocity magnitudes). Keep for comparison.

**Along-road-axis estimator (ARA)** [proposal; call it this until Wilson's procedure is confirmed]:
1. **Road axis.** Per (site, facility, direction), a unit vector `u` in ground-plane coordinates from a road/lane polyline stored once with provenance (drawn in the website or taken from the lane direction in the homography). Same `u` for every rider in that unit.
2. **Position.** For each valid track sample, ground-plane position `X(t)` through the homography from the contact point (rear-tire click, or tire/ground contact; not box centre). Along-axis position `s(t) = u · X(t)`. Time from PTS. Unit conversion: 1 m/s = 2.2369362921 mph.
3. **Window.** The longest contiguous segment of the track satisfying: no gap larger than 0.5 s (existing rule; split tracks at larger gaps), at least 3 points, at least 1.5 s duration (existing rule). When Wilson's zone endpoints are known, a second variant `ARA-zone` restricts the window to the zone; until then the window is "longest clean segment" and is labelled so.
4. **Rider speed.** Theil-Sen slope of `s(t)` over the window; speed = |slope| in mph. Secondary check: net displacement along `u` divided by elapsed time.
5. **Direction.** Sign of the slope relative to `u` gives direction; it is compared with the labelled facility direction; mismatches are flagged, not silently corrected.
6. **Lateral motion.** Record lateral displacement relative to along-axis displacement; flag when it exceeds a configurable fraction (choose the default, record it in `run_args.json`). Lateral motion is ignored in the speed, which is what makes this an along-axis estimator.
7. **Scale uncertainty and hull.** Each rider carries the scale source and uncertainty used and a flag for samples outside the homography's support hull; results are reported with and without those samples.
8. **Missing data.** No imputation. A rider with no window meeting the criteria gets `speed_mph = NaN` and a reason code. Every unit reports the number of riders, the number excluded, and the reasons.
9. **Aggregation.** Arithmetic mean of rider speeds per unit (not total distance over total time, which gives a harmonic mean). Whether Wilson's procedure is the same is unconfirmed.

### 2.3 Literature = context only
- Su et al. (arXiv 2608.16785): 443 clips from 1920×1080 datasets, vehicles at 30 to 100 mph; MAE 15.0% (VS13) and 9.7% (BrnoCompSpeed) computed over frames; keypoint-method errors exceeded 20% at 20 to 30 mph [verified]. Cyclists at about 10 mph on low-resolution video (notes mention 720×480) are far outside this range.
- Toulouse, Saunier, Cloutier (2025): cars against pneumatic tubes, 13.4% mean relative error; cyclist passing distance checked against manual clicks through the same homography [verified]. Method template, not a target.
- **No numeric accuracy target for cyclist mph is set in this plan.**

---

## 3. Detection evaluation: independent labels

Reviewing and correcting displayed predictions gives an **assisted reference**: reviewers anchor on what they see, and can still miss objects they do not notice, even though the website lets them add missing ones. It supports correction statistics, not accuracy.

1. **Reference = independent labels.** On randomly sampled, stratified frames or short sequences (sampling rule fixed and logged **before** seeing results), label **all relevant objects with predictions hidden**. These frames are never used for training.
2. **Metrics** (precision, recall, F1, AP at IoU 0.5 and 0.3, class confusion) are computed only on independently labeled frames against raw detector output.
3. **Track metrics** (IDF1/HOTA, fragmentation, ID switches) need ground-truth IDs consistent across the sequence; label a small set of sequences with consistent IDs for this, otherwise report no track metric.
4. A second annotator on a subset (IoU and class agreement).
5. Assisted-review statistics (counts of deletes/adds/relabels, edits per 100 frames) are reported as **"review-assisted agreement"**, separate from accuracy.
6. **Leakage:** tag `used_for_training` per clip; headline numbers use only untrained sites. Existing hand-labelled truth (e.g. `colonial_truth_final`) may seed the independent set only if those clips are in scope and were labeled without model boxes; confirm with Rithika.
7. Bootstrap CIs over clips (frames in a clip are correlated).

---

## 4. Scale and geometry sources

A scale value is usable only with **matched image/ground evidence and a stated plane assumption**. A road width alone does not establish a valid homography or a lateral clearance.

| Class | Source | What it needs before it counts |
|---|---|---|
| Measured geometry | Wilson's measured zone (35 ft bike lane / 30 ft sidewalk in the workbook) | The two end-lines identified in the image (currently unknown; ask Wilson, Appendix A). Gives one length along the travel direction on one plane. |
| Measured geometry | Distances measured on aerial or street-level imagery between visible fixed features | The camera location pinned; the **same two features** identified in the camera image; both on the same plane as the riders. For a scale-only check, one matched pair along the travel axis is enough *if* the homography's perspective is trusted; to fit or re-fit a homography you need at least 4 non-collinear matched pairs with residuals reported. The sidewalk is a different plane from the road. |
| Measured geometry | FDOT road inventory (surface width, lane count, sidewalk width and separation) [verified: public GIS layers incl. an October 2019 sidewalk snapshot] | A constraint only. Usable when the two edges it describes are visible and identifiable in the image, the segment matches, nothing was rebuilt since 2019, and the plane assumption is stated. Accuracy not independently checked. Does not alone give a homography. |
| Measured geometry (conditional) | OpenTrafficCam3D (Vuong et al., WACV 2024): metric scene from geo-tagged street-level imagery [verified] | A pinned location, suitable imagery, successful localization, acceptable terms of use, and the ground plane it fits being the plane the riders use. Investigate on **one** identifiable camera first. |
| Standard, not measurement | MUTCD broken line 10 ft segment / 30 ft gap [verified], though dimensions "in a similar ratio" are allowed | Consistency check only; confirm the 1:3 ratio in the image first. |
| Prior-based | NAVER learned scale (car-dimension priors); cyclist wheelbase or wheel size; pedestrian height; monocular metric depth models | Priors with a spread. No verified wheelbase distribution yet; depth models have no roadside speed evaluation that I found. |

Rules: agreement **within** the prior-based class is not validation. Prior-based vs measured geometry agreeing is informative; over 15% disagreement is a flag, not a correction. One camera tested well is worth more than nine tested loosely.

---

## 5. Execution plan

### Phase A: start now (no website changes). One command: `bash submit_phaseA.sh` (mostly CPU)
Inputs: the 18 existing reviewed clips and saved results (same-track comparison on 9 sites, `RESULTS.md` in the optical_flow analysis folder, `all_reference_records.csv`).
- **A0 recon (login node).**
  ```bash
  cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial
  grep -h '^#SBATCH' code/*.slurm | sort | uniq -c | sort -rn | head -20
  ls code/*.slurm; sha256sum ../../runs/detect/finetune_runs/rtdetr_v3/weights/best.pt
  source /orange/xiangyan/rithika/vision/yolo_env/bin/activate
  python -c "import sys,torch,ultralytics;print(sys.version,torch.__version__,ultralytics.__version__)"
  which ffprobe ffmpeg || module spider ffmpeg
  ```
  Done when paths, Slurm header, model hash and data locations (Mac vs HiPerGator) are recorded with `_SUCCESS`.
- **A1 manifest** of the 18 clips with the matching fields from rule 8, real `reference_N` per unit, and excluded clips with reasons. Metric: counts per site and per matching-field combination.
- **A2 reconcile saved results:** one table of every existing number with its unit stated (location-level vs rider-level), its source file and its sample size; flag any that are not comparable.
- **A3 time-base audit** on the 18 clips and, where available, their originals (fps, PTS gaps, near-duplicate-frame fraction, burned-in clock if visible).
- **A4 workbook** `results_phaseA_<RUN_ID>.xlsx` (spec in 6). Both estimators are computed on the saved tracks; the agreement analysis (2.1) is run and labelled preliminary.

### Phase B: minimum website work, then independent evaluation
Build **only**:
1. Immutable raw-prediction snapshot per clip with provenance (model hash, arguments, thresholds, run ID).
2. **Independent-labeling mode** (model boxes hidden) with a stratified random sampler whose rule is stored in the log, and separate storage of independent labels.
3. `tools/detection_eval.py` (section 3) with unit tests on a toy clip with known objects.
Then label the sampled set and run the evaluation. Output: `Detection_Eval` sheet.

### Phase C: one extra geometry source on one camera
Choose the camera whose location is easiest to identify. Try the measured-geometry source that is feasible (aerial/street-level matching or FDOT widths with visible edges; OpenTrafficCam3D only if imagery and terms allow). Record it as a `Scale` row meeting the requirements in section 4, compare with the NAVER scale, and report the ratio with uncertainty.

### Deferred tools (build only when an experiment needs them)
- Track merge/split and `edits.jsonl` event log: when track metrics or assisted-review statistics are wanted.
- Front-tire contact click: when a wheelbase experiment is approved.
- In-site scale-evidence screen: after a second source exists (a spreadsheet is enough until then).
- Two-estimator display in the calculation section: when ARA results are reviewed.
- GPU raw capture on more clips: only if Phase A to C name a specific question (e.g. too few riders at a unit); use a wrapper that keeps the tracking stream unchanged.

### Manual items (Rithika)
Email Wilson (Appendix A); pin camera locations; independent labeling; say where the 2019 videos live; list the sites `rtdetr_v3` was trained on.

---

## 6. Excel workbook spec (`build_workbook.py`, openpyxl; rerunnable, reads whatever markers exist)

`README` (run ID, hashes, assumptions, incomplete banner) · `Run_Status` (every job and clip: ok/failed/skipped/not run, reason) · `Manifest` (rule-8 fields) · `Reconciliation` (A2) · `TimeBase` · `Scale` (source, class, value, uncertainty, plane, matched evidence, provenance) · `Speeds` (per rider: legacy and ARA, window, n, scale uncertainty, hull flag, reason if missing) · `Agreement_vs_Wilson` (2.1: our-side and Wilson-side uncertainty separate, assumptions listed, clustered by site) · `Detection_Eval` (independent labels only, with CIs) · `Review_Assisted` (separate from accuracy) · `Flags`.

---

## 7. Near-miss

- **Tier 1 (now):** candidate interactions ranked for human review; image-space gaps and relative image motion as diagnostics; **PET only when shared-zone occupancy boundaries are observable; otherwise unavailable.** No metres.
- **Tier 2 (metric lateral gap):** **unavailable** unless there is matched image/ground evidence for the plane containing both users' ground contacts, a stated plane assumption, ground-contact points (tires, not box edges) and a vehicle width taken as a prior with a range. Where it is available, report an interval; **an interval does not make unsupported geometry valid**, and without the evidence the value is "unavailable", not a wide interval.
- Method template: Toulouse et al. use curvilinear coordinates along the road centre line and passing distance = lateral separation minus vehicle width (assumed 2.0 m) [verified].
- Class agreement can be reported around the Florida three-foot rule (0.91 m) [proposal for class edges]. The statute requires a safe distance of not less than 3 feet between the vehicle and the bicycle [verified; confirm current text]. Not a legal finding or a collision probability; no near-miss definition is set yet.

---

## Appendix A: email to Wilson (Rithika sends; the white paper lists him as author and contact)

> Subject: Question about the speed-timing segments in your Miovision bicyclist study
>
> Hello Mr. Wilson, I am a graduate student at the University of Florida working on estimating cyclist speeds from fixed-camera video, using your 2019 speed data as a reference. For each camera location, could you share (a) a screenshot or description showing where the start and end of the timed segment were (the 35 ft / 30 ft zones), (b) how the distance was measured (field tape, aerial image, or video landmarks), (c) whether the Seconds in the sheets other than Silver Star were already converted from half-speed playback before entry (the Silver Star formula halves them; the others do not), (d) the number of timed riders per location and facility, and, if you kept them, (e) the per-rider times with the date and clock time of each recording? Thank you for the work and for any help. Rithika, UF Just & Green Transportation Lab

Answers to (d) and (e) are what would let `rider_matching` and `measurement_window_matching` become anything other than `none`.

## Appendix B: links (verify before citing; the full bibliography is not verified)

- Wilson white paper (Table 6; riders timed over "a marked, measured distance"): https://metroplanorlando.gov/wp-content/uploads/Bicyclist-Crash-Types-and-Risk-White-Paper-July-2021.pdf
- Su et al., calibration-free vehicle speed: https://arxiv.org/abs/2608.16785
- Toulouse, Saunier, Cloutier (2025): https://espace.inrs.ca/id/eprint/16356/1/CyclistOvertaking_Cloutier_2025.pdf
- Vuong et al., "Toward Planet-Wide Traffic Camera Calibration" (WACV 2024): https://arxiv.org/abs/2311.04243 ; code https://github.com/kvuong2711/OpenTrafficCam3D
- Revaud & Humenberger (ICCV 2021, the `naver/cctv` method): https://openaccess.thecvf.com/content/ICCV2021/papers/Revaud_Robust_Automatic_Monocular_Vehicle_Speed_Estimation_for_Traffic_Surveillance_ICCV_2021_paper.pdf
- Sochor, Juránek, Herout (CVIU 2017): https://arxiv.org/abs/1702.06451
- AutoCalib (ACM TOSN 2018): https://dl.acm.org/doi/abs/10.1145/3199667
- Depth Pro: https://arxiv.org/abs/2410.02073
- MUTCD Part 3A: https://mutcd.fhwa.dot.gov/HTM/2009/part3/part3a.htm
- FDOT GIS / road inventory: https://www.fdot.gov/statistics/gis/default.shtm ; October 2019 sidewalk layer metadata: https://www.geoplan.ufl.edu/agol/metadata/htm/sidewalk_sep.htm
- Florida statute 316.083 (an older version; check current text): https://law.justia.com/codes/florida/2012/titlexxiii/chapter316/section316.083/

---

# Part B: Findings from the first results and next tasks

*(This part was v5.)* Based on the Phase A–C workbook (`results_phaseABC_20261118T025816Z_ed4845da_INCOMPLETE.xlsx`), `bicyclist_speeds.xlsx` and `HANDOFF_1.md`. Everything in Part A still applies (scientific defaults unchanged, no scale correction, no new GPU work unless a question below needs it). This part adds findings from the data and the next tasks.

Evidence labels: **[from files]** = computed from the uploaded workbooks; **[inference]** = my interpretation; **[proposal]** = an idea.

---

## B.1. What the files show

1. **Rider-level reference data exists.** `bicyclist_speeds.xlsx` has seconds and zone length per timed rider, so Wilson-side uncertainty comes from data, not an assumed spread. Real N per site [from files]: Aloma Path 26, Daniels Path 11, Pleasant Hill Path 41, Rinehart/CST Path 25, West Orange/Park Path 25, University Sidewalk 78, Colonial Bike Lane 12 and Sidewalk 11, Columbia Bike Lane 9, Edgewater Bike Lane 50, Carroll Travel Lane 15, **Lee Travel Lane 2**. (An earlier guess of 4 to 9 riders per street was wrong for the path sites.)
2. **Site-level agreement is not one uniform scale error.** Manual-speed site ratios (our mean / Wilson mean) [from files]: Aloma 1.46, Carroll 1.04, Colonial 1.11, Columbia 1.02, Edgewater 1.16, Lee 1.43, Pleasant Hill 0.91, Rinehart/CST 0.92, University 1.79; median 1.11. Six sites sit within about ±16%; Aloma and University do not.
3. **Aloma and University are outliers relative to Wilson's rider data at those streets, under stated assumptions** [from files]. Manual means: Aloma 19.8 mph (n = 4) vs Wilson 13.6 (N = 26, SD 2.7, sample max 18.0); University 17.0 (n = 4) vs 9.5 (N = 78, SD 2.8, sample max 17.1). Methods (seed 20261118): (a) **pooled two-sample permutation** of the mean difference, 100,000 permutations: Aloma p = 0.0003, University p = 0.00002 (resolution about 1e-5); (b) a **bootstrap from Wilson's own rider rows**, 20,000 resamples: 0 of 20,000 resampled means reached our means at either site, so p is below the 1/20,000 resolution; this bootstrap cannot produce values above his sample maximum, so it overstates the surprise and is shown only for transparency; (c) the **95% prediction limit for one new rider** (t-based, from his rows): Aloma 19.3 mph, University 15.1 mph, and 3 of our 4 riders exceed it at each site; (d) our riders above his sample maximum: Aloma 3 of 4, University 2 of 4. Exceeding a sample maximum is not proof that a value is impossible in the population (under exchangeability a new rider exceeds a sample of N with probability about 1/(N+1)). Nine sites were tested: Aloma and University stay below a Bonferroni threshold of 0.0056; the six other sites with Wilson N of at least 9 have p = 0.26 to 0.86; Lee (Wilson N = 2, p = 0.13) is uninformative. All tests assume independent riders from comparable populations, which is not established (our riders' facility is unverified; B.7.2). [inference] Candidate causes: the exploratory road-to-path/sidewalk transfer (only 2 of 32 automatic speeds pass the car-support hull), facility or time-of-day mismatch, or a different rider mix.
4. **Three Aloma manual speeds are suspiciously tight** [from files]: 21.12, 21.33 and 21.15 mph (within 0.2 mph) against a Wilson SD of 2.7. Inspect them for a shared cause (same tracking artifact, same speed-limit-like ceiling from the mapping, window selection).
5. **The two Pleasant Hill riders are one pair, not two independent samples** [from files]: manual windows overlap by 3.26 s of about 3.4 s (the automatic tracks overlap too). Pleasant Hill agrees with Wilson (8.8 to 9.4 mph vs 9.87, N = 41) but this is n = 1 cluster.
6. **Columbia automatic mean (7.35 mph, ratio 0.60) is contaminated by non-transit tracks** [from files]: automatic windows of 41 s, 135 s and 116 s at 0.23, 0.09 and 0.06 mph are not riders passing through. Columbia manual agrees (12.47 vs 12.24, N = 9).
7. **Half-speed convention: supported, awaiting Wilson's confirmation** [from files]. The Silver Star sheet computes `=F2/(G2/2)` (seconds halved inside the formula); every other sheet computes `=F2/G2`. Wilson's message says he ran video at half-speed for the speed analysis and accounted for it in the calculation. [inference] So in the other sheets the Seconds were already real-time-equivalent when entered. The alternative (raw half-speed seconds left uncorrected) would give mean speeds of about 23 (path), 19 (sidewalk) and 29 mph (travel lane), which is implausible. Silver Star's 43 rows differ from a naive recompute by exactly ×2 for this reason and are not part of the 9-site comparison. Residual question for Wilson: confirm the other sheets' Seconds were halved before entry. Until he confirms, treat this as an inference.
8. **The 0.9988 on every other row is trivial.** He used 0.681 for ft/s to mph (true 0.681818). Do not "fix" it.
9. **Per-rider timing noise in the reference is real.** A 25 ft zone at 9 mph takes about 1.9 s; at 19.6 mph (0.87 s) a 0.1 s timing error is about 11%. Random timing error mostly adds scatter, but because speed is distance divided by time it also adds a small upward bias in the mean speed (to first order the relative bias is about the square of the relative timing error: 10% timing error gives about +1%, 5% about +0.25%) [my calc]. Systematic errors (for example an unconfirmed start/stop convention) can bias results more.

---

## B.2. Workbook fixes (no new science)

1. `Reference_Raw`: add a `notes` entry for the 43 Silver Star rows ("Wilson's formula halves Seconds: `=F/(G/2)`; the recomputed column omits it") and a note that 0.9988 is his 0.681 factor. Do not alter values.
2. `Agreement_vs_Wilson`:
   - add a **facility-matched** table: Wilson mean, SD, N, min, max per (street, facility) [from `Reference_Raw`], and for each of our riders the facility of the ground-contact point (from the facility polygons or the manual annotation); keep the pooled-facility rows labelled as such;
   - add `reference_max_mph` and `n_our_above_reference_max`;
   - flag sites with `reference_N < 5` (Lee) and exclude them from the association and pooled rows, showing them separately.
3. **Rider clusters.** Add `rider_cluster_id`: riders in the same clip whose windows overlap are one cluster. Bootstrap our side by cluster.
4. **Non-transit automatic tracks.** Flag tracks with a long window and near-zero speed (choose the duration and speed cutoffs, record them in `run_args.json`, show results with and without; do not silently drop).
5. New sheet `Surprise_vs_Wilson`: per site, (a) the pooled two-sample permutation p-value for the mean difference (report iteration count and seed); (b) our riders above Wilson's sample maximum and above the 95% prediction limit for one new rider; (c) the bootstrap-from-reference counts only as a labelled secondary column (it cannot exceed his sample maximum); (d) the number of sites tested and a multiple-testing note; and the assumptions ("assumes independent riders from comparable populations; not a scale test"). Do not describe any value as impossible.
6. `Association`: recompute without Lee and report the site count.

## B.3. Site diagnostics (Aloma, University first; no scale correction)

For each manual and automatic speed at Aloma and University list: window and duration, number of samples, hull status, facility and plane of the ground-contact points, the exact clip frames. Check whether the contacts lie on the path/sidewalk plane or the road plane, and whether the three Aloma values share a cause. Output: a diagnostics sheet and a short note per site. Claims allowed: "outlier relative to Wilson's rider distribution at this street under the stated assumptions". Not allowed: "scale is wrong by X".

## B.4. Yellow-line gate timing (Pleasant Hill first)

The lines are **candidate** timing boundaries. Wilson's Pleasant Hill zone is 25 ft in all 41 rows (`Path` sheet, `F` column). Nothing below treats the lines as measured geometry until step G4 supports it.

- **G1.** In the website, mark the two line segments on a clean frame of `s08_pleasant_hill_path_2019-11-12_124500` (label `candidate`, store the clicks).
- **G2. Line-separation check.** Project the two lines through the site's saved learned mapping and compute their separation in metres; compare with 7.62 m (25 ft). **Interpretation rule:** a match supports two hypotheses at once (the lines are Wilson's gates and the mapping's scale is about right there); a mismatch is ambiguous (not his gates, or the mapping scale is off). Report the ratio with the caveats; do not apply it as a correction.
- **G3. Gate speeds.** For each rider in the **already extracted clips** who crosses both lines, record the rear-tire contact crossing frame at each line. Gate speed (mph) = 25 ft / Δt × 0.681818. One frame at 29.97 fps is 0.0334 s, about 2% of a 1.9 s gate time. Compare, per independent rider (cluster), with the manual and automatic mapping speeds. If the lines are not both crossed, extend only the saved source window as the handoff says; do not search 48-hour recordings.
- **G4. Are they study marks?** Compare one still frame at the same time of day from several other 2019 dates at this site. If the lines appear only on some dates, they are likely temporary study marks, and the dates point to Wilson's session; if on all dates, they are permanent path markings and probably not his gates. Record the evidence.
- **G5.** Repeat at **Aloma Path** (Wilson zone 25 ft, flagged outlier) and **University** (55 ft) if similar markings exist. Pleasant Hill already agrees with Wilson, so Aloma and University are where the test is most informative.
- Allowed claims: rider-level ratio of mapping speed to gate speed **conditional on the lines being 25 ft apart**; consistency with Wilson's distribution at that site. Not allowed: a global scale factor, person-level accuracy, or near-miss clearance.

## B.5. Update the email to Wilson (Rithika sends; extended by B.7.4)

Add to the Appendix A questions in Part A: (a) were the Pleasant Hill (and other path) timing boundaries the yellow lines visible in the video, and where were they; (b) which recording dates/sessions did each site's timing come from; (c) his Silver Star formula halves Seconds but the other sheets' formulas do not, so were the other sheets' Seconds already halved before entry; (d) what timing tool gave 0.01 s resolution on most sheets and 0.1 s on Silver Star; (e) were path directions recorded.

## B.6. Do not

Apply any scale factor from these checks; call Aloma or University "wrong" by a factor; treat the Pleasant Hill pair as two samples; use the automatic Columbia mean as a speed estimate; edit Wilson's values.

---

## B.7. Update after the MetroPlan Orlando and Wilson messages (2026-11-18)

### B.7.1 What was said (paraphrased)
- **MetroPlan Orlando:** Miovision cameras/software can measure speed when the deployer marks two locations in the view and **enters the distance between them**. The recorded data is **cut to occurrences**, not a full 48-hour video. They asked whether Rithika wants speeds from riders appearing in two separate cameras. No coordinates were provided.
- **Wilson (forwarded by Prof. Yan):** speed was calculated for each site **only for the lateral position he expected** (for example bike-lane riders at a bike-lane site, not travel-lane, sidewalk or sidepath riders). Some corridors have two files because two cameras were used; some because he **went back to do the speed analysis** (he saw the need midway); Baxter was done only for speed. He ran the video at half-speed and stop-watched by hand, accounting for it in the calculation. Prof. Yan notes the tables are Wilson's annotations and could help train/validate models.

### B.7.2 Consequences
1. **Facility matching is now mandatory, not optional.** Compare our riders at a site only with Wilson's riders for the facility he timed there. Our riders in other lateral positions are excluded from that comparison. This may explain part of the Aloma and University outliers (a fast rider on the road beside a path would not be comparable with path riders); it is a hypothesis to test, not a result. At each site the workbook shows the facility Wilson timed (`Reference_Raw`); our riders' facility is currently `not_verified` in `Speeds`.
2. **Zone length belongs to a camera/file, not a street.** Within one street the workbook has several zone lengths (Edgewater 24/43 ft; Carroll 12/24/39; Columbia 28/30; Winter Park 32/67; Baxter 25/48). [inference] These likely correspond to different cameras or timing marks. Which camera/file each of our clips belongs to must be mapped before any gate length is used. **Later finding (C.1): in Baxter and Columbia the zone length is fixed by direction, but not in Carroll (East has both 12 and 24 ft), so key gates by camera/session, facility, lane, direction and gate, and leave unresolved associations unknown.** The `Bike Lane Study Counts` tables (two files per corridor where two cameras were used) should identify the camera and date for each count; use them for the clip → camera → zone-length key.
3. **Miovision's own speed lines may exist.** If a deployment used the speed feature, the deployer's two marked locations and **entered distance** exist in Miovision's records, and the yellow lines Rithika found could be those lines. Wilson timed by hand, so his gates may be the same marks or different ones; unknown. Treat three hypotheses as open: (H1) lines = Miovision speed lines, (H2) lines = Wilson's own gates, (H3) permanent markings. The entered distance is a deployer-entered value, not verified truth.
4. **Possible independent per-object speed record.** If the speed feature was on, Miovision output might include per-object speeds with timestamps. That would be an automatic reference with matched riders and windows (not truth: it has its own error and depends on the entered distance). Ask (B.7.4); do not assume it exists.
5. **Event-cut footage changes what the clips mean.** Before any more timing or clock inference, check whether each 15-minute file is continuous in time: look for a burned-in clock, compare scene lighting and shadows across the file, and check whether detections cluster oddly. If files are concatenated occurrences, the inferred camera clock (for example 12:58:33 from a playback offset of 813 s) is invalid, and counts per file are not rates. The time-base audit shows regular PTS, but that cannot detect concatenation. Until checked, label playback-offset clock times "unverified" everywhere (the handoff already says so).
6. **What Wilson's annotations can and cannot do.** They are counts by facility and direction per bin, and timed speeds per rider. They can serve as **count-level and distribution-level** references. They are not bounding boxes or trajectories, so they cannot train the detector, and the speed rows have no timestamps, so they cannot train or validate a per-rider speed model. Existing count comparison (35 study / 32 automatic / 30 manual across the 18 clips) is a count-level reference only; Wilson's counting zone and rules are unknown (ask).
7. **Hand-timing noise.** Half-speed stop-watching reduces reaction error but does not remove it; short zones (25 ft at 19.6 mph is 0.87 s) carry several percent noise per rider. Random timing error mostly adds scatter, but because speed is distance divided by time it also adds a small upward bias in the mean speed (B.1.9); systematic errors such as an unconfirmed start/stop convention can bias more.

### B.7.3 Task changes
- **T1 (first; no new GPU processing):** facility matching of riders, revised after reconnaissance because facility polygons exist for only 2 of 9 sites. The full specification is in **B.8.3**. Report the matched and excluded riders and stop.
- **T2:** build the clip → Wilson file → camera → zone-length key from the count tables; flag clips whose camera cannot be determined.
- **T3:** continuity check of the 15-minute clips (burned-in clock if visible, lighting continuity). Output a `Continuity` sheet; mark clock mapping `unverified` until done.
- **T4 (optional, careful):** bin-level count agreement by facility using Wilson's counts, only after T2 and with his counting rules known. Count-level only; no box-level accuracy claim.
- **T5:** in B.4 (gate timing), replace the single hypothesis with H1/H2/H3 above; G4 (dates test) now also distinguishes H3 from H1/H2; record who drew the lines when answered.

### B.7.4 Draft reply to MetroPlan Orlando (Rithika sends)
> Thank you for the quick reply. To clarify: we are working from a single fixed camera at a time, not tracking riders across cameras. We have Miovision clips from several 2019 corridors and Mighk Wilson's timed-speed tables, and we want to calibrate speed from one camera view. Could you or Mighk tell us: (1) whether the yellow lines visible across the path in some clips (for example Pleasant Hill) are Miovision speed lines or marks Mighk used, and what distance was entered or measured for each; (2) whether the deployments behind our clips had the Miovision speed feature turned on, and if so whether per-object speeds with timestamps were delivered; (3) how the delivered video was cut to occurrences, so we can tell whether a 15-minute file is continuous; and (4) for each site, a description of the camera position (nearest cross street, side of the road, facing direction), since exact coordinates are not available. An approximate description is helpful. Thank you, Rithika

Questions to add for Wilson himself: were the other sheets' Seconds halved before entry (his Silver Star formula halves them); which camera/file each zone length belongs to; how bicyclists were counted (counting zone and rules).

### B.7.5 Do not
Assume the yellow lines are Wilson's gates; use playback offsets as camera clock time; compare our riders with a facility Wilson did not time at that site; treat Wilson's tables as training boxes; treat a deployer-entered distance as measured truth.


## B.8. Reconnaissance results (Codex, 2026-11-18; read-only, no changes, no jobs)
These are from Codex's report; the author of this file has not checked the repository.

### B.8.1 What exists
1. **Facility polygons.** `zones/colonial_north_v1.json` (720×480; provenance incomplete); `zones/colonial_north_v2.json` (Rithika's October 12 annotations; 1440×960 reference size inferred; alignment to check); `zones/study_20261023/university_sw_speed_9dc0b1.json` (source video, frame 8992, 2019-09-25 recording, reviewer r, 720×480; `area_alignment_confirmed=true` for that source view only); `data/zones/colonial.json` (approximate fractions). **Seven sites covering 15 study clips have no polygon set:** Aloma 3, Carroll 1, Columbia 3, Edgewater 4, Lee 2, Pleasant Hill 1, Rinehart/CST 1. Calibration hulls and candidate timing lines are not facility polygons.
2. **Contact points.** 30 manual encounters (29 with usable speeds), from rear-tire clicks in `manual/analysis/normalized_observations.json` (the "rear tire" label comes from the annotation documentation, not from a per-point field). All 32 automatic speeds use the bounding-box bottom-centre proxy (`foot_x`, `foot_y`), not verified tire contacts.
3. **Facility assignment code** exists (`pipeline/goal2_facility.py`, polygon hits with an 85% majority rule; the website assigns facilities from user-drawn regions), but `pipeline/scale_validation/phase_a.py` writes `facility='not_verified'` and `direction='not_verified'` for both streams. Those are placeholders, not findings.
4. **Reproducibility.** The 32 automatic speeds replay exactly (maximum difference 0.0 mph) under the historical full-frame transfer policy; only 2 of 32 produce a speed under the actual saved car-support hull. Commands (create new output directories; not run): `cyclescope/.venv/bin/python -m pipeline.scale_validation.phase_a --reuse-run vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d` and `cyclescope/.venv/bin/python -m tools.build_study_report --phase-a-run vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d --study vision3/best/test_colonial/exp_results/scale_validation/phaseB_20261118T024431Z_126f9dd5`.
5. **Pages.** The timing-line **inspection** page shows prepared stills only (Baxter: three stills at 10, 30 and 50 s; its job has `tracks: []`; no detector-overlay control). The **crossing review** page steps decoded frames, redraws two lines, sets four bracket endpoints and saves reviewer/status/notes as appended JSON records (rider ID, gate endpoints, entry/exit frame pairs, reviewer, confirmation, elapsed-time bounds, source-video hash); distance stays unconfirmed and mph stays empty. Detector outputs exist outside the 18 clips (Colonial upload: 95 track records; GPU smoke test: 4); none found locally for Baxter.
6. **Crossing labels.** The prepared collection has 12 clips, 13 encounters, 9 candidate crossings and 4 unavailable crossings (Aloma, Edgewater, Pleasant Hill, Rinehart). **They were proposed by an AI's visual inspection of stills; none is human-confirmed.** Brackets span 13 or 19 frame intervals (about 0.43 to 0.63 s at 29.97 fps), roughly a quarter to a third of a 1.9 s crossing of a 25 ft gate at 9 mph [my calc]. They are search aids, not crossing labels. Export: `reports/timing_lines/gate_reviews/20261118T040206Z_30818679/exports/20261118T040617Z_45842e7b/gate_crossings.csv`.
7. **Lanes and directions.** Only named facility regions exist. The crossing page records image-relative left/right entry gates, not verified eastbound/westbound lanes.
8. **Clip mapping.** Saved fields: camera/site alias, recording date, device ID, archive member path, chunk number, inferred clock, review offset, 15-minute count bin; some aliases are explicitly `candidate_alias_not_verified`. Baxter is in the archive (48 videos, device SCU8PM, session 2019-09-18; inspection frames from chunk .013).
9. **Count tables.** Extracted .xls workbooks with study name, start date/time, channel and direction labels, 15-minute counts, and facility in channel names. Baxter has four travel-lane channels combining EB/WB labels with movement directions (interpret carefully). No per-rider timestamps or boxes; no image-coordinate counting zone found.
10. **Clock.** Visible in some footage (Baxter). No complete readability or continuity audit; no OCR or time-jump checker in the study tools.
11. **Files.** No complete local set of the nine source videos or the 18 review clips (audited earlier on HiPerGator). The 28 short cyclist clips and the inspection/independent stills are local. The 9,085-video inventory does not mean all are extracted. Source chunks are archive-derived, not necessarily untouched originals.
12. **Slurm and tools.** v19 GPU script: `--account=xiangyan --qos=xiangyan --partition=hpg-turin --gpus=1`. ffmpeg/ffprobe under `/apps/ffmpeg/4.3.1/bin/` after loading the module. SSH authentication expired; reconnect with `bash cyclescope/connect_hipergator.sh`.
13. **Mappings** (under `.../20261118T023121Z_167f869d/remote_inputs/calibrations`; car tracks / hull vertices): Aloma 20/18; Carroll 21/18; Colonial 28/9; Columbia 20/13; Edgewater 20/16; Lee 23/11; Pleasant Hill 22/13; Rinehart 21/16; University 20/10. Road-to-sidewalk transfer is unverified. No Baxter mapping found locally.
14. **Tests.** `cyclescope/.venv/bin/python -m unittest discover -s cyclescope/tests`; `... -s tests`; `cd cyclescope/frontend && npm run build`; browser checks are separate scripts. **The repository has substantial uncommitted modified and untracked files; preserve them.**

### B.8.2 Missing evidence (report and stop)
1. Facility polygons (or any facility labels) for 7 of 9 sites (15 clips); Colonial alignment unchecked.
2. Verified contact points: automatic tracks use a box-bottom proxy; manual rear-tire clicks are not confirmed per point.
3. Lane, direction and gate structure in the website; verified EB/WB assignments.
4. Any human-confirmed crossing label (the existing drafts are AI-proposed and 13 to 19 frames wide).
5. A burned-in clock reading and continuity audit.
6. For Baxter: a calibration mapping and detector tracks (locally none; remote unchecked); only three stills.
7. Interpretation of the Wilson count-table channel labels; no counting-zone definition.
8. HiPerGator access (authentication expired); the source videos and review clips are not local.
9. Confirmation that source chunks match original camera files.
10. A clean repository state (many uncommitted changes).

### B.8.3 T1, revised after reconnaissance (run only after Rithika's approval; report and stop)
Facility polygons exist for only 2 of 9 sites, so T1 does not wait for polygons. It uses a **rider-level, speed-blind human label** of whether each rider was in the facility Wilson timed at that site.
1. **Media check first.** For each of the 29 manual riders (and the 32 automatic tracks where media exists), record whether the media needed to show the rider is available locally. If media is missing, list it and stop. Do not reconnect to HiPerGator or start jobs without Rithika's go-ahead.
2. **Labeling task.** Show the frame(s) around the saved contact click with the contact point marked and name the facility Wilson timed at that site (for example "Wilson timed: Path"). **Hide** the rider's speed, our site mean and Wilson's speeds. Rithika labels `in_timed_facility`: `yes` | `no` | `ambiguous` | `cannot_see`, and the actual facility when clear.
3. **Record per rider:** `facility_status` (`matched` | `unknown` | `ambiguous` | `excluded`) with a reason, annotator, date, frame used, contact-proxy type (manual rear-tire click or automatic box-bottom proxy), `blind_to_speed = true`, and only where a verified polygon applies (University's documented source view; Colonial v2 after its alignment is checked) the polygon assignment as a cross-check, with agreement reported.
4. **Repeat agreement.** Re-label a random subset (for example one rider in five, chosen and recorded before starting) after a delay.
5. **Rerun** `Agreement_vs_Wilson`, `Surprise_vs_Wilson` and `Association` with `matched` riders only; show unmatched riders separately; report per site how many riders were matched and excluded and why. No GPU, no new jobs, no changes to saved results.
6. **Report and stop.**

---

# Part C: Timing-line crossing protocol, methodology and UI requirements (added 2026-11-18)

Motivation (Rithika): the goal right now is (1) to check whether our speeds agree with Wilson's, and (2) to find near-miss candidates. The Timing-line crossing page was unclear (what to mark, which part of the bike, what to do when a video has more than two lines, and why there are no detection boxes). This part defines the procedure, the research design around it, and what the page must show.

## C.0 What "validate the speed" means (two separate questions)
- **V-A, method agreement (rider-matched):** for the **same riders**, does the gate-timing speed (known line distance ÷ crossing time) match the mapping-based speed (learned homography)? This is the only comparison that can test the mapping's scale, and only if the gate's `measurement_status` is `measured_by_source_method_documented` or `independently_measured_by_us` (C.5); otherwise it is conditional on the entered distance.
- **V-B, reference agreement (distribution-level):** do our rider speeds, matched by site, **lane/direction**, facility and zone, resemble Wilson's rider distribution? This cannot validate individual speeds or isolate scale (B.1 and Part A section 2.1).
- **Near-miss:** a separate question: candidate close interactions (C.8). It does not use speed validation to decide.

## C.1 What the Baxter frame and the workbook show
- **The frame has a burned-in clock** ("2019-09-18 12:00:11 PM") [from the screenshot]. This gives a way to check clip continuity and to map playback time to camera clock time (read it; do not infer it from offsets). It resolves the "clock unverified" caveat in B.7.2 once the clock is read and checked for jumps.
- **I count four thin yellow lines** [from the screenshot; confirm]: two across the near lane (left and right) and two across the far lane (far right and far left edge), plus a short white stroke near the lower edge and small coloured dots along the edge lines. The thick double yellow is the pavement's centre line, not a timing line. From a compressed still I cannot tell whether the thin lines are paint or an overlay.
- **In Wilson's workbook the zone length often follows travel direction, but not always** [from files]. Baxter: all 5 East riders 25 ft, all 9 West riders 48 ft. Columbia: East 30 ft, West 28 ft. Carroll: West 39 ft, but East has both 12 and 24 ft. Winter Park: North 32 ft; South mostly 32 ft with one 67 ft. [inference] Each lane/direction can have its own line pair, and a video can hold several gates, which fits the Baxter frame. Direction alone does not identify the distance.
- **Weak visual hint, not a result** [inference]: the far-lane pair is spaced wider in the image than the near-lane pair even though the far lane is more distant (smaller scale), which would fit the far lane being the 48 ft gate. The scale-free G-ratio test (C.5) replaces this guess.
- **No boxes on this page:** the card says "candidate camera alias; exact speed-study session and timing endpoints unverified", and Baxter is not one of the 9 sites in the Phase A to C results. [inference] No detector output has been loaded for this clip, so there is nothing to draw. Gate timing does not need boxes (a person can time a crossing without a detector). The detector's role is only to propose riders (C.4, step 3). The page must say "no detector output for this clip" instead of showing nothing.

## C.2 Operational definitions
- **Line:** a thin line across a lane, with an ID, a lane, a direction and an order along the direction of travel (L1, L2, ...).
- **Gate:** the ordered set of lines for one camera/session, facility, lane and direction. **Gate identifier = `(site, camera/session, facility, lane, direction, gate)`**; any unresolved element is stored as `unknown`, never guessed. Each gate carries three separate fields: `line_identity` (are these the study's lines: `unknown` | `supported` | `confirmed_by_source`), `geometric_consistency` (`not_tested` | `consistent` | `inconsistent`, from ratio tests) and `absolute_distance` (value in feet, source, `entry_status`: `unknown` | `asserted_by_source` | `entry_confirmed_by_source`; and `measurement_status`: `unknown` | `method_undocumented` | `measured_by_source_method_documented` | `independently_measured_by_us`). **A source confirming the value it entered is not a confirmation that anyone physically measured it**; only a `measurement_status` of `measured_by_source_method_documented` or `independently_measured_by_us` counts as measured.
- **Reference point:** the **ground-contact point of the front tire** (where the front wheel meets the pavement in the image). Use the same reference point at every line of a rider's passage.
- **Crossing:** the selected frame where the front-tire ground-contact point reaches the saved line. Current manual review stores one frame/contact per line, two total. Do not require before/after brackets. Automatic observed-segment interpolation remains unchanged and is a separate provenance.
- **Comparable through-passage for research:** a rider crossing both lines with the same reference point, without a U-turn or leaving the target facility. Stops and detours must be flagged and analyzed separately; do not change the current estimator to discard them. Current average gate speed includes waiting, and detours/extended crossings retain equivalent-rate warnings.
- **Rider cluster:** riders whose passages overlap in time in the same gate are one cluster for statistics.
- **Why the front tire contact point:** it is on the ground (the lines are on the ground), it is visible on approach, and it matches the usual "front wheel reaches the line" convention. Handlebars and the rider's body are above the ground and appear to reach a ground line earlier because of perspective, so never mark them.
- **Why consistency matters more than the choice:** a rigid bike moves the same distance whether you track the front or the rear contact point, so either gives the same speed **if used at both lines**. Mixing them (front at L1, rear at L2) adds or removes a wheelbase of about 1.1 m (assumed typical, not verified), which is about 14% of a 25 ft (7.62 m) gate. This also matters for Wilson's data: his timing convention is unknown, and a start-at-front, stop-at-rear convention would bias short zones low (see C.9 and the questions).

## C.3 Step-by-step annotation procedure (for the annotator)
1. **Set up the gates once per clip:** mark each line's two endpoints (candidate lines) and assign camera/session, facility, lane, direction and order, using `unknown` where not established. Enter a distance only if a source gives it (Wilson's workbook, Miovision, a measurement) and label it `asserted_by_source`.
2. **Read the clock:** note the burned-in clock at the first frame and again at the last frame, and any jump.
3. **Scan the whole clip window for passages, in order, with the frame stepper** (not only where boxes appear). Log every cyclist who enters a gate lane, including ones the detector missed. Record the scanned time intervals.
4. **For each rider, pick the gate/lane/direction, then mark two crossings:** select the frame where the front-tire ground-contact point reaches Line 1 and click that contact point; repeat once for Line 2. Both colored line labels and saved contact dots should remain visible while editing. Do not request four before/after points. Save, revisit, correct or delete either crossing separately.
5. **Timing and uncertainty:** retain the selected frame and contact for each line. Current manual gate time is frame/reported FPS; the existing ±one-frame selection allowance per line is not a measured before/after interval or a complete confidence interval. Do not claim actual PTS gate timing without implementing and validating it separately. Do not fabricate `t_before`, `t_after` or bracket-gap quality from the two clicks. Automatic bracketing/interpolation is unchanged.
6. **Occlusion:** if the front contact point cannot be identified at either line, leave it unfinished or mark cannot determine; do not guess or silently substitute a different reference point. A separate future rear-tire sensitivity study would require a distinct protocol and consistent rear contacts at both lines; it is not part of the two-click workflow.
7. **Flag:** group riding (several riders at once), a rider who slows or stops between lines, wheel-less or wheelchair/scooter users (record the type), riders in the other lane, and any doubtful crossing. Use "cannot determine" instead of forcing a click.
8. **Do not look up Wilson's speed for that site while annotating** (blinding).
9. Save. The page computes crossing times, `Δt` per line pair and a speed labelled "conditional on asserted distance" (C.5).

## C.4 More than two lines (optional future research, not required review)

Current review uses one selected two-line gate and two clicks per rider. The ideas below require separate authorization and must not increase the current mandatory annotation burden.
- Number lines per gate in travel order (for example `BAX-W-L1, BAX-W-L2, BAX-W-L3`). Each rider logs a crossing time at **every** line crossed.
- Compute every consecutive segment's speed, not just first-to-last; large differences between segments flag a rider who accelerated or braked.
- With three or more lines in one gate, `(t3 - t1) / (t2 - t1)` estimates `D13 / D12` for a rider at roughly constant speed, so **relative** line spacing can be checked from timing alone (C.5, test L4); this says nothing about the absolute distance.
- Do **not** average speeds across different gates (the lanes have different distances); report per gate.
- If Wilson lists two zone lengths for one direction (Carroll East 12 and 24 ft), look for three lines or two separate camera views; do not assume.

## C.5 Check the lines and their distances (three separate questions)
Track **line identity**, **geometric consistency** and **absolute distance** separately (C.2). A ratio check can never establish an absolute distance: doubling both distances leaves the ratio unchanged.
- **Line identity (are these the study's lines?):**
  - **L1, occlusion test:** when a vehicle or rider passes in front of a line, is the line still drawn over it (overlay) or hidden by it (physical mark)? One frame is enough.
  - **L2, fixed-vs-moving test:** across several 2019 dates, does the line stay at the same pixel position while road features move relative to it (overlay), or stay at the same place on the road (physical marks)? An overlay supports a deployer-drawn Miovision line (H1 in B.7.2); a physical mark that appears only on some dates supports H2.
  - **L5, source check:** ask MetroPlan/Wilson (Part A Appendix A and B.7.4) and record the answer.
- **Geometric consistency (relative spacing only):**
  - **L3, G-ratio test (scale-free):** project each gate's line endpoints to the road plane with a rectifying mapping (perspective only; scale cancels in the ratio) and compare the ratio of the two gates' separations with the ratio of Wilson's zone lengths for those lanes (Baxter: 48/25 = 1.92). A match supports that the relative spacing is consistent with his two lengths and that the lines may be his; it cannot show that a separation is 25 ft. Measure along the lane path, not a chord (Baxter's road curves in the frame) and say how.
  - **L4, time-ratio test:** where a gate has three lines, compare the median over riders of `(t3 - t1)/(t2 - t1)` with `D13/D12`.
- **Absolute distance:** an entered distance stays `asserted_by_source` until the source confirms the value (`entry_confirmed_by_source`), and it is treated as **measured** only when `measurement_status` shows a documented measurement (`measured_by_source_method_documented`: the source states how it was measured, for example field tape or an aerial measurement of named features; or `independently_measured_by_us`: a measured length on site, an aerial or street-level measurement of the same two features on the same plane, or road-inventory width with matched image evidence per Part A section 4). Agreement of the learned mapping's scale with an entered distance is informative but not independent, because the mapping is prior-based.
- **Interpretation rule:** passing L1 to L4 supports identification and internal consistency; it does not make the distance verified. Speeds computed from a distance without a documented measurement are labelled "conditional on the asserted distance".

## C.6 Computation and error budget
- **Gate speed (mph)** = `distance_ft / Δt_s × 0.681818`, per gate and per rider; `Δt` from the two selected crossing frames for current manual review; existing automatic observed-segment interpolation remains separate.
- **Frame time:** use the recording's reported FPS for the current gate implementation; 1/29.97 = 0.0334 s is an example, not a universal rate. Actual-PTS pixel TTC/PET timing is a separate path. Check variable-rate/discontinuous recordings before drawing precision conclusions.
- **Error budget** [my calc]: if each crossing is judged within ±1 frame, worst-case `Δt` error is about ±0.067 s. On a 25 ft gate that is about ±3.5% at 9 mph (Δt about 1.9 s) and about ±7.8% at 20 mph (Δt about 0.85 s). Shorter gates and faster riders carry larger error. Report this beside every result.
- **Bias from timing noise:** because speed is distance over time, timing noise adds a small upward bias to the mean speed (to first order the square of the relative timing error) [my calc]; report it with the error budget. Interpolation reduces quantization error only.
- **Distance uncertainty** (a deployer-entered or workbook value, not measured truth) is a separate term; carry it as an interval until `measurement_status` is `measured_by_source_method_documented` or `independently_measured_by_us`.
- **Reference-point sensitivity (optional future study):** separately authorize and pre-specify a small repeat-label subset before collecting extra labels. Do not add mandatory rear-tire or before/after clicks to the current two-click workflow. A small observed difference alone does not establish independent accuracy.

## C.7 Comparisons and allowed claims
- **V-A:** Bland-Altman agreement (mean difference and limits of agreement) and the ratio of mapping speed to gate speed, per independent rider cluster, per gate. Allowed: "conditional on the asserted gate distance, the mapping speed differs by X% (limits Y)". Not allowed: a global scale factor; applying the ratio as a correction.
- **V-B:** distributional agreement per (site, lane/direction, facility, zone) with the clustering rules in Part A section 2.1; list every excluded rider with a reason; show Wilson's riders for the **same lane/direction** only.
- Report all gates and sites, including those that disagree.

## C.8 Near-miss within this design
- **Candidates:** same-lane passages where a motor vehicle overtakes a cyclist, plus other close interactions; found by annotators scanning the same windows (the detector only proposes) so that no candidate depends on a detection.
- **Tier 1 (available now):** the timing of the vehicle and the cyclist across the same gate (PET only where both occupancy boundaries are observable; otherwise unavailable), image-space gap at closest approach, ranked for review. No metres.
- **Lateral clearance (Tier 2) stays unavailable** unless matched image/ground evidence exists for the plane both users' ground contacts are on. The gate lines give an along-road scale for a lane; they give no lateral scale.
- Near-miss and legal definitions are not set; do not label cases "near misses" until a definition and a review protocol exist.

## C.9 Methodology checklist for a journal-style write-up
1. **Research questions and hypotheses written before looking at outcomes** (V-A, V-B, near-miss candidates). Freeze the analysis plan.
2. **Data and sampling:** the footage is cut to occurrences, not continuous (MetroPlan), so state the sampling frame, how many clips and hours, how each was selected, and the clock continuity check. Counts per clip are not rates.
3. **Instrumentation:** how each gate's lines and distances were established and what evidence supports each (C.5), with the source of each distance.
4. **Operational definitions:** reference point, crossing, valid passage, lane/direction, facility (C.2).
5. **Annotation procedure and training:** C.3; annotator blinding to Wilson's speeds.
6. **Reliability:** repeat annotations by the same person after a delay and by a second annotator on a subset; report agreement of crossing times (frame differences, ICC) and speeds (Bland-Altman).
7. **Error budget:** C.6.
8. **Analyses:** primary V-A and V-B as in C.7; sensitivity to reference point, to gate distance, to excluded riders, and to the hull/extrapolation flag.
9. **Selection and enumeration:** human scan of whole windows; detector-proposal recall estimated on a subset scanned without proposals.
10. **Reference limitations:** Wilson's hand stop-watching at half-speed (random noise), his sample selection (he timed one lateral position per site, unknown inclusion rules), no timestamps, unknown convention for start and stop (front or rear wheel).
11. **Threats to validity:** unverified gate distances, curved roads (arc vs chord), planes (road vs raised sidewalk), group riding, small samples per site, one year of data.
12. **Reporting:** list every excluded rider and reason; share the annotation protocol, code and (if allowed) the annotations; state ethics or IRB status for video of people in public spaces (check with your IRB).

## C.10 UI requirements for the Timing-line crossing page (Codex)
1. **Instructions on the page:** collapsible protocol text with a diagram of the front tire contact point, and the rules in C.3.
2. **Gate manager:** create lines (ID, order), group them into gates keyed by `(site, camera/session, facility, lane, direction, gate)` (unknown allowed), and keep three separate fields per gate: `line_identity`, `geometric_consistency` and `absolute_distance` with its source, `entry_status` and `measurement_status` (C.2). Allow more than two lines per gate and several gates per clip.
3. **Frame control:** previous/next frame, keyboard arrows, zoom, and a display of frame index, PTS and the burned-in clock (with a field to enter the clock at the first and last frame).
4. **Passage workflow (two clicks only):** choose the gate and mark one front-tire ground-contact crossing frame per line. Keep line labels and saved dots visible; permit correction and individual deletion. Store the two selected frames/contacts and current annotation method. Retain existing speed and timing-allowance behavior. Do not reintroduce a four-point mode as a requirement or relabel the allowance as an observed bracket.
5. **Enumeration:** a sweep mode that records which time intervals were scanned, so unscanned time is never treated as empty.
6. **Detector overlay:** show boxes when detector output exists for the clip (with a confidence toggle); otherwise show "no detector output for this clip". Annotators must be able to log a rider even if no box exists.
7. **Checks on save:** same reference point at every line of a passage; crossing times increase along the gate order; one passage per rider cluster entry; duplicates flagged.
8. **Reliability mode:** hide earlier answers for repeat and second-annotator sets.
9. **Blinding:** do not display Wilson's speeds on this page. Do not show the draft crossing brackets (B.8.1 item 6) to annotators; if they are shown, record `saw_draft = true` so assisted and independent labels stay separate.
10. **Export specification (future documentation/schema work):** preserve original selected frame/contact per line, reference point, gate, distance provenance, annotation method, timing convention, existing allowance and reviewer exposure where known. Keep historical bracket records distinct and immutable; do not manufacture missing before/after observations from two clicks. No export/schema implementation is authorized now.


## C.11 Questions to resolve (Rithika)
1. For Baxter, which lane in this view is East and which is West (or is the camera direction unknown)?
2. Are there detector outputs for any Baxter clip, or only these inspection frames? (If only frames, a detector run is needed only for rider proposals.)
3. Which clips (dates, bins) at Baxter and the other sites do you want annotated first, and are they in the 2019 speed-study set?
4. Does the page have controls beyond the header and the frame shown (a screenshot of the full page would show what to rename or hide)?
5. Resolved by current workflow: front-tire ground contact at both lines; two selected crossing frames only. Earlier rear-tire mapping experiments retain their original provenance.

## C.12 Do not
Mark handlebars, rider body or bike frame instead of a tire contact point; mix front and rear contact points within one passage; average speeds across gates with different distances; treat an unverified or merely asserted gate distance as measured; treat a source's confirmation of an entered distance as a physical measurement; treat a ratio test as verifying an absolute distance; guess an unknown gate element; treat a wide bracket as a precise crossing; show Wilson's speeds to the annotator; treat unscanned time as empty; call any candidate a near miss.

---

# Part D: Pre-specified analysis for the Pleasant Hill expansion and the Aloma check (added 2026-11-19; fixed before any new results are reviewed)

**Historical pre-specification:** the original bracket-based design below is retained as a dated record, not rewritten as though the current workflow was pre-specified. The November 23 owner-approved amendment keeps two clicks per rider. Historical P/M/C tiers apply only to genuine before/after bracket data; current two-click annotations stay separately labeled exploratory and retain `primary_eligible=False`. Do not reuse bracket-based power/precision claims for two-click data. Any future primary analysis of two-click data needs a prospectively frozen amendment and repeat-annotation reliability assessment; no new analysis is authorized here.

Codex: do not change historical rules after seeing results. Record deviations and their reasons explicitly.

## D.1 Status taken from the latest handoff (HANDOFF_6670e6)
- T1 is complete: 62 facility labels (43 yes, 14 no, 5 cannot see); 21 manual and 21 automatic facility-matched speeds. **Facility matching does not remove the Aloma and University differences** (Aloma Path manual 19.37 mph, n = 3, vs Wilson 13.58, N = 26; University sidewalk 16.98, n = 4, vs 9.49, N = 78). Facility mismatch is therefore not the explanation.
- Pleasant Hill pair: both crossings saved with coarse brackets (elapsed 2.015 s and 2.021 s). With the **assumed** 25 ft the gate speeds are 8.46 and 8.44 mph, against mapping speeds of 8.77 and 9.22 mph (mapping 4% and 9% higher) [from files; my arithmetic]. The brackets are 3 and 6 to 7 frame intervals, so each Δt carries about ±7% to ±8% at the bracket limits; the 4% to 9% difference is inside that. The two riders are one cluster, the distance is assumed, the line identity is unverified, and `saw_draft = true`.
- The pilot hour's clock reads 12:00:01 PM at the start and 12:59:59 PM at offset 3598 s, so that hour is continuous in net (a cut that dropped time would show as a jump); intermediate continuity is not exhaustively checked.
- Fourteen Pleasant Hill hours (56 workbook-counted cyclists; 17 zero hours excluded) are queued as GPU jobs. This is a **targeted sample of hours that Wilson's count workbook marks as positive**, not a whole-recording recall or false-positive evaluation.

## D.2 Primary question (Pleasant Hill)
Are gate speeds from the visible lines, with the workbook's 25 ft assumed, distributed like Wilson's 41 Pleasant Hill riders (mean 9.88 mph, SD 3.89, range 5.2 to 19.6) [from files]? His speeds came from the same deployment's video (he "went back to do the speed analysis"), so the riders may largely overlap with ours; that is unconfirmed. Consistency supports the combination of (line identity + assumed distance + his timing convention) jointly; it cannot separate them. Inconsistency is ambiguous (not his lines, different distance, different convention, different riders).

## D.3 Population and enumeration
All cyclists who traverse **both** lines on the path in the 14 hours, enumerated by human review of every 15-minute bin (the detector only proposes). Record exclusions with reasons (outside the path, one line not visible, stopped or turned back, non-bicycle). Riders in a group or overlapping in time form one cluster. Report the enumerated count per 15-minute bin next to Wilson's workbook count (count-level comparison only).

## D.4 Historical bracket timing tiers (not the current two-click workflow)
- **P:** adjacent-frame brackets at both lines.
- **M:** every bracket at most 7 frame intervals (about 0.23 s at 29.97 fps), the widest the owner has saved so far.
- **C:** anything wider.
- **Primary analysis = P and M**, carrying a Δt interval for each rider; **C is excluded** and reported separately. Reason [my calc]: if the crossing is anywhere in its bracket, the timing error for a 3 and 6 frame pair has SD about 0.065 s (3.2% of a 2 s gate); the error is random across riders, so the mean over about 50 riders carries about 0.5%. A requirement of adjacent frames (the earlier rule) would discard nearly every rider and was written for individual-rider precision, not for a population comparison.
- **Bias check:** the same person re-annotates 10 randomly chosen riders (chosen and recorded before starting) at least one day later; report the mean signed difference in Δt to detect systematic early or late bracket choices.

## D.5 Outcomes and methods
- Ratio of means (ours / Wilson's) with a cluster bootstrap 95% interval; difference in medians and quartiles; a two-sample Kolmogorov-Smirnov distance as a descriptive.
- **Power, stated beforehand** [my calc]: if our riders and his are independent samples (N = 56 and 41), the 95% half-width on the ratio is about ±16%; if his 41 are a subset of our 56, about ±6%. The design cannot detect a distance error smaller than that. Use the count comparison (D.3) to say which case is closer; do not assume the subset case.
- Decision rule: "consistent" if the interval for the ratio contains 1, with the interval width reported; otherwise "inconsistent, ambiguous". Do not call it validation. Apply no scale correction. Do not pool Pleasant Hill with other sites.

## D.6 The Aloma check (rider-matched discriminating test)
For the three facility-matched Aloma riders (mapping mean 19.37 mph), mark the visible lines and crossing brackets if the lines are present, using Wilson's 25 ft for Aloma Path as an **assumed** distance. Pre-stated reading, all conditional on line identity and the assumed distance: gate speeds near the mapping speeds suggest the riders are genuinely fast (a different population from Wilson's); gate speeds near Wilson's Aloma mean (13.6 mph) suggest the mapping overestimates at that camera; anything in between is unresolved. Three riders cannot support a scale estimate; this only tells which explanation to pursue.

## D.7 Historical bracket-page requirements (superseded for current two-click review)
- The simplified Pleasant Hill timing page currently sets `saw_draft = true` for every annotation. That is correct for the two pilot riders (prior exposure unrecorded). For riders **with no AI-proposed brackets** the page must be able to record `saw_draft = false`, or the whole expansion is excluded from the independent analysis by default.
- Store `bracket_gap_frames`, tier (P, M or C) and the Δt interval for every crossing.
- Keep the workbook-assumed speed in its own field, labelled "conditional on the assumed 25 ft".

## D.8 Do not
Treat the two Pleasant Hill riders as two samples; present assumed-distance speeds as verified; relax or tighten the tiers after seeing results; claim recall or false-positive rates from the positive-hours sample; apply a scale factor.

---

# Part E: Landmark map scale, scale-invariant time measures and interaction-candidate review (added 2026-11-23; planning only, implement each item only when Rithika approves it)

## E.1 Source of the ideas
Two UCF papers from the same Florida research program, both on vehicle-pedestrian conflicts at mid-block crossings (not cyclists): Ahsan, Abdel-Aty, Anwari (2024), *Journal of Safety Research* 91:68-84 (112 h video, 7 sites, 410 observations); Abdel-Aty et al. (2025), *Evaluation of Midblock Pedestrian Signals (MPS)*, FDOT report BED26-977-12 (about 600 h, 14 treated and 5 reference sites, RT-DETR + ByteTrack). **Neither reports a quantitative speed-accuracy figure**; validation is manual inspection plus, in the 2024 paper, a roughly 20-minute drone flight. They are precedents for methods and definitions, not validation of our speeds.

## E.2 Landmark-based map scale (a Phase C candidate; Pleasant Hill first, then Aloma)
Their step: a perspective transform from image pixels to map (GPS) coordinates, using matched landmarks; the 2024 paper's flowchart shows a map feeding the transformation. Ours:
1. Use the GIS point for the site (Pleasant Hill GIS ID 26; Aloma GIS ID 25) only to find the scene in aerial imagery. The GIS points are study locations, not verified camera positions, and they do not create a homography by themselves.
2. Rithika marks at least 4 non-collinear landmark pairs (ideally 6 or more, spread across the path area) on the **same plane** as the riders (the path, not the road or the sidewalk edge if the plane differs). Record every pair's provenance: imagery source, capture date, terms of use.
3. Convert coordinates to a local projected system in metres (not raw degrees) and fit the homography. Report the fit residual in metres and a leave-one-out error.
4. **Hold-out check:** measure a feature not used in the fit through the mapping and compare with its aerial measurement. Report residuals and imagery uncertainty. A feature from the same aerial image tests internal consistency, not independent physical accuracy. Passing alone does not justify `independently_measured_by_us`; document independent measurement evidence and its uncertainty before assigning that status.
5. Project the saved yellow-line endpoints through this mapping and report their separation against Wilson's 25 ft (7.62 m) as a ratio with uncertainty. Interpretation as in C.5: agreement supports the lines and the assumed distance together; disagreement is ambiguous. Do not apply any correction.
6. Report the same-plane extrapolation limit: no values outside the landmark hull unless flagged.
GIS coordinates alone cannot provide camera calibration, road dimensions, camera orientation or a verified ground plane. The supplied study-site Z values are all zero, not measured elevation. A workbook length between two lines supplies one longitudinal distance, not a full homography or lateral scale.

Rithika would mark landmarks only in a separately authorized pilot. The existing calibration tool accepts paired landmarks and facility polygons; any map-coordinate/residual helper remains a proposal. This amendment adds no helper and changes no calibration or metric code.

## E.3 Planned scale-invariance and sensitivity tests (specification only)

**No tests or calculations are added/executed by this amendment.** A future authorized test-only change must exercise the existing estimators without relaxing thresholds or correcting saved results. Separate the following questions:

1. **Ideal geometric invariance:** for synthetic continuous trajectories, timestamps, conflict region and full footprints transformed consistently, test uniform factors 0.5, 0.75, 1.25 and 1.5. For geometric occupancy/constant-velocity overlap definitions, times should remain unchanged within a tolerance fixed before execution. Scale all spatial quantities consistently; fixed physical dimensions cannot be silently left unchanged. Check statuses and event identities as well as numeric times.
2. **Affine shape test:** stretch either axis by 0.8 or 1.2. If positions, velocities, full footprints and region all undergo the same invertible affine transformation, overlap times can also remain invariant. Do not require a change as the expected result. Separately test a mapping-only distortion that leaves footprint assumptions fixed; report any differences as model sensitivity, not proof of real-world error.
3. **Actual implementation:** run the calibrated and pixel branches separately, with current grid, footprint construction, hull, thresholds, continuity rules and horizon documented. Then distinguish consistently transformed spatial parameters from parameters intentionally held fixed. Pixel-grid quantization, axis-aligned footprint reconstruction, fixed thresholds and eligibility can change outputs even when ideal continuous geometry is invariant. Record changed candidate sets, statuses and values; do not force a pass by modifying the estimator.
4. **Fixtures:** include crossing trajectories, parallel movement, sequential shared-area passage, simultaneous overlap, missing/discontinuous observations and no-conflict cases. Keep sequential PET separate from simultaneous occupancy. Retain actual timestamps and the original uncertainty/insufficient-data behavior. Where a metric such as RTTC is not implemented, mark the test unavailable rather than inventing an output.
5. **Acceptance/reporting:** freeze expected ideal invariances and numerical tolerances before running. Report absolute timing differences, status changes and sensitivity to spatial discretization separately. Do not apply factors to saved speeds or use these tests to claim calibrated physical TTC/PET. Candidate and speed outputs must remain unchanged by test execution.

Spatial gap, lateral clearance and DRAC need valid absolute scale and geometry; they remain unavailable without it. Timing measures are not automatically geometry-free: plane, contact, footprint and conflict-area assumptions remain material. Until invariance is demonstrated for the specific estimator, label results **approximate image-space / plane-dependent / exploratory**, not universally scale-invariant.

## E.4 UCF reporting categories (context only; not validated for cyclists)
TTC or RTTC at most 1 s: serious; above 1 and up to 3 s: moderate; above 3 s: none; values above 10 s are not conflicts. DRAC at least 4 m/s2: serious; 2 to under 4: moderate. Sequential PET = the time from one object's exit from a shared conflict area to the other's entry. Simultaneous image-proxy occupancy is a separate diagnostic; a numeric zero in our current output does not prove a physical collision. Use these only as labelled categories next to our values ("meets the UCF-style category X"). They were set for crossing and rear-end conflicts, not for same-direction cyclist passes, which need lateral clearance. They do not define a near miss for this project.

## E.5 Review of the "Interactions" page (from Rithika's screen, 2026-11-23)
What the page shows, from the pasted text (about the first 10 of 22 candidates): every candidate visible has **PET = 0.000 s with sampling interval 0.000 to 0.000 s** and **TTC = "insufficient observations or velocity fits"**. Reading:
1. **Separate simultaneous image overlap from sequential PET.** Current code returns numeric zero with `simultaneous_occupancy=True` for overlapping shared-cell occupancy. Preserve that calculation and raw result for now. In a future authorized presentation/reporting change, display it as **“simultaneous image-space overlap — sequential PET not applicable”**, separately from numeric sequential PET with observed entry/exit boundaries. Report overlap duration only where supported by observations; missing boundaries mean unknown/truncated duration, never assumed zero. Preserve category counts and the original output for reproducibility. Neither overlap nor `[0,0]` sampling bounds prove a collision or zero physical uncertainty. Do not recode all zero values indiscriminately; use occupancy provenance and uncertainty.
2. **The zone is not a conflict area.** It is the image region between two extended yellow lines and includes road and grass. A PET or overlap needs paths that cross in a defined conflict area. Add an optional user-drawn conflict polygon and record which zone was used.
3. **Possible duplicate or fragmented identities — flags only.** Persons #10–#12 paired with nearby vehicle IDs and #3's neighboring vehicle pairs motivate review, not an identity conclusion. A future diagnostic may flag IDs whose observed end/start times, positions, class and appearance support possible fragmentation, retaining the evidence and uncertainty. Show original IDs and all original pair results. Do not automatically merge IDs, collapse nearby pairs into one event, infer lanes or select a leading vehicle. A queue, multiple genuine vehicles or group riding can produce similar patterns. Any merge is an explicit human decision with provenance; a future event-level/lane-level analysis needs its own validated lane assignment and pre-specified protocol.
4. **Stationary vehicles.** Flag candidates whose vehicle is stationary or queued as a separate category.
5. **Time labels** such as 19:02.9 are playback minutes and seconds, not camera clock time (unless a clock reading is stored).
6. **Class check:** show both objects' classes (person, cyclist, vehicle) and allow reporting a misclassification.
**Review protocol (no new detection run):** the reviewer, blind to any PET or TTC value, labels each candidate as `physically_close_interaction`, `perspective_or_occlusion_overlap`, `duplicate_or_fragmented_id`, `stationary_or_queued_vehicle`, `misclassification`, `cannot_tell`, or `confirmed_near_miss` (only once a definition exists). Sample 30 candidates at random (rule fixed beforehand); report each category's share with a Wilson 95% interval. This estimates how useful the list is as a screening list (candidate precision). To estimate misses, one person scans the same hour with the candidate list hidden and logs every close interaction. No near-miss rate or accuracy claim follows from either.
**Proposed read-only diagnostics first (CPU; separate authorization):** distinguish sequential PET, simultaneous occupancy, uncertain ordering and insufficient data; count vehicle IDs per person within 2 s without deduplication; report possible-fragmentation flags and supporting observed gaps; report supported overlap durations and truncated boundaries; stationary/queued flags; counts per clip. Temporal groups are diagnostic neighborhoods only, not merged identities/events. No new diagnostics are run by this amendment.

## E.6 Future validation idea (not now)
A drone flight alongside the cameras was used by the 2024 paper for validation. A comparable check here would be team-member rides with GPS bike computers past a fixed camera over a tape-measured distance, giving matched rider-level speed truth. It needs new recording and an IRB or lab check; do not assume it.

## E.7 Do not
Cite these two papers as validation of any speed or tracking accuracy; treat PET = 0 as a crash or near miss; apply their thresholds to cyclist passes as a definition; use the GIS study points as camera positions; apply any aerial-derived correction to saved speeds; restore four required manual clicks; automatically merge or collapse flagged IDs; claim untested scale invariance; treat GIS site coordinates as sufficient calibration; change existing speed/TTC/PET calculations under this documentation-only amendment.