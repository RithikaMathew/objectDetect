# Proposed automatic processing for Edgewater

Keep the original outputs immutable. On each new recording run the original processing once, preserve the pre-tracking filtered detections and fork an independent recovery pass. Read only automatic evidence. The current interval preview can rely on manual anchors. Calling it unchanged would not meet this requirement.

1. Use non-coasted ByteTrack observations to group evidence before final count filtering. Inspect both ends of every track, holes, abrupt scale changes, border clipping, motion inconsistent with a frozen box, and unassigned detections including singletons. Keep plausible person detections for cyclist reassessment. Do not require either timing line.
2. Rank seeds by detector support, visible size, isolation and agreement with adjacent motion. A late clear view can anchor earlier frames. Run SAM 2.1 separately in increasing and decreasing frame order from good anchors. For gaps use both bounding detections, compare masks and optical flow in the middle, and keep both hypotheses if they conflict. At open ends continue in overlapping chunks while evidence supports the same rider. Stop at a visible exit or loss of support, not simply at the first detector frame. Never invent offscreen boxes.
3. Use sparse crop re-detection on disagreement or loss, then re-anchor only with consistent appearance, scale, motion and temporal order. Check reverse propagation back to the seed. Match proposals jointly across competing IDs, suppress overlapping duplicates and keep distinct riders separate at occlusions. Route ambiguous joins, weak singletons, static drift and conflicting masks to review. These checks need calibration on development data. Agreement between models on the same pixels is not independent ground truth.
4. Save frame, source, parent ID, direction, seed, support and review status separately. Never let a proposal replace a human key. Recalculate downstream methods on a separate copy. A rider with no valid seed needs a new search, such as tiled detection or person reclassification. Propagation alone cannot discover that rider.
5. Compare the same consecutive Edgewater recordings under baseline, recovery alone, classifier alone and both. Freeze rules before evaluation. Include empty intervals, all original classes and missed riders. Use blinded review with counterbalanced assignment to avoid learning the clip twice. Measure manually added boxes and minutes per video hour, cyclist recall, pedestrian false positives, duplicate and switch rates, entry/exit error, complete speeds and speed MAE. Cluster uncertainty by recording. A classifier that drops real cyclists can make workload look artificially low.

## Which model addresses which error?

|Approach|Role and evidence|
|---|---|
|X-CLIP|Existing video-language encoder compares temporal crops to text prompts. It needs a candidate track.|
|Frozen embedding probe|Learns the cyclist/person boundary from review labels. The pilot supports testing it for triage. It cannot locate a missing object.|
|X-CLIP tuning|Updating the encoder or adding trainable adapters would change its representation. Defer until a larger diverse labeled set shows systematic errors on unseen sites.|
|Larger contextual vision-language model|Could review difficult scenes such as a pedestrian pushing a bicycle. Test on the same held-out errors and ordinary controls with a fixed label definition, abstention, time and cost accounting. No incremental benefit has been measured.|
|SAM 2.1, flow and tracking|Extend localized objects through time. They can faithfully propagate an incorrect seed as well.|
|RT-DETR fine-tuning|Targets detection and localization including zero-seed misses. Consider only after verifying systematic misses and assembling complete frame labels including negatives.|

Prioritize reliable automatic tracking and prospective evaluation of the frozen probe. Test a larger contextual model only if the residual classification errors justify it. These experiments do not establish that a larger model or backbone fine-tuning would help.
