# What the 95.4% measures

**The task was to reclassify selected tracks already labeled cyclist.** It was never a test of finding every cyclist in unseen video. The 39.7 percentage point improvement came from 56 corrected pedestrian decisions minus four lost cyclist decisions, a net 52 additional correct classifications on 131 tracks. The four losses all occurred at Pleasant Hill. This is an argument for a review queue before any automatic removal.

## How the reference labels were constructed

[Inventory code](../../experiments/correction_pilot/inventory.py) restricts the pool to ready, non-research-only jobs at four development sites, normally review-complete with an exception for job 9a9d80f650. Merged-away and suppressed records are skipped. Eligibility includes corrections, marked cyclists, keyed records and explicit confirmations. The classification analysis then removes deletions, other classes and tracks without archived X-CLIP evidence. Archived detector and X-CLIP fields use the first evidence member. Of 141 eligible records, 131 had cached usable video features. The ten lost were all pedestrians. Baxter, Edgewater, the reserved 31 clips and same-recording siblings were outside this analysis.

For those 131 the target is the current human-reviewed class. All 58 negatives had changed from cyclist to person. All 73 positives retained cyclist with supporting evidence. Of those, 65 had at least two contact entries and no manual box key, and eight had manual keys, possibly also contacts. The labels are operational review evidence, with no independent second adjudication. No contact times enter the classifier. Track geometry used to crop images comes from saved tracks, so human involvement in the input geometry cannot be ruled out.

## Original decisions and alternatives

The 51 matched job archives share pipeline digest prefix c1ee1749 and detector digest prefix eeaf2553. The [original implementation](../../vision3/best/test_colonial/code/xclip_overlay_v19_colonial.py) uses filtered and tiled RT-DETR detections, ByteTrack association and X-CLIP classification on temporal crops. It chooses the larger box-height-weighted mean class score. With at least 20 detector observations a cyclist vote below 15% can veto an X-CLIP cyclist. The lateral speed rule for tracks spanning at least 1.5 s can change cyclist to pedestrian below 0.8 body heights/s with under 50% cyclist votes, or the reverse above 2.0 with at least 50%. Static, duration and nighttime short-track rules also affect counting. The baseline reads the saved original class, not a fresh inference or a claim about the decisive rule on every record. Selecting only original cyclists guarantees perfect positive retention and zero negative specificity in this subset.

|Decision on identical records|Cyclists retained /73|Pedestrians identified /58|Correct|
|---|---:|---:|---:|
|Original combined pipeline|73|0|55.7%|
|Detector track vote|73|28|77.1%|
|Archived X-CLIP score|73|1|56.5%|
|Logistic model on detector vote, mean confidence and X-CLIP score|69|51|91.6%|
|Logistic model on frozen video embedding|69|56|95.4%|

## Exact fit and replay

[Feature extraction](../../experiments/correction_pilot/prompts.py) runs cached Microsoft X-CLIP base patch32 in evaluation and inference mode on the local Mac GPU via MPS. It takes up to 30 central box observations, samples eight evenly spaced indices with rounding and skips spans above 120 frames or incomplete crops. Each RGB crop uses a centered square of side max(48 px, 1.6 × larger box dimension), clipped to the image and bicubically resized to 224 square. The processor also handles three four-prompt groups. Their scores were separate comparisons.

The [probe](../../experiments/correction_pilot/classify.py) takes only the cached unit-length 512-element video embedding, without feature standardization. A single affine layer and sigmoid estimate cyclist probability, with person as the alternative. Each fold fits 512 coefficients and one intercept. No prompts, detector scores, motion, contact times or location variables are concatenated. No hidden layer, boosting, LoRA or backbone updates were used.

For logit z = wᵀx + b and cyclist target y = 1, sum log(1 + exp(z)) − yz over training cases weighted by N/(2 × class count), then add 0.5 × ‖w‖². The intercept is unpenalized. NumPy float64 and SciPy L-BFGS-B use zeros initially, analytic gradients, full training batches and default optimizer settings with convergence checked. Scores ≥ 0.5 predict cyclist. The implementation fixes the penalty and threshold without a separate tuning split. Comparing multiple alternatives on these folds can still bias the winning estimate.

[Replay](../../experiments/anchor_pilot/replay.py) reproduced every probability exactly. The Apple M3 Pro CPU took a median 5.19 ms for all four fits and predictions over 20 timed repetitions after warmup using cached features. This excludes decoding, GPU extraction and file loading. The original elapsed time was not logged. The pilot saved scores and discarded each fitted head. There is no deployed head.

## Leave one location out

Counts are cyclists / pedestrians. Each row excludes the named site completely and trains on the other three. Validation count is zero throughout. There is no separate final test here.

|Omitted site|Train|Omitted|Correct by class|Accuracy|Clips / parent files|
|---|---:|---:|---:|---:|---:|
|Aloma|70 / 58|3 / 0|3 / 0|100%|1 / 1|
|Pleasant Hill|63 / 27|10 / 31|6 / 31|90.2%|7 / 7|
|Rinehart|30 / 32|43 / 26|43 / 24|97.1%|29 / 14|
|West Orange|56 / 57|17 / 1|17 / 1|100%|14 / 10|

Each prediction is out of sample for that fitted head. The source filename assertion prevents clips of the same named recording from straddling train and evaluation within a fold. Tracks reappear in training for other folds. Different filenames containing duplicate footage, repeated real-world riders and overlap with earlier detector training cannot be excluded. Results are pooled by track, with cases clustered within recordings. Three positives at Aloma cannot establish pedestrian specificity. A prospective consecutive-video evaluation is still needed.

## Detector provenance

The default local checkpoint is vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt. Its [SHA-256 and training arguments](../../experiments/anchor_pilot/replay.txt) match the detector identity in the archived jobs. The checkpoint records a prior fine-tune starting from rtdetr-l.pt on dataset_frames/roboflow_split_v1/data.yaml for bus, car, cyclist, other vehicle, person and truck, configured for 100 epochs, batch 8 and image size 640. This does not certify the actual stopping epoch, exact image membership or upstream pretraining corpus. The recent pilots used inference only for this detector.
