# CycleScope correction pilot

**Recommendation.** Keep RT-DETR and X-CLIP frozen. Use agreement between two lightweight classifiers to prioritize likely pedestrian errors. Use SAM 2 to suggest nearby boxes for review. The current evidence is sufficient for an annotation pilot and insufficient for automatic relabeling or detector training.

[Open the offline review preview](preview.html) · [Classification by site](../../experiments/correction_pilot/classification.csv) · [Classification by lighting](../../experiments/correction_pilot/lighting.csv) · [Annotation coverage](../../experiments/correction_pilot/coverage.csv)

## How to review

Open preview.html in a browser. The file includes its images and needs no server. Start with Screened. Compare the human box on the left with the new proposal on the right. Click either frame to enlarge it. Hide both overlays to see the original image. Show Other objects to inspect possible omissions in the candidate frame. The other-object overlay can include overlapping proposals for the same object.

Confirm identity and extent before approving a box. Whole-frame approval requires a separate completeness check and is disabled when another saved track or detector proposal needs review. A removal is not proof of a negative frame. Relabels and removals can be flagged or rejected, but cannot become training boxes directly. Decisions are browser-local. Export JSON before moving the file, changing browsers or clearing storage. The export is a decision log only. No approval writes to CycleScope, starts training or changes a model. The preview is a frozen snapshot, so reconcile later edits before any dataset export.

## 1. What the classification experiment measures

I excluded the 31 reserved IDs and 35 additional clips with shared parent recordings, and kept Baxter out of the experiment. Every learned head was fitted on other locations, then evaluated on the omitted site. The script checks that parent recording names never cross each fold. No full model was updated. The fitted probe coefficients were discarded after scoring.

The selected sample contains 73 pipeline cyclists supported by human marks or manual boxes and 68 tracks corrected from cyclist to pedestrian. All 141 originally received the cyclist label. Thus this is a **second-stage review of predicted cyclists**. It cannot measure detection recall, missed cyclists, background rejection, all pedestrian accuracy or performance on a natural class distribution. The pipeline and X-CLIP columns below use saved outputs. The detector column uses the original track-level detector vote. This is not an isolated detector rerun.

### Archived track scores, 141 tracks

| Method | Pedestrians correctly identified / 68 | Cyclists retained / 73 | Accuracy |
|---|---:|---:|---:|
| Current pipeline | 0 | 73 | 51.8% |
| Detector vote alone | 29 | 73 | 72.3% |
| X-CLIP alone | 2 | 73 | 53.2% |
| Require both to vote cyclist | 31 | 73 | 73.8% |
| Confidence fusion | 20 | 73 | 66.0% |
| Calibrated score head | 61 | 69 | 92.2% |

The score head corrected all 29 detector-person / X-CLIP-cyclist disagreements. It also lost four true cyclists at Rinehart. A simple disagreement flag can surface the original 29 without a learned model. There is no basis here to infer that all such flags in future footage will be errors.

Confidence fusion averages the archived X-CLIP bicycle score and a detector vote centered on 0.5, shifted by half the signed mean detector confidence. The mean detector confidence is not a calibrated class probability. The score head is an L2-regularized logistic regression on the vote, confidence and archived weighted X-CLIP bicycle score. Features are standardized within each training fold. All probes use class-balanced weights and a 0.5 decision threshold unless otherwise stated. Calibration here refers to a supervised decision rule. Scores are not validated probabilities of correctness.

### Matched prompt and feature comparison, 131 tracks

All 73 positive tracks and 58 corrected pedestrians had usable local footage for the matched test. Each prompt set saw the same eight frames sampled from up to 30 central track observations, with 60% padding. I used cached Microsoft X-CLIP base patch32 weights in inference mode. The archived score aggregates multiple windows. Compare prompt changes against the new default-window row to isolate prompt wording. [Prompt texts](../../experiments/correction_pilot/prompts.json)

| Method | Pedestrians identified / 58 | Cyclists retained / 73 | Accuracy |
|---|---:|---:|---:|
| Current pipeline | 0 | 73 | 55.7% |
| Detector vote | 28 | 73 | 77.1% |
| Archived X-CLIP | 1 | 73 | 56.5% |
| Confidence fusion | 19 | 73 | 70.2% |
| Both vote cyclist | 29 | 73 | 77.9% |
| Default prompts, one window | 16 | 67 | 63.4% |
| Riding versus walking or jogging | 53 | 59 | 85.5% |
| Surveillance and overhead prompts | 38 | 64 | 77.9% |
| Score head | 51 | 69 | 91.6% |
| Frozen 512-dimensional embedding + linear head | 56 | 69 | **95.4%** |
| Scores plus three prompt outputs | 53 | 66 | 90.8% |
| Exploratory conservative review rule | 14 | 73 | 66.4% |

The action prompts gain 37 correct pedestrian classifications relative to the default window but lose eight additional cyclists. The embedding head missed four Pleasant Hill cyclists including the previously studied #26 in 54b848d73d. The score head missed four different cyclists at Rinehart. In an exploratory screen, requiring both heads to assign a cyclist score below 0.20 flagged 14 corrected pedestrians and no known cyclists. Twelve flags came from Pleasant Hill. This threshold was explored on these data. Do not treat zero observed mistakes as a safety guarantee.

| Omitted location | Cyclists / pedestrians | Score head retained / identified | Embedding head retained / identified |
|---|---:|---:|---:|
| Aloma | 3 / 0 | 3 / 0 | 3 / 0 |
| Pleasant Hill | 10 / 31 | 10 / 28 | 6 / 31 |
| Rinehart | 43 / 26 | 39 / 22 | 43 / 24 |
| West Orange | 17 / 1 | 17 / 1 | 17 / 1 |

The last two columns use the 131-track comparison. The camera distribution is highly uneven. These are exploratory out-of-location predictions, not a fresh final test. With only 131 tracks for a 512-dimensional representation, full X-CLIP fine-tuning has no demonstrated incremental benefit. Collect independent cameras and ordinary randomly sampled tracks, especially genuine pedestrians and cyclists rejected by the pipeline, before considering it. Neither classifier should change production labels yet.

### Lighting and review risk

| Matched tracks | Cyclists / pedestrians | Score head retained / identified | Embedding head retained / identified |
|---|---:|---:|---:|
| Day | 55 / 52 | 55 / 46 | 51 / 50 |
| Night | 18 / 6 | 14 / 5 | 18 / 6 |

The four cyclist errors for the score head occurred at night. The embedding head's four cyclist errors were in daylight. Night results cover only 24 tracks, including six pedestrians, and are confounded with location. Keep both heads in review-only mode. For the first shadow-mode comparison, flag disagreements between heads separately and measure the time reviewers spend resolving them.

## 2. SAM 2 propagation

There were 41 in-bounds candidate boxes on 39 frames after exclusions. Eight West Orange frames were unavailable locally. The accessible input was 33 manual boxes on 31 frames across 27 track identities. For each anchor I ran SAM 2.1 Tiny at 512 pixels in both directions on four-frame steps out to 12 frames, about 0.4 seconds in either direction. Manual anchors have precedence. This generated 198 attempted neighboring positions.

| First reason for exclusion or retention | Count |
|---|---:|
| No mask | 14 |
| Optical flow unavailable or box IoU below 0.60 | 83 |
| Reverse propagation IoU below 0.60 | 29 |
| Potential identity overlap with another saved object | 5 |
| Redundant neighboring view | 46 |
| **Screened proposals** | **21** |

I checked for boundary clipping, box area outside 60–160% of the seed and overlap above 0.25 IoU with another saved object. I ranked by the weaker of flow and return agreement, kept at most one example per direction per identity, and removed views within six frames or with IoU above 0.55 within 15 frames of a retained view or manual key. The 21 proposals had median flow IoU 0.743 and median return IoU 0.697. Both checks can agree on the wrong object. No confidence score certifies identity.

I also hid the opposite manual endpoint on six multi-key tracks, propagated forward and backward and compared against the hidden boxes. Over 12 dependent trials at gaps of 10–40 frames, mean IoU was 0.648, median 0.694, with 10 at least 0.50, seven at least 0.60 and one at least 0.75. This small test includes longer gaps than the preview and does not estimate precision on the 21 selected boxes. [Hidden endpoint results](../../experiments/correction_pilot/hidden_keys.csv)

### Candidate pool

| Location | Human boxes | New boxes | Unique frames after | Day / night frames | Unique track IDs |
|---|---:|---:|---:|---:|---:|
| Aloma Path | 7 | 7 | 10 | 2 / 8 | 7 |
| Pleasant Hill Path | 9 | 4 | 13 | 13 / 0 | 6 |
| Rinehart Path | 14 | 8 | 22 | 14 / 8 | 11 |
| West Orange Path | 3 | 2 | 5 | 0 / 5 | 3 |
| **Total** | **33** | **21** | **50** | **29 / 21** | **27** |

The added 19 unique frames cover 19 existing identities across 13 clips. The pooled set covers 17 clips. Frame count grows 61%, but there are no new independent riders. Track IDs are unique within recording, not confirmed unique people across dates. If the entire three reserved camera locations are excluded from future training, only the 10 Aloma frames remain in this pool.

Clock day is 08:00–17:59. Of 54 pooled boxes, 15 lie in frames with median grayscale below 60, two are under 40 pixels tall and one has a nearby overlapping track. The new boxes include six in dark frames, no small targets and no overlap flags. The thumbnails include glare, long shadows and riders close together. Shadow and occlusion labels are not exhaustive. Screening has a bias toward easier geometry. More difficult examples are still needed.

### Completeness and other training sources

A frozen RT-DETR v3 pass at confidence 0.35 found possible additional objects on 34 of 50 pooled frames. With other saved tracks also considered, 37 frames have warnings. **Only 13 frames have no automatic completeness warning**, including five new frames. All require human verification. No complete training frames are certified by this experiment. The other 37 may still provide useful target crops or become complete after labeling the remaining objects.

The preview also includes representative frames from 77 of 101 class corrections and 103 of 108 removed tracks. The relabels include 58 pedestrians, 14 motorcycles, four cars and one bus. The 103 removals include 61 cyclist, 39 person and three car pipeline tracks. The 180 review examples are not added to the positive-box count. Review whether the middle box fits the correct individual. Motorcycle is outside the current six-class detector taxonomy. A removed track might indicate background, duplication, exclusion by counting rules or a real object. Only verified background or correctly relabeled examples should be used as negatives.

## 3. Next study

1. Use the 29 detector/X-CLIP disagreements and the conservative flags for review prioritization. Keep the original label until confirmed. Measure overlap between queues before counting savings.
2. Review the 21 proposed boxes, beginning with the five unflagged new frames. Record identity and geometry separately. Complete missing classes on selected frames. Keep a random sample of filtered-out cases to audit selection bias.
3. Lock site and parent-recording groups before further annotation. Keep frames, propagation, crops, re-encodes and all track members together. Exclude prior diagnostic footage from final testing. Retain the original reserved manifest and Baxter isolation.
4. Test a frozen rule and both heads on fresh, representative recordings. Compare reviewer minutes, edits per 100 verified encounters, missed riders, false positives per camera-hour, fragmentation, ID switches, speed coverage and matched speed MAE. Stratify by illumination and site. Cluster intervals by source recording. No reduction in real review time or downstream errors was measured here.
5. Consider detector training only after full-frame certification, class mapping, separate evaluation data and a replay set are available. No production model was altered or detector training initiated.

## Reproduction

[Experiment files](../../experiments/correction_pilot/) contain the inventory, frozen-model scores and proposal evidence. Run inventory, prompts and classify for classification. Run propagate, verify and anchor_test with the SAM 2.1 Tiny checkpoint path and device, then examples, candidates, completeness and build for the preview. Use a separate working copy for new experiments. The preview is self-contained. Source footage and pretrained weights are external dependencies for rerunning inference.
