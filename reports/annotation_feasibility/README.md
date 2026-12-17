# Can CycleScope learn from reviewer corrections?

## Recommendation

Start with an audit of cyclist classification and tracking errors, then run a small supervised RT-DETR pilot with complete labels, original examples and targeted hard cases. Use active learning to decide what people review next. Keep each model version frozen until it passes an independent comparison. Defer vision-language model fine-tuning.

The existing corrections support a useful pilot and a direct test of downstream classification. They are too sparse to promise a general improvement across cameras. In particular, the most promising way to reduce pedestrian corrections may be to revise how CycleScope combines its existing classifiers.

**No training was performed.** This report covers a local snapshot. The audit produced aggregate tables only. No detector, model weights, website behavior, job records, manual marks or study predictions were changed.

## What was inspected

- [Library coverage](locations.csv) accounts for 15 named locations. Of 885 local job states, 31 reserved test jobs were skipped by ID before reading their annotations. The remaining inventory includes 394 ready field jobs, 24 research-only entries, five miscellaneous uploads or tests and 431 unfinished or failed jobs. The latter three groups do not contribute field labels. Of the 394 field jobs, 139 have review completion recorded.
- [Detailed inventory](inventory.csv) separates recording groups, lighting and annotation types. [Relabels](relabels.csv) gives class transitions. In the inventory, rows marked Total or all are subtotals. Do not sum them with detail rows.
- I matched non-test jobs to the [reserved split manifest](../../reports/cyclescope_research/tire_contact/split_manifest.json) using source paths and input hashes. **35 non-test clips share an archive recording with a test clip**, 26 at Rinehart and nine at West Orange. Their playback hashes differ. They may be separate time slices, but using them would violate recording-level separation. Only aggregate annotation counts are included here. Exclude the entire source recording from model development. Keep Baxter diagnostic as in the prior study.
- “Screen further” means a first-pass candidate pool. Before any future export, resolve file aliases, overlapping ranges, camera sessions, upstream training data and the independent location split. The pool is not approved for training.

## How many annotations exist?

| Scope | Valid cyclist boxes | Distinct frames | Clips | Parent recordings | Active class changes | Removed pipeline tracks |
|---|---:|---:|---:|---:|---:|---:|
| All non-test field jobs | 88 | 80 | 37 | 32 | 120 | 140 |
| Shared-source quarantine | 14 | 13 | 7 | 6 | 18 | 24 |
| Baxter diagnostic | 33 | 28 | 11 | 9 | 1 | 8 |
| Remaining for screening | **41** | **39** | **19** | **17** | **101** | **108** |

These clips and recording counts refer to those containing valid explicit key boxes. A frame is unique by playback hash and frame index. Multiple cyclists in the same frame count once for the image. A track-level correction has no single annotated frame unless the reviewer also saved a box. Counts of class changes and removals must never be added to counts of labeled images.

### Location and lighting, including quarantined and diagnostic jobs

| Location | Manual / merged key boxes | Day / night boxes | Day / night frames | Class changes | Removed | Merge links | Active tire marks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Aloma Path | 5 / 2 | 2 / 5 | 1 / 4 | 0 | 4 | 3 | 14 |
| Pleasant Hill Path | 3 / 6 | 9 / 0 | 9 / 0 | 39 | 68 | 14 | 22 |
| Rinehart Path | 21 / 6 | 18 / 9 | 17 / 9 | 60 | 24 | 16 | 172 |
| West Orange Path | 11 / 1 | 1 / 11 | 1 / 11 | 20 | 36 | 9 | 57 |
| Baxter | 15 / 18 | 4 / 29 | 4 / 24 | 1 | 8 | 20 | 12 |
| Total | 55 / 33 | 34 / 54 | 32 / 48 | 120 | 140 | 62 | 277 |

No active explicit box labels were found for Carroll NBL, Colonial North, Columbia Ave, Daniels Path, Edgewater N, Lee Road N, University SW Speed, Winter Park Rd Speed or either Silver Star camera. Some have recordings awaiting processing, research-only entries or older point annotations. Zero here says nothing about cyclist presence.

### Candidate pool after the two exclusions

| Location | Day / night boxes | Day / night frames | Class changes | Deletions | Practical limitation |
|---|---:|---:|---:|---:|---|
| Aloma | 2 / 5 | 1 / 4 | 0 | 4 | Two boxes in one unfinished review |
| Pleasant Hill | 9 / 0 | 9 / 0 | 39 | 68 | Only two clips with key boxes |
| Rinehart | 8 / 6 | 8 / 6 | 43 | 16 | Group sibling clips before sampling |
| West Orange | 0 / 11 | 0 / 11 | 19 | 20 | Eight frames unavailable locally |
| Total | 19 / 22 | 18 / 21 | 101 | 108 | 29 keyed tracks, only seven with multiple keys |

The primary lighting split follows the [results page](../../cyclescope/service/location_results.py), 08:00–17:59 local time versus all other hours. I used the recording clock plus frame offset for explicit boxes and contact marks, and the clip start for track decisions. This differs from the pipeline's 21:00–06:00 short-track rule. Clock time is a proxy for illumination.

I decoded 31 of the 39 candidate frames, covering 33 boxes. Of 13 clock-night frames available locally, four had median grayscale below 40 on a 0–255 scale, six were 40–79, and three were 80–119. All 18 daytime frames were at least 80. These descriptive bins are not calibrated lighting categories. Eight night frames from two West Orange clips need retrieval and verification. Only two of the 41 boxes were under 40 pixels tall, a rough size proxy. Shadow and occlusion attributes are not consistently recorded. Their prevalence cannot be inferred from darkness, size or deletion reason.

### What counts as supervision?

| Evidence | Observed inventory | Recommended use |
|---|---|---|
| Explicit human geometry | 89 active key entries. 88 in bounds, one Rinehart box starts at −0.3 px and stays quarantined. 55 valid boxes on manual tracks and 33 on merged tracks. | Highest priority positive examples. Review extent, truncation, identity and other objects in each frame. A manual track can replace a bad track or add a missed rider. The counts do not prove 55 independent detector misses. |
| Corrected geometry | The three explicit before/after box audit entries were unchanged coordinates on a miscellaneous screen recording. The field data cannot reliably distinguish new keys from replacements. | Use the latest valid human box. Do not count inferred boxes, revisions or merge copies as additional independent labels. Preserve old geometry for error attribution. |
| Class corrections | 120 current labels differ from original pipeline labels, 114 with a matching track-level class edit. Six lack that direct audit link. | Verify track purity and label scope. A class decision can supervise a whole-track classifier. A detector box still needs frame-level geometry verification. |
| Deleted tracks | 140 removed pipeline tracks after excluding absorbed merge members. 139 have a logged deletion. 98 carried a cyclist class. | Review the reason and pixels before mining a hard negative. Duplicate IDs are association failures. Real cyclists excluded from study counts are still detector positives. **No confirmed clean background frames can be inferred from deletion alone.** |
| Identity and tracking | 62 absorbed IDs, 27 active tracks with mixed-source merged status and 5,998 saved tracker rows on keyed tracks. Candidate pool has 30 absorbed IDs and 2,946 tracker rows. | Identity links can inform association. Tracker rows are model outputs and may overlap human keys. Neither number measures independent labels. |
| Contact points | 277 active marks on cyclist tracks, 137 tracks with at least two marks. | Useful for contact estimation and timing evaluation. A tire point cannot determine a box. Keep manual times out of automatic validation and inference. |
| Review state | 358 active tracks marked opened_auto. | Viewing an object is not explicit approval. Completion of a cyclist review does not certify every object of all six detector classes. |

**Verified, fully annotated six-class training frames from the website alone: zero established.** This is a certification gap. Some frames may be complete, but the stored review schema does not demonstrate it. Standard detection training can penalize correct predictions on unlabeled objects, as studied in [Soft Sampling for Robust Object Detection](https://arxiv.org/abs/1806.06986). With this small pool, completing all visible classes on selected frames is simpler than maintaining a custom loss for partial labels.

### Other available sources

- The separate [Roboflow export](../../vision2.v1-six-class-corrected-v1.yolov8_extracted/data.yaml) has 540 text labels grouped into 270 source stems, each with two variants sharing class counts. One variant per stem yields 32 cyclist annotations on 30 stems. 280 files contain polygon-format rows. Matching image files are absent in this local export. Retrieve the exact original images, transformations and split manifest before replay. These data may already have trained v3.
- The [manual archive](../../manual/) has 402 point observations across 18 clips, nine camera names and 26 clip-local cyclist IDs. They are point cues, not independent boxes. The [older review sheet](../../data/review_sheet.csv) has 15 real, eight duplicate, six false-positive and one pedestrian verdicts. Resolve recording lineage and frame alignment before use. Do not add these to the website totals. Treat existing validation clips as evaluation assets.
- The 11 recent [targeted recovery cases](../../experiments/interval_tracking/README.md) were selected using manual times and examined for performance. Keep them as a diagnostic set. Do not promote their masks into ground truth or use their post-review accuracy to claim automatic model improvement.

## Where the errors actually arise

CycleScope already uses vision-language information. The [production adapter](../../cyclescope/service/repository.py) selects the RT-DETR v3 checkpoint and imports the final track label. The [pipeline](../../vision3/best/test_colonial/code/xclip_overlay_v19_colonial.py) combines detection, tiled inference, ByteTrack, ID stitching, X-CLIP and motion or duration rules. The website's original class is the pipeline decision, which can differ from the detector label.

I inspected the checkpoint metadata without training. The model starts from RT-DETR-L, uses 640-pixel inputs and has bus, car, cyclist, other_vehicle, person and truck classes. Its configured source was roboflow_split_v1. Checkpoint-wide metrics are not a cyclist baseline for the current cameras.

Of the 101 candidate class changes, 68 were cyclist → person, 28 cyclist → motorcycle, two cyclist → car, two bus → car and one unscored → bus. I cross-referenced the [stored model evidence and archived track summaries](../../cyclescope/service/model_evidence.py) for the 68 pedestrian corrections.

| Detector track summary | X-CLIP favored cyclist | X-CLIP did not favor cyclist | Total |
|---|---:|---:|---:|
| Person | 29 | 0 | 29 |
| Cyclist | 37 | 2 | 39 |

For 29 of 68, the detector summary already agreed with the human. The final cyclist label came downstream. Inspect the classifier, voting and override rules first. For 39 of 68, the detector summary also disagreed with the human. Verify representative frames before fine-tuning. These are selected errors with track-level scores. They do not measure recall or prove which particular rule caused the error.

Motorcycle has no dedicated detector class. Establish separate physical-object and study-count labels. Confirm the historical labeling policy before mapping motorcycles to an existing class. Otherwise reserve these cases for a separate classifier or a future taxonomy revision. Never silently treat them as empty background.

## Which learning strategy fits?

Expected effects below are hypotheses. No numerical accuracy gain is defensible before an independent trial.

| Approach | Most plausible improvement | Required supervision | Compute / complexity | Recommendation |
|---|---|---|---|---|
| Calibrate decisions after detection | Fewer pedestrian promotions and short-track false alarms. Cannot recover an absent box. | Corrected and explicitly confirmed unedited tracks, including real cyclists | Low / low | First comparison. Replay saved scores and rules, then evaluate on fresh locations. |
| Supervised RT-DETR fine-tuning | Better localization and recall for repeated misses and small riders if they are represented | Exhaustive six-class frames plus original replay data | Moderate GPU / moderate | Primary detector experiment. Start from v3 and compare limited versus broader layer updates. [RT-DETR](https://arxiv.org/abs/2304.08069) already fits the pipeline. |
| Active selection plus supervised updates | More useful labels per reviewer minute | Uncertainty, disagreement, diverse random controls and verified labels | Low to moderate / moderate | Use to choose clips and frames. Include random intervals because a completely missed object has no uncertainty score. See [consistency-based active learning](https://openaccess.thecvf.com/content/CVPR2022W/L3D-IVU/papers/Yu_Consistency-Based_Active_Learning_for_Object_Detection_CVPRW_2022_paper.pdf). |
| Existing X-CLIP features plus a small classifier | Better cyclist versus pedestrian decisions on moving tracks | Clean track labels, hard confusions, ordinary positives and negatives | Low to moderate / moderate | Compare with rule calibration before updating a full video encoder. |
| Grounding VLM or full video-language fine-tuning | Potentially better contextual handling of walking bicycles, motorcycles or trailers. Localization still needs validation. | Consistent region or clip labels, task prompts and broader examples | High / high | Try a frozen model offline as a second opinion first. A model such as [Florence-2](https://arxiv.org/abs/2311.06242) could support region tasks. No evidence yet justifies replacing RT-DETR. |
| Association and trajectory learning | Fewer fragmented tracks, ID switches and manual merges | Same-ID links, nearby distinct riders, audited detections and occlusions | Low for thresholds, higher for learned appearance / moderate | Evaluate [ByteTrack](https://arxiv.org/abs/2110.06864) and stitching separately. Test learned appearance embeddings only if failures remain. |
| Periodic continual learning with replay | Adaptation across new cameras while limiting regressions | Versioned corrections, original examples, fixed evaluation sets | Recurring moderate / high | Use reviewed batches, frozen releases and rollback. Avoid online updates after every click. |
| Reinforcement learning | No clear advantage for these direct geometry and category targets | A defensible action space, reward and feedback protocol | High / high | Defer. Boxes and class corrections already specify supervised targets. |

## Proposed implementation

1. **Freeze lineage before collecting examples.** Assign a stable source ID from archive recording, camera, absolute timestamps, input hash and frame timing. Group all clips from the same recording, including crops, re-encodes, augmentations, inferred labels and overlapping windows. Compare perceptual hashes across groups. Quarantine missing provenance. Apply the split before sampling or propagation.
2. **Capture changes automatically.** Extend the existing [track creation, keyframe and patch handlers](../../cyclescope/service/main.py), [merge and batch review](../../cyclescope/service/review.py) and undo paths. After each successful save, persist an idempotent event with revision, anonymized reviewer, time, model version, clip and source identity, track lineage, frame and PTS, before/after class and geometry, human versus generated provenance, and reason. Preserve tombstones and invalidate derived labels on edit or undo. Do not send training jobs from the editor.
3. **Ask for a reason only when ambiguous.** Offer missed object, box correction, class correction, duplicate, background, excluded by counting policy, broken identity and uncertain. Separate “viewed,” “confirmed identity,” “confirmed box” and “all classes checked in frame.” Use whole-frame review on the small subset selected for detector training.
4. **Validate candidates.** Verify decoded frame, rotation and box transform, positive area, bounds, duplicate overlap, identity, taxonomy and current revision. Compare class flags with the original detector summary and X-CLIP score. Queue conflicting geometry, partial occlusions, distant riders, shadows and unusually small boxes for a second review. Do not infer a negative from an absent label. Do not let the model accept its own errors.
5. **Propagate conservatively.** Use the existing [optical-flow helper](../../cyclescope/service/manual_tracker.py) and [interval tracker](../../cyclescope/service/interval_tracking.py) or [SAM 2](https://arxiv.org/abs/2408.00714) on short windows in training recordings only. Start from authoritative boxes in both directions. Stop at cuts, occlusion, clipping, identity swaps or disagreeing endpoints. Check forward/backward overlap, scale change, center motion and independent detector agreement. Calibrate thresholds by hiding some known training anchors and measuring reconstruction error. Keep suggestions separate, sample a few diverse frames per rider, review uncertain frames and require complete frame labels before ordinary detector training. Never count propagated neighbors as independent evaluation examples.
6. **Pilot with controls.** First measure the current detector, current final pipeline and a downstream-only calibration. Then compare v3 plus original replay and verified corrections, followed by a separate propagation trial. Hold inference and tracking settings fixed for the detector comparison. Evaluate tracker changes using identical detections. Compare the best separate changes together last. Use consistent development budgets and repeated seeds.
7. **Release only after validation.** Create an immutable training manifest and a model registry entry with code, data and configuration hashes. Evaluate a challenger in shadow mode with no effect on saved reviews. Require reduced reviewer workload without unacceptable recall, precision, identity or speed regressions. Retain the previous model for rollback. Promote only with researcher approval.

### Can the current data support this?

**Enough for a feasibility experiment, insufficient for a generalization claim.** There are 41 geometry candidates on 39 frames across four locations, 39 boxes in completed reviews. Only 33 boxes on 31 frames could be checked for local image availability. A location split, prior diagnostic exclusions and frame completion will reduce this further. The 101 class changes include 95 with matching track-level class edit logs. They are useful for error analysis but need a representative control sample of correct decisions. The 108 deletions require reason verification. No verified count of clean detector negatives is available.

For a strictly location-disjoint evaluation against the existing reserved cameras, quarantine all Pleasant Hill, Rinehart and West Orange data from that training run, including unrelated parent files. Keep Baxter diagnostic. This leaves **seven in-bounds boxes on five Aloma frames**, only five boxes from a completed review. It is not enough for the intended detector study. A separate development experiment can use grouped leave-one-location-out folds across the four candidate locations, with archive siblings excluded and no reserved jobs. Never describe that experiment as an unseen-location test against the reserved cameras.

Suggested annotation budget, not a statistical minimum:

- First complete the eligible candidate frames and review representative class changes and removals. Collect confirmed routine cases and random time windows from the same training cameras. Use new cameras such as Edgewater and others with verified lineage. Reserve separate validation and test locations before annotation selection.
- Measure learning curves at 50, 100, 200 and 400 verified, diverse training frames if available. Count independent riders, recordings and sites as well as frames. Prefer new rider encounters and camera conditions over neighboring frames. Include daylight, actual darkness, headlight glare, shadows, small riders, occlusion, groups and pedestrians. Tag visibility and lighting explicitly.
- Use an untouched new location for final validation of generalization if v3's pretraining and fine-tuning provenance cannot be cleared for proposed test sites. The existing [image-level split tool](../../vision3/training/split_dataset.py) shuffles stems, which is inadequate for this design. The [training wrapper](../../vision3/training/finetune_rtdetr.py) also evaluates a test split after training. Disable that behavior for development and keep the sealed test inaccessible. Never point it at the reserved study data.

### What success means

Use the same source recordings for paired model comparisons, disjoint from all training and tuning. Report cyclist AP50 and AP50–95, recall at fixed false positives per camera-hour, first detection latency, cyclist/person confusion, track fragmentation, IDF1 or HOTA and ID switches. Separately report missed riders added, box edits, reclassifications, false-positive removals and merges per 100 verified cyclist encounters, plus review minutes per video hour. Compare speed coverage, matched speed MAE and crossing timing to ensure downstream stability.

Use blinded, counterbalanced review assignments and a randomly sampled exhaustive reference set. Report results by camera, illumination, size and occlusion. Cluster confidence intervals by recording, report individual site outcomes and avoid treating successive frames as independent samples. The primary research question is whether targeted corrections reduce review effort at comparable cyclist recall. A model can improve box AP yet increase editing work.
