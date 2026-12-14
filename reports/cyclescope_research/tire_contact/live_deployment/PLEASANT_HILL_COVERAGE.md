# Pleasant Hill speed coverage

The 13 reviewed videos contain 54 cyclists. The replay covers 51 development cyclists, including all 13 initially pending Missing second crossing cases. The 3 reserved riders remain outside the replay. All 51 development method bundles now report ready. At least one automatic method returned a speed for 49 development riders, and all eight returned one for 20 riders. The pending second-crossing filter now shows 27 development riders because the completed runs exposed single crossings for methods that previously had no saved result.

Operational coverage counts each method’s own original or automatic recovery. Manual-assisted results are recorded separately. The independent benchmark, frozen holdout results, and original annotations were preserved.

| Method | Before / 51 | After / 51 | Of after, automatic recovery | Additional manual-assisted candidates |
| --- | ---: | ---: | ---: | ---: |
| Current Speed | 48 | 48 | 0 | 0 |
| Manual Speed | 11 | 11 | 0 | 0 |
| Original Bounding Box | 33 | 34 | 1 | 0 |
| Track-Based Speed | 39 | 42 | 1 | 0 |
| Direction Shift | 3 | 38 | 0 | 0 |
| Ridge Regression Correction | 7 | 39 | 0 | 0 |
| Before/After Classifier (Logistic Regression) | 8 | 46 | 0 | 0 |
| Before/After Classifier (ResNet18) | 8 | 44 | 0 | 0 |
| Line-Strip Classifier (Logistic Regression) | 2 | 44 | 17 | 0 |
| YOLO11n-Pose | 0 | 35 | 7 | 0 |

## Remaining development abstentions

| Method | Main recorded reasons |
| --- | --- |
| Original Bounding Box | 11 × Only one crossing was found. · 5 × No saved crossing prediction. · 1 × Add correction boxes or use a track with at least two observed positions. |
| Track-Based Speed | 6 × Only one crossing was found. · 2 × No saved crossing prediction. · 1 × Add correction boxes or use a track with at least two observed positions. |
| Direction Shift | 13 × No usable direction-shift crossing on every line after track and detector support checks. |
| Ridge Regression Correction | 10 × No compatible direction-shift prior and rider crop on every line. · 2 × Direction Shift used RT-DETR redetection. The current ridge model requires the original geometric prior. |
| Before/After Classifier (Logistic Regression) | 5 × The classifier did not return a supported before/after transition on every line. |
| Before/After Classifier (ResNet18) | 7 × The classifier did not return a supported before/after transition on every line. |
| Line-Strip Classifier (Logistic Regression) | 7 × The classifier did not return a supported before/after transition on every line. |
| YOLO11n-Pose | 16 × The pose model did not return a usable tire-contact crossing on every line. |

## Originally pending second-crossing cases

| Video and cyclist | Automatic methods with speed before → after | New automatic methods | Manual-assisted methods | Methods still missing a speed |
| --- | ---: | --- | --- | --- |
| [`16f2efafd3` · #12](http://localhost:5173/#/job/16f2efafd3?rider=12) | 1 → 6 | Direction Shift, Before/After Classifier (Logistic Regression), Before/After Classifier (ResNet18), Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box, Ridge Regression Correction |
| [`3b65fdaa22` · #1](http://localhost:5173/#/job/3b65fdaa22?rider=1) | 4 → 5 | YOLO11n-Pose | None | Original Bounding Box, Before/After Classifier (Logistic Regression), Line-Strip Classifier (Logistic Regression) |
| [`54b848d73d` · #23](http://localhost:5173/#/job/54b848d73d?rider=23) | 1 → 7 | Direction Shift, Ridge Regression Correction, Before/After Classifier (Logistic Regression), Before/After Classifier (ResNet18), Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box |
| [`54b848d73d` · #26](http://localhost:5173/#/job/54b848d73d?rider=26) | 3 → 4 | YOLO11n-Pose | None | Original Bounding Box, Track-Based Speed, Direction Shift, Ridge Regression Correction |
| [`54b848d73d` · #27](http://localhost:5173/#/job/54b848d73d?rider=27) | 1 → 5 | Before/After Classifier (Logistic Regression), Before/After Classifier (ResNet18), Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box, Direction Shift, Ridge Regression Correction |
| [`85aedb7b01` · #19](http://localhost:5173/#/job/85aedb7b01?rider=19) | 4 → 8 | Original Bounding Box, Track-Based Speed, Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | None |
| [`f3c566b1c6` · #33](http://localhost:5173/#/job/f3c566b1c6?rider=33) | 3 → 4 | Line-Strip Classifier (Logistic Regression) | None | Original Bounding Box, Track-Based Speed, Direction Shift, YOLO11n-Pose |
| [`fb2a07a08f` · #3](http://localhost:5173/#/job/fb2a07a08f?rider=3) | 4 → 5 | YOLO11n-Pose | None | Original Bounding Box, Track-Based Speed, Direction Shift |
| [`fb2a07a08f` · #18](http://localhost:5173/#/job/fb2a07a08f?rider=18) | 2 → 4 | Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box, Track-Based Speed, Direction Shift, Ridge Regression Correction |
| [`fb2a07a08f` · #20](http://localhost:5173/#/job/fb2a07a08f?rider=20) | 1 → 6 | Direction Shift, Before/After Classifier (Logistic Regression), Before/After Classifier (ResNet18), Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box, Ridge Regression Correction |
| [`fb2a07a08f` · #21](http://localhost:5173/#/job/fb2a07a08f?rider=21) | 3 → 5 | Track-Based Speed, Line-Strip Classifier (Logistic Regression) | None | Original Bounding Box, Direction Shift, YOLO11n-Pose |
| [`fb2a07a08f` · #43](http://localhost:5173/#/job/fb2a07a08f?rider=43) | 5 → 5 | None | None | Track-Based Speed, Line-Strip Classifier (Logistic Regression), YOLO11n-Pose |
| [`fb2a07a08f` · #71](http://localhost:5173/#/job/fb2a07a08f?rider=71) | 2 → 7 | Track-Based Speed, Direction Shift, Before/After Classifier (ResNet18), Line-Strip Classifier (Logistic Regression), YOLO11n-Pose | None | Original Bounding Box |

## Riders still missing Current Speed

| Rider | Saved evidence |
| --- | --- |
| [Pleasant Hill · 2019-11-12 08:00:00 · 6 study cyclists · #45](http://localhost:5173/#/job/16f2efafd3?rider=45) | Line 2 is marked at frame 103191. Review Line 1 for the remaining crossing. Available for review: Before/After Classifier (ResNet18) 7.41 mph. |
| [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · #17](http://localhost:5173/#/job/54b848d73d?rider=17) | Line 1 falls between frames 55081 and 55092, with missing observed frames in between. The displayed box may be predicted or interpolated. Both observed anchor positions are below the painted stripe. A line-extension intersection alone cannot establish a measured gate passage. |
| [Pleasant Hill · 2019-11-12 09:00:00 · 10 study cyclists · #11](http://localhost:5173/#/job/fb2a07a08f?rider=11) | Line 2 is marked at frame 9727. Review Line 1 for the remaining crossing. Available for review: Before/After Classifier (Logistic Regression) 12.02 mph. |

The batch reread the existing short video windows with shared box and trajectory evidence. Original Bounding Box still requires a pair of adjacent detector observations. Line-Strip and the rider-crop classifiers require supported before/after transitions. Pose requires its own usable keypoint evidence. The Ridge recovery keeps the compatible Direction Shift prior requirement because the earlier video-grouped redetected-prior refit increased crossing MAE. A missing estimate after replay retains its abstention and each reported estimate comes from the corresponding method.

## Reproduction

From the repository root, run the development-only batch with the existing inference environment. The batch reuses compatible sidecars and otherwise regenerates them from the saved video evidence.

```bash
cyclescope/.venv/bin/python reports/cyclescope_research/tire_contact/live_deployment/batch_guided_review.py --all-development --locations "Pleasant Hill Path"
```
