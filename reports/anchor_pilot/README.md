# Can automatic anchors reduce manual drawing?

**Yes for candidate generation. Actual labor savings remain unmeasured.** Across 17 selected clips, 27 track IDs and 31 distinct video frames, the detector alone matched four of 33 manual boxes. Bidirectional optical flow added candidates for 26 of the 29 misses (89.7%). A simple duplicate filter reduced total coverage from 30 to 26. Requiring agreement with another propagation source retained just five additional matches beyond the original four. These alternatives were scored separately. None is a validated automatic acceptance rule.

[Classifier training and provenance](classification.md) · [Tracking protocol](methods.md) · [Proposed Edgewater pipeline and model choices](design.md) · [Every manual key](keys.csv) · [Every SAM seed](seeds.csv)

## Same-frame candidate coverage

Every column after the raw detector includes its original cyclist proposals. Forward and reverse use optical flow. The last column requires flow corroboration for additions. Matching is one-to-one at IoU ≥ 0.5.

|Site|Manual|Raw|Forward|Reverse|Either|After duplicate filter|Agreement|
|---|---:|---:|---:|---:|---:|---:|---:|
|Aloma|7|0|2|5|6|6|0|
|Pleasant Hill|9|1|3|7|8|6|2|
|Rinehart|14|2|7|11|13|11|4|
|West Orange|3|1|1|3|3|3|3|
|Total|33|4|13|26|30|26|9|

The archived non-coasted tracker alone matched one key. Adding person detections did not increase raw coverage. Reverse search added 17 matches beyond forward alone. Across whole clips the search produced 76,528 backward and 39,734 forward proposals without a matching raw cyclist at the target frame, counting competing hypotheses separately. Of these, 3,571 forward proposals also agreed with a backward proposal for the same ID. A large search pool increases accidental matches. Without dense identity labels these counts cannot establish precision or imply that 30 edits can be removed. Reviewing every proposal could increase workload.

## Single-anchor SAM 2.1 and targeted detection

SAM used one automatic seed per clip and no later prompts. Together with raw detections it covered eight keys, including four additional matches also covered by flow. This smaller seed budget prevents a fair ranking against all-anchor flow. On sampled frames with original non-coasted same-ID references, SAM agreed backward on 137/143 and forward on 78/93. Those comparisons measure consistency where tracking already worked. Crop re-detection corroborated just 3/72 checks and added zero confirmations beyond the archived detections. This crop configuration would be a poor mandatory gate.

* West Orange 5f6b60084e had a single detection at frame 2727 with score 0.291. Both flow and SAM plus interpolation matched the human box 31 frames earlier at 2696. That is an example of recovery before first detection.
* Rinehart 899c257896 had a single detection at 12539 with score 0.276, 10,583 frames from the missed key at 23122. It provides no defensible local anchor for that correction.
* The other misses were Aloma d19e51d02c at 57012 (one of two simultaneous boxes matched) and Pleasant Hill fb2a07a08f at 55697 (track 71). Nearby detections do not prove the same rider was detected. The second key of track 71 at 55737 already had a raw match.

## Deployment status

This is an isolated local experiment. No production classifier, tracking pipeline, website data, saved results, manual annotations or model weights were changed for Pleasant Hill, Rinehart, West Orange or Baxter. No new run used Baxter or the reserved test footage. The local production code has no reference to either pilot. This verifies the local integration boundary and this run's writes, without certifying unrelated remote activity. The proposed full entry-to-exit system remains unvalidated. Preserve the original pipeline and test independently on future Edgewater videos before deployment.
