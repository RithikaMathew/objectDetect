# Gate 1 — tire-contact data audit

The original ledger below is preserved. See the [invalid speed mark reconciliation](invalid_mark_audit/REPORT.md) for the corrected development reference tables and review status.

Phase 0 is complete. Baseline evaluation, data splitting, and training are paused pending approval.

## Human crossing marks

| Site | Videos | Retained cyclists | Current marks with frame and point | Marks with PTS | Exact-frame box | Tracks with two marks |
|---|---:|---:|---:|---:|---:|---:|
| Pleasant Hill Path | 13 | 54 | 27 | 27 | 16 | 13 |
| Rinehart Path | 88 | 159 | 228 | 228 | 138 | 114 |
| West Orange Path | 52 | 72 | 68 | 68 | 49 | 32 |
| **Total** | **153** | **285** | **323** | **323** | **203** | **159** |

| Site | Original tracks | Manual additions | Merged tracks | Reidentified tracks | Current marks traced to an old ID | Historical mark records |
|---|---:|---:|---:|---:|---:|---:|
| Pleasant Hill Path | 45 | 1 | 8 | 0 | 0 | 14 |
| Rinehart Path | 127 | 13 | 15 | 4 | 0 | 20 |
| West Orange Path | 60 | 6 | 6 | 0 | 4 | 2 |
| **Total** | **232** | **20** | **29** | **4** | **4** | **36** |

The mark-level categories are 240 original, 38 manually added, 37 merged and eight reidentified. Merges take precedence in these exclusive categories. The original class is recorded separately, so a spatial match to a previously relabeled track remains visible.

- The CSV has 323 current marks and 36 historical records. The historical set includes 29 superseded or archived crossing clicks and seven older before/after bracket clicks. Three historical records have no resolved retained cyclist ID. Audit copies of the same mark are deduplicated.
- All extracted marks had an in-range frame and an in-image point. The extractor preserves raw coordinates and flags missing or invalid points. Missing exact-frame boxes remain blank. Those 120 marks will need explicit handling for video crops.
- Four West Orange tracks have mixed human and automatic timings, and only their saved human clicks appear as current marks. One Pleasant Hill cyclist has one human mark and no supported completed gate speed.
- Twenty-four full human pairs travel from Line 2 to Line 1. Either direction is valid. Separately, two comparable automatic/human pairs disagree on the crossing order. The extraction preserves both recorded line IDs.

## Original snapshot matching

All 153 snapshots passed the existing integrity check. The audit records all 285 retained cyclists. Matching uses boxes on shared frames, at least three shared frames, at least 20% overlap relative to the shorter track, and mean IoU of at least 0.45. Supported saved lineage ranks before spatial-only matches. The top candidate must lead another candidate in the same lineage tier by at least 0.10 mean IoU. Matching uses neither the human mark nor the original class.

| Site | Supported original matches | Full automatic pairs across retained tracks | Full automatic and two usable human marks | Same order | Opposite order |
|---|---:|---:|---:|---:|---:|
| Pleasant Hill Path | 53 | 39 | 0 | 0 | 0 |
| Rinehart Path | 139 | 44 | 0 | 0 | 0 |
| West Orange Path | 65 | 39 | 4 | 2 | 2 |
| **Total** | **257** | **122** | **4** | **2** | **2** |

The 257 matches comprise 252 supported lineage matches and five spatial-only matches. Twenty-seven tracks had no supported match and one was ambiguous. Three accepted matches had a different original class, including two cars and one unscored track. Their proposed identity link remains geometric evidence.

The audit ran the production crossing kernel on the chosen original snapshots with current gate geometry and without human contacts. It preserves the app's nominal-FPS estimate and a separately computed speed using PTS where available. Original fragments were not spliced. The earlier same-ID audit found three full comparisons. This pass recovered one additional merged West Orange comparison, with an order conflict.

There were also 113 marked lines with a unique original single-line suggestion on a track without a usable full original pair (11 Pleasant Hill, 81 Rinehart and 21 West Orange). The app's candidate marker frames are rounded. These can inform line-level baseline coverage after reconstructing their fractional times. They cannot supply a paired speed.

## Reviewer exposure, media, and hardware

1. **Overlay exposure.** The current Speed interface can display inferred crossing dots before and during marking. All current records match audit events labeled owner_assisted_speed_contact. The logs lack named reviewer IDs or per-click visibility history. Rithika later confirmed that she marked crossings independently without seeing the automatic predictions. There is no human noise-floor measurement or independent physical speed reference.
2. **Video and frame index.** The marks use zero-based playback-clip frame numbers. Speed review currently derives the frame index from nominal FPS; PTS is available for the interaction-review timeline. A saved frame is relative to the job clip, not the source-hour video. The job's video.mp4 is the playback asset. Selected quarter-hour clips are produced from the archive or extracted original sources and may be local or remote. For standard uploads, the original local asset can be stored as upload. The video manifest lists source paths, local and remote playback paths, source offsets, frame counts, and input hashes recorded at inference. The audit did not fetch remote videos or hash the local video bytes themselves.
3. **PTS and clip access.** Rinehart and West Orange contribute 296 mark timestamps from saved metadata. Pleasant Hill contributes 27 from caches validated against video size and modification time. For all 323 marks, the nominal seek midpoint selects the same index on the PTS timeline. This does not reconstruct the exact frame the browser showed during the historical marking session. Of 104 marked videos, 48 have local playback files and 56 are remote-backed without a local file.
4. **Hardware.** Local Python detects Apple Silicon, PyTorch 2.15.0, an available MPS accelerator, and no CUDA GPU. Model compatibility and training speed on MPS remain untested. No training or HiPerGator connection was attempted.

## Reproduction

    cyclescope/.venv/bin/python reports/cyclescope_research/tire_contact/extract_ground_truth.py

The output includes ground_truth.csv, track_matches.csv, video_manifest.csv, phase0_summary.json, and an append-only run log. The extractor reuses the frozen reviewed-video list, snapshot integrity checks and gate-speed kernel. No app kernel, job state, original snapshot, or video was modified.
