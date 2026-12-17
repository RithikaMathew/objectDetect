# CycleScope camera drafts and cyclist interaction audit

## Review workflow

Open **Road segments** from the Video library. Unmarked views show all AI suggestions together. Click a shape or its list entry, drag corners or the whole area, and use **Delete**, **Undo**, or **Add segment** as needed. **Show only this** temporarily isolates the selected shape. Save applies every listed area to matching videos, including any remaining AI suggestions. Verify the camera angle and zoom first. Existing drawings open separately. Use **View AI suggestions separately** and **Add to my segments** to bring an individual suggestion into your drawings.

The first request caches an integrity-checked [NVIDIA SegFormer B0 Cityscapes checkpoint](https://huggingface.co/nvidia/segformer-b0-finetuned-cityscapes-1024-1024) on the host. Only model files are downloaded. Frames stay local. See [NVIDIA's research use terms](https://github.com/NVlabs/SegFormer#license). No training or GPU job is required. The checkpoint is about 15 MB. The model sees a 768 × 512 image. The polygon generator uses native-size labels, terrain and color checks, connected components and simplified contours. It numbers repeated classes. Road surface may include multiple vehicle lanes. Grass requires both terrain classification and green color. Other terrain stays labeled Terrain. Path, shoulder and bike-lane labels are conditional suggestions based on facility metadata and a separated paved area at the gate. In side views with bike lane metadata, aligned white dashes and adjacent pavement can also suggest a bike lane without a timing gate. Check for parking and turn lanes. A green band between roads may be suggested as a median. These labels need human confirmation. Paint alone does not establish a legal facility designation.

SegFormer was selected for local CPU use. The [SegFormer benchmark](https://github.com/open-mmlab/mmsegmentation/tree/main/configs/segformer) and [Mask2Former model zoo](https://github.com/facebookresearch/Mask2Former/blob/main/MODEL_ZOO.md) report street-scene performance under different training and evaluation conditions. Larger Mask2Former models can improve street-scene segmentation with greater compute but still need the correct class vocabulary. [SAM 2](https://github.com/facebookresearch/sam2) could refine a clicked boundary but needs prompts or a classifier to assign facility names. None of these benchmarks establishes performance on elevated archival footage.

### Local check

Area overlap is intersection divided by union against existing manual polygons after merging same-class regions. These four non-holdout reference pictures are a small diagnostic, not an independent validation dataset. No training on the polygons. CPU first inference including model initialization took 2.8 s with weights already downloaded, subsequent images about 0.24–0.25 s in the standalone check. Server startup and downloads may take longer.

|Reference|Road|Grass|Shared-use path|
|---|---:|---:|---:|
|Aloma|45%|77%|58%|
|Baxter|91%|—|—|
|West Orange|67%|84%|50%|
|Rinehart|90%|80%|62%|

### What the interaction count means

Compact review deliberately defers interaction calculations. Pending is now shown before a fresh calculation. Open **Interactions → Screening and cyclist intervals** for frame intervals, exclusion counts and the observed, reconstructed and corrected-tracker passes. The tab count excludes dismissed pairs. Review area and decisions still apply. Advanced settings allow switching back to saved pair types. Cyclist-only mode is transient and defaults on for unconfigured image-space reviews without prior decisions. Uncheck it to see the saved scope including pedestrians. The calibrated metric branch is unchanged.

1. Ignore deleted, suppressed or unsupported classes. Require increasing video presentation timestamps. Keep corrected manual keys. Do not count coasted or display-only boxes as observations.
2. Screen vehicle positions within 10 seconds of individual cyclist timestamps, including both boundaries. The preliminary reconstruction screen allows extra context for two-second interpolation gaps and half-second continuation. Screen reconstructed samples again at 10 seconds. Retain 0.5 seconds of edge context for motion fits and adjacent PET samples. Split discontinuous runs. Switching views changes the metrics and candidate list. Shared pairs keep one review decision.
3. Check the monitored strip between extended timing lines, intersected with the optional review area. Without a gate use the chosen outline or full frame. Facility polygons do not independently define a conflict.
4. Observed TTC requires simultaneous fits at the same frame. Use at least three consecutive samples spanning 0.10 s in the previous half second. A missing frame or gap over 0.20 s breaks the run. Predict overlap within five seconds using the width and bottom 15% of each box. PET requires occupancy of a common in-zone cell within 10 seconds. A valid sequential value also needs evidence bracketing exit and entry. Simultaneous occupancy yields zero. Insufficient timing evidence can still warrant review.
5. The estimate pass uses two anchors, bridges gaps up to two seconds and permits 0.5 s continuation. The supplemental pass uses still-visible tracker boxes and manual keys for corrected cyclists, without bridging missing cyclist samples. Retain prior results by pair ID and label estimate-only additions. The image-plane results cannot establish physical collisions or calibrated risk.

### Six-video comparison

Median of three alternating replays per version, cyclist–vehicle scope, in-memory state and existing timestamps. Includes observed and estimated screening, excluding video decoding, object detection, network and page rendering. Candidate counts combine both passes once per pair before review dismissals. The comparison checks the previous observed and estimated IDs, frame anchors, TTC/PET statuses and values against the new calculations. All previously returned records were preserved in these clips. New tracker-supported pairs require visual confirmation.

|Video|Before seconds|After seconds|Before pairs|After pairs|
|---|---:|---:|---:|---:|
|0057923696|0.313|0.141|4|4|
|3e07e8f6e3|0.324|0.056|0|0|
|0366a8a1e5|0.494|0.167|2|2|
|2769948800|1.109|0.696|17|17|
|14d0230408|0.197|0.239|5|13|
|16f2efafd3|2.504|0.852|8|17|
|Sum|4.941|2.151|36|53|

Observed pass only. Skipped counts whole vehicle tracks outside the windows. Tested counts pairs after zone and time checks. A vehicle can pair with multiple cyclists. The next three columns are mutually exclusive TTC exclusion reasons among pairs that also failed PET because there was no shared area. Neither time proximity nor a zero gap establishes a near miss.

|Video|Vehicles skipped|Pairs tested|No simultaneous span|Insufficient motion|No predicted overlap|Observed candidates|
|---|---:|---:|---:|---:|---:|---:|
|0057923696|629|10|3|1|2|4|
|3e07e8f6e3|276|9|8|1|0|0|
|0366a8a1e5|428|17|13|1|2|1|
|2769948800|592|36|15|0|5|16|
|14d0230408|248|31|25|0|2|4|
|16f2efafd3|4393|100|64|23|9|4|

West Orange 3e07e8f6e3 had 286 eligible vehicles. Ten intersected the coarse time window, one missed the exact range. Of the nine evaluated, none shared a PET cell. Reconstruction supplied motion for the final pair but predicted no overlap. In Baxter 14d0230408 the extra pairs include cyclist 289 with vehicle 164 and cyclist 290 with vehicle 164. Pleasant Hill 16f2efafd3 gained cyclist 4565 with vehicle 2755 among others.

Run benchmark.py and segmentation_check.py in the repository virtual environment. The comparison loads the two original interaction modules from Git revision 125ff5040dfd5fa81c6cb5809e4b451e8c0383af in memory. No job, region or research prediction is written.
