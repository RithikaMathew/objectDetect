# Pending second-crossing review audit

The audit covers all pending riders in the Missing second crossing filter across the three reviewed locations at the start of the audit. Before and after use the same riders, including those whose cache was completed during the audit. A saved speed means a method returned two usable times and a gate speed. It does not certify accuracy or the identity of a visually ambiguous candidate.

| Site | Riders inspected | At least one automatic speed | All eight automatic speeds | Reserved holdout records set aside |
| --- | ---: | ---: | ---: | ---: |
| Pleasant Hill Path | 19 | 19 | 0 | 1 |
| Rinehart Path | 100 | 96 | 0 | 19 |
| West Orange Path | 41 | 40 | 0 | 4 |

| Automatic method | Speeds before retry | Speeds now | Missing speeds | Main recorded reasons for missing speeds |
| --- | ---: | ---: | ---: | --- |
| Original Bounding Box | 54 | 54 | 106 | Saved path did not bracket line (65); Gap between valid anchors (15); Insufficient box support or gate timing (15); Ambiguous crossings (11) |
| Track-Based Speed | 46 | 46 | 114 | Saved path did not bracket line (83); Insufficient box support or gate timing (14); Ambiguous crossings (12); Gap between valid anchors (5) |
| Direction Shift | 68 | 70 | 90 | Direction-shift crossing unavailable (90) |
| Ridge Regression Correction | 91 | 93 | 67 | Incompatible or unavailable prior/crop (67) |
| Before/After Classifier (Logistic Regression) | 126 | 137 | 23 | No usable classifier transition (23) |
| Before/After Classifier (ResNet18) | 127 | 139 | 21 | No usable classifier transition (21) |
| Line-Strip Classifier (Logistic Regression) | 55 | 60 | 100 | No usable classifier transition (100) |
| YOLO11n-Pose | 76 | 87 | 73 | No usable pose crossing (73) |

The manual mark status and current review decisions were not changed. Methods use different crossing evidence. A valid estimate from one method can identify a window worth inspecting, but does not establish that another method has its required raw boxes, probabilities, or pose points.

## Pleasant Hill Path

### [Pleasant Hill · 2019-11-12 01:00:00 · 1 study cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/3b65fdaa22?rider=1)

- Automatic speeds · Track-Based Speed 1.74 mph, Direction Shift 1.77 mph, Ridge Regression Correction 1.76 mph, Before/After Classifier (ResNet18) 1.86 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Before/After Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 21:00:00 · 1 study cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/3ee3c416cb?rider=1)

- Automatic speeds · Original Bounding Box 12.05 mph, Track-Based Speed 12.05 mph, Direction Shift 12.17 mph, Ridge Regression Correction 12.75 mph, Before/After Classifier (Logistic Regression) 13.20 mph, Before/After Classifier (ResNet18) 12.82 mph, YOLO11n-Pose 12.22 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=4)

- Automatic speeds · Original Bounding Box 12.57 mph, Track-Based Speed 12.57 mph, Direction Shift 12.57 mph, Ridge Regression Correction 13.69 mph, Before/After Classifier (Logistic Regression) 13.97 mph, Line-Strip Classifier (Logistic Regression) 13.72 mph, YOLO11n-Pose 13.38 mph.
- Saved manual crossing marks · 0/2.
- Before/After Classifier (ResNet18) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #13](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=13)

- Automatic speeds · Track-Based Speed 7.27 mph, Before/After Classifier (Logistic Regression) 7.72 mph, Line-Strip Classifier (Logistic Regression) 7.34 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (0/2) — Line 1: The crossing falls in a detection gap. Use Track-Based Speed.; Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #21](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=21)

- Automatic speeds · Original Bounding Box 4.74 mph, Track-Based Speed 4.74 mph, Direction Shift 4.90 mph, Ridge Regression Correction 4.99 mph, Before/After Classifier (Logistic Regression) 5.27 mph, Before/After Classifier (ResNet18) 4.51 mph, YOLO11n-Pose 5.12 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #23](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=23)

- Automatic speeds · Track-Based Speed 8.94 mph, Direction Shift 8.99 mph, Ridge Regression Correction 9.41 mph, Before/After Classifier (Logistic Regression) 9.88 mph, Before/After Classifier (ResNet18) 9.17 mph, Line-Strip Classifier (Logistic Regression) 9.93 mph, YOLO11n-Pose 9.98 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #26](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=26)

- Automatic speeds · Before/After Classifier (Logistic Regression) 6.83 mph, Before/After Classifier (ResNet18) 6.52 mph, Line-Strip Classifier (Logistic Regression) 6.87 mph, YOLO11n-Pose 6.32 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #27](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=27)

- Automatic speeds · Track-Based Speed 6.87 mph, Before/After Classifier (Logistic Regression) 7.48 mph, Line-Strip Classifier (Logistic Regression) 6.88 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 1: The crossing falls in a detection gap. Use Track-Based Speed.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (0/2) — Line 1: No compatible direction-shift prior and rider crop on every line.; Line 2: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #31](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=31)

- Automatic speeds · Original Bounding Box 7.55 mph, Track-Based Speed 7.55 mph, Before/After Classifier (Logistic Regression) 8.55 mph, Before/After Classifier (ResNet18) 9.35 mph, Line-Strip Classifier (Logistic Regression) 7.79 mph, YOLO11n-Pose 7.77 mph.
- Saved manual crossing marks · 0/2.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #32](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=32)

- Automatic speeds · Original Bounding Box 9.75 mph, Track-Based Speed 9.75 mph, Direction Shift 9.70 mph, Ridge Regression Correction 9.80 mph, Before/After Classifier (Logistic Regression) 10.29 mph.
- Saved manual crossing marks · 0/2.
- Before/After Classifier (ResNet18) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #35](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=35)

- Automatic speeds · Original Bounding Box 8.57 mph, Track-Based Speed 8.57 mph, Direction Shift 9.12 mph, Ridge Regression Correction 9.55 mph, Before/After Classifier (Logistic Regression) 9.79 mph, Line-Strip Classifier (Logistic Regression) 9.21 mph, YOLO11n-Pose 9.26 mph.
- Saved manual crossing marks · 0/2.
- Before/After Classifier (ResNet18) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Pleasant Hill · 2019-11-12 16:00:00 · 15 study cyclists · cyclist #45](https://cyclescope-review.tail130b41.ts.net/#/job/54b848d73d?rider=45)

- Automatic speeds · Original Bounding Box 3.31 mph, Track-Based Speed 3.31 mph, Direction Shift 3.35 mph, Ridge Regression Correction 3.37 mph, Before/After Classifier (ResNet18) 3.27 mph, Line-Strip Classifier (Logistic Regression) 3.60 mph.
- Saved manual crossing marks · 0/2.
- Before/After Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 07:00:00 · 6 study cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/5e5fd6466d?rider=2)

- Automatic speeds · Original Bounding Box 19.77 mph, Track-Based Speed 19.77 mph, Direction Shift 19.68 mph, Ridge Regression Correction 18.58 mph, Before/After Classifier (Logistic Regression) 22.44 mph, Before/After Classifier (ResNet18) 21.78 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 15:00:00 · 3 study cyclists · cyclist #19](https://cyclescope-review.tail130b41.ts.net/#/job/85aedb7b01?rider=19)

- Automatic speeds · Direction Shift 9.41 mph, Ridge Regression Correction 9.66 mph, Before/After Classifier (Logistic Regression) 9.99 mph, Before/After Classifier (ResNet18) 10.18 mph, Line-Strip Classifier (Logistic Regression) 9.76 mph, YOLO11n-Pose 10.55 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.

### [Pleasant Hill · 2019-11-12 14:00:00 · 4 study cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/a5ae4ba78a?rider=2)

- Automatic speeds · Original Bounding Box 13.39 mph, Track-Based Speed 13.39 mph, Direction Shift 13.54 mph, Ridge Regression Correction 12.14 mph, Before/After Classifier (Logistic Regression) 15.41 mph, Before/After Classifier (ResNet18) 14.84 mph, YOLO11n-Pose 13.71 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Pleasant Hill · 2019-11-12 14:00:00 · 4 study cyclists · cyclist #9](https://cyclescope-review.tail130b41.ts.net/#/job/a5ae4ba78a?rider=9)

- Automatic speeds · Original Bounding Box 17.40 mph, Track-Based Speed 17.40 mph, Direction Shift 17.38 mph, Ridge Regression Correction 15.12 mph, Before/After Classifier (Logistic Regression) 19.46 mph, Before/After Classifier (ResNet18) 19.04 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 14:00:00 · 4 study cyclists · cyclist #13](https://cyclescope-review.tail130b41.ts.net/#/job/a5ae4ba78a?rider=13)

- Automatic speeds · Original Bounding Box 12.01 mph, Track-Based Speed 12.01 mph, Direction Shift 12.03 mph, Ridge Regression Correction 10.85 mph, Before/After Classifier (Logistic Regression) 13.13 mph, Before/After Classifier (ResNet18) 11.65 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 17:00:00 · 3 study cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/d01631903d?rider=5)

- Automatic speeds · Original Bounding Box 7.65 mph, Track-Based Speed 7.65 mph, Direction Shift 7.77 mph, Ridge Regression Correction 8.11 mph, Before/After Classifier (Logistic Regression) 8.73 mph, Before/After Classifier (ResNet18) 8.27 mph, Line-Strip Classifier (Logistic Regression) 8.31 mph.
- Saved manual crossing marks · 0/2.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Pleasant Hill · 2019-11-12 10:00:00 · 1 study cyclists · cyclist #33](https://cyclescope-review.tail130b41.ts.net/#/job/f3c566b1c6?rider=33)

- Automatic speeds · Ridge Regression Correction 7.43 mph, Before/After Classifier (Logistic Regression) 7.56 mph, Before/After Classifier (ResNet18) 7.02 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

## Rinehart Path

### [Rinehart Path · 22/88 · 2019-10-02 13:30–13:45 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/0057923696?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 8.37 mph, Before/After Classifier (ResNet18) 9.12 mph, YOLO11n-Pose 9.22 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 61/88 · 2019-10-03 11:15–11:30 · 1 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/01b7c3f03b?rider=4)

- Automatic speeds · Original Bounding Box 20.03 mph, Direction Shift 22.01 mph, Ridge Regression Correction 23.43 mph, Before/After Classifier (Logistic Regression) 20.39 mph, Before/After Classifier (ResNet18) 21.07 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 16/88 · 2019-10-02 11:30–11:45 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/0321cfc27c?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 11.44 mph, Before/After Classifier (ResNet18) 11.60 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 27/88 · 2019-10-02 15:15–15:30 · 3 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/0544e16ae1?rider=1)

- Automatic speeds · Original Bounding Box 7.58 mph, Track-Based Speed 7.58 mph, Direction Shift 7.55 mph, Ridge Regression Correction 7.33 mph, Before/After Classifier (Logistic Regression) 8.11 mph, Before/After Classifier (ResNet18) 7.84 mph, YOLO11n-Pose 7.54 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 27/88 · 2019-10-02 15:15–15:30 · 3 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/0544e16ae1?rider=2)

- Automatic speeds · Original Bounding Box 21.55 mph, Track-Based Speed 21.55 mph, Direction Shift 21.58 mph, Ridge Regression Correction 23.44 mph, Before/After Classifier (Logistic Regression) 23.23 mph, Before/After Classifier (ResNet18) 22.44 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 27/88 · 2019-10-02 15:15–15:30 · 3 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/0544e16ae1?rider=3)

- Automatic speeds · Original Bounding Box 12.21 mph, Track-Based Speed 12.21 mph, Direction Shift 12.07 mph, Ridge Regression Correction 12.48 mph, Before/After Classifier (Logistic Regression) 13.52 mph, Before/After Classifier (ResNet18) 12.67 mph, Line-Strip Classifier (Logistic Regression) 13.18 mph.
- Saved manual crossing marks · 0/2.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 25/88 · 2019-10-02 14:30–14:45 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/082603bec6?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 9.03 mph, Before/After Classifier (ResNet18) 9.36 mph, Line-Strip Classifier (Logistic Regression) 9.96 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 88/88 · 2019-10-03 19:30–19:45 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/0a3e2a3019?rider=2)

- Automatic speeds · Original Bounding Box 13.64 mph, Track-Based Speed 13.64 mph, Direction Shift 13.59 mph, Ridge Regression Correction 14.87 mph, Before/After Classifier (Logistic Regression) 14.94 mph, Before/After Classifier (ResNet18) 15.36 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 11/88 · 2019-10-02 09:30–09:45 · 3 Excel cyclists · cyclist #13](https://cyclescope-review.tail130b41.ts.net/#/job/0b819a462b?rider=13)

- Automatic speeds · Original Bounding Box 7.99 mph, Track-Based Speed 7.99 mph, Direction Shift 8.83 mph, Ridge Regression Correction 8.88 mph, Before/After Classifier (Logistic Regression) 9.20 mph, Before/After Classifier (ResNet18) 8.73 mph, YOLO11n-Pose 9.09 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 11/88 · 2019-10-02 09:30–09:45 · 3 Excel cyclists · cyclist #20](https://cyclescope-review.tail130b41.ts.net/#/job/0b819a462b?rider=20)

- Automatic speeds · Ridge Regression Correction 14.42 mph, Before/After Classifier (Logistic Regression) 13.46 mph, Before/After Classifier (ResNet18) 13.07 mph, YOLO11n-Pose 13.78 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 05/88 · 2019-10-02 07:15–07:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/17425844b2?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 16.39 mph, Before/After Classifier (ResNet18) 17.38 mph, Line-Strip Classifier (Logistic Regression) 16.87 mph, YOLO11n-Pose 17.72 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 46/88 · 2019-10-03 04:15–04:30 · 1 Excel cyclists · cyclist #8](https://cyclescope-review.tail130b41.ts.net/#/job/1c842c0277?rider=8)

- Automatic speeds · Before/After Classifier (Logistic Regression) 9.36 mph, Before/After Classifier (ResNet18) 9.26 mph, YOLO11n-Pose 8.67 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 29/88 · 2019-10-02 16:00–16:15 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/1d6c49a945?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 6.21 mph, Before/After Classifier (ResNet18) 6.39 mph, Line-Strip Classifier (Logistic Regression) 6.45 mph, YOLO11n-Pose 6.82 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 10/88 · 2019-10-02 09:15–09:30 · 5 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/21b7f81a6b?rider=5)

- Automatic speeds · Track-Based Speed 20.32 mph, Direction Shift 20.24 mph, Ridge Regression Correction 22.05 mph, Before/After Classifier (Logistic Regression) 22.38 mph, Before/After Classifier (ResNet18) 22.44 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 10/88 · 2019-10-02 09:15–09:30 · 5 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/21b7f81a6b?rider=6)

- Automatic speeds · Original Bounding Box 13.39 mph, Direction Shift 16.25 mph, Ridge Regression Correction 16.54 mph, Before/After Classifier (Logistic Regression) 17.16 mph, Before/After Classifier (ResNet18) 17.12 mph, Line-Strip Classifier (Logistic Regression) 19.02 mph, YOLO11n-Pose 16.29 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [Rinehart Path · 10/88 · 2019-10-02 09:15–09:30 · 5 Excel cyclists · cyclist #12](https://cyclescope-review.tail130b41.ts.net/#/job/21b7f81a6b?rider=12)

- Automatic speeds · Track-Based Speed 14.88 mph, Direction Shift 14.55 mph, Before/After Classifier (Logistic Regression) 16.07 mph, Before/After Classifier (ResNet18) 15.38 mph, YOLO11n-Pose 15.61 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Ridge Regression Correction (0/2) — Line 1: No compatible direction-shift prior and rider crop on every line.; Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 10/88 · 2019-10-02 09:15–09:30 · 5 Excel cyclists · cyclist #16](https://cyclescope-review.tail130b41.ts.net/#/job/21b7f81a6b?rider=16)

- Automatic speeds · Before/After Classifier (Logistic Regression) 9.73 mph, Before/After Classifier (ResNet18) 10.05 mph, Line-Strip Classifier (Logistic Regression) 10.72 mph, YOLO11n-Pose 13.67 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 26/88 · 2019-10-02 14:45–15:00 · 1 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/223a46d739?rider=4)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.51 mph, Before/After Classifier (ResNet18) 12.94 mph, YOLO11n-Pose 13.19 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 37/88 · 2019-10-02 18:30–18:45 · 6 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/25872f6e54?rider=2)

- Automatic speeds · Ridge Regression Correction 17.69 mph, Before/After Classifier (Logistic Regression) 16.99 mph, Before/After Classifier (ResNet18) 16.33 mph, YOLO11n-Pose 15.79 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 37/88 · 2019-10-02 18:30–18:45 · 6 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/25872f6e54?rider=4)

- Automatic speeds · Before/After Classifier (Logistic Regression) 8.91 mph, Before/After Classifier (ResNet18) 8.29 mph, YOLO11n-Pose 8.83 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 37/88 · 2019-10-02 18:30–18:45 · 6 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/25872f6e54?rider=5)

- Automatic speeds · Ridge Regression Correction 7.66 mph, Before/After Classifier (Logistic Regression) 8.61 mph, Before/After Classifier (ResNet18) 8.27 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 37/88 · 2019-10-02 18:30–18:45 · 6 Excel cyclists · cyclist #7](https://cyclescope-review.tail130b41.ts.net/#/job/25872f6e54?rider=7)

- Automatic speeds · Ridge Regression Correction 9.35 mph, Before/After Classifier (Logistic Regression) 10.08 mph, Before/After Classifier (ResNet18) 10.23 mph, Line-Strip Classifier (Logistic Regression) 8.82 mph, YOLO11n-Pose 10.64 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.

### [Rinehart Path · 37/88 · 2019-10-02 18:30–18:45 · 6 Excel cyclists · cyclist #11](https://cyclescope-review.tail130b41.ts.net/#/job/25872f6e54?rider=11)

- Automatic speeds · None.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 20/88 · 2019-10-02 13:00–13:15 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/274144ce23?rider=3)

- Automatic speeds · Original Bounding Box 10.22 mph, Track-Based Speed 10.22 mph, Direction Shift 10.34 mph, Ridge Regression Correction 10.88 mph, Before/After Classifier (Logistic Regression) 11.24 mph, Before/After Classifier (ResNet18) 11.24 mph, YOLO11n-Pose 10.52 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 14/88 · 2019-10-02 10:45–11:00 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/29c0c05c4e?rider=1)

- Automatic speeds · Ridge Regression Correction 12.18 mph, Before/After Classifier (Logistic Regression) 13.50 mph, Before/After Classifier (ResNet18) 13.75 mph, YOLO11n-Pose 14.50 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 74/88 · 2019-10-03 15:45–16:00 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/2c64be1ac6?rider=1)

- Automatic speeds · Original Bounding Box 8.36 mph, Track-Based Speed 8.36 mph, Before/After Classifier (Logistic Regression) 9.99 mph, Before/After Classifier (ResNet18) 9.28 mph, Line-Strip Classifier (Logistic Regression) 9.09 mph, YOLO11n-Pose 9.16 mph.
- Saved manual crossing marks · 0/2.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 64/88 · 2019-10-03 12:00–12:15 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/2cffedb30c?rider=1)

- Automatic speeds · Before/After Classifier (ResNet18) 10.38 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 81/88 · 2019-10-03 17:45–18:00 · 2 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/2fae2e6042?rider=5)

- Automatic speeds · Ridge Regression Correction 11.07 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 81/88 · 2019-10-03 17:45–18:00 · 2 Excel cyclists · cyclist #7](https://cyclescope-review.tail130b41.ts.net/#/job/2fae2e6042?rider=7)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.40 mph, Before/After Classifier (ResNet18) 12.04 mph, Line-Strip Classifier (Logistic Regression) 11.92 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 52/88 · 2019-10-03 08:00–08:15 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/30d6c305c6?rider=3)

- Automatic speeds · Before/After Classifier (Logistic Regression) 14.77 mph, Before/After Classifier (ResNet18) 14.34 mph, YOLO11n-Pose 14.26 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 54/88 · 2019-10-03 09:00–09:15 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/3e01893319?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 13.55 mph, Before/After Classifier (ResNet18) 14.33 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The crossing bracket needs closer or more consistent anchors.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 54/88 · 2019-10-03 09:00–09:15 · 2 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/3e01893319?rider=5)

- Automatic speeds · Original Bounding Box 10.82 mph, Direction Shift 11.36 mph, Ridge Regression Correction 11.14 mph, Before/After Classifier (Logistic Regression) 11.95 mph, Before/After Classifier (ResNet18) 12.12 mph, Line-Strip Classifier (Logistic Regression) 12.85 mph, YOLO11n-Pose 11.85 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [Rinehart Path · 66/88 · 2019-10-03 12:30–12:45 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/4241e87133?rider=2)

- Automatic speeds · Track-Based Speed 21.95 mph, Direction Shift 21.18 mph, Before/After Classifier (Logistic Regression) 21.71 mph, Before/After Classifier (ResNet18) 21.76 mph, Line-Strip Classifier (Logistic Regression) 23.23 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 1: The crossing falls in a detection gap. Use Track-Based Speed.
- Ridge Regression Correction (0/2) — Line 1: Direction Shift used RT-DETR redetection. The current ridge model requires the original geometric prior.; Line 2: Direction Shift used RT-DETR redetection. The current ridge model requires the original geometric prior.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 33/88 · 2019-10-02 17:30–17:45 · 1 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/440d790852?rider=6)

- Automatic speeds · Before/After Classifier (Logistic Regression) 14.29 mph, Before/After Classifier (ResNet18) 14.72 mph, YOLO11n-Pose 14.05 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 62/88 · 2019-10-03 11:30–11:45 · 5 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/4796df1516?rider=1)

- Automatic speeds · Ridge Regression Correction 10.29 mph, Before/After Classifier (Logistic Regression) 10.75 mph, Before/After Classifier (ResNet18) 10.90 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 62/88 · 2019-10-03 11:30–11:45 · 5 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/4796df1516?rider=2)

- Automatic speeds · Before/After Classifier (ResNet18) 9.59 mph, YOLO11n-Pose 9.45 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 62/88 · 2019-10-03 11:30–11:45 · 5 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/4796df1516?rider=3)

- Automatic speeds · Before/After Classifier (Logistic Regression) 7.87 mph, Before/After Classifier (ResNet18) 8.40 mph, Line-Strip Classifier (Logistic Regression) 9.28 mph, YOLO11n-Pose 7.95 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 62/88 · 2019-10-03 11:30–11:45 · 5 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/4796df1516?rider=6)

- Automatic speeds · Before/After Classifier (Logistic Regression) 10.47 mph, Before/After Classifier (ResNet18) 10.93 mph, YOLO11n-Pose 10.95 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 03/88 · 2019-10-02 06:45–07:00 · 4 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/48ab20c30b?rider=1)

- Automatic speeds · Original Bounding Box 16.27 mph, Direction Shift 16.93 mph, Ridge Regression Correction 18.05 mph, Before/After Classifier (Logistic Regression) 18.52 mph, Before/After Classifier (ResNet18) 18.43 mph, YOLO11n-Pose 17.59 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 03/88 · 2019-10-02 06:45–07:00 · 4 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/48ab20c30b?rider=3)

- Automatic speeds · Ridge Regression Correction 14.33 mph, Line-Strip Classifier (Logistic Regression) 14.60 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 03/88 · 2019-10-02 06:45–07:00 · 4 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/48ab20c30b?rider=4)

- Automatic speeds · Direction Shift 7.36 mph, Ridge Regression Correction 6.91 mph, Before/After Classifier (Logistic Regression) 7.77 mph, Before/After Classifier (ResNet18) 7.81 mph, Line-Strip Classifier (Logistic Regression) 8.16 mph, YOLO11n-Pose 7.12 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [Rinehart Path · 03/88 · 2019-10-02 06:45–07:00 · 4 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/48ab20c30b?rider=5)

- Automatic speeds · None.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 03/88 · 2019-10-02 06:45–07:00 · 4 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/48ab20c30b?rider=6)

- Automatic speeds · Original Bounding Box 16.03 mph, Direction Shift 17.64 mph, Ridge Regression Correction 18.10 mph, Before/After Classifier (Logistic Regression) 18.45 mph, Before/After Classifier (ResNet18) 18.15 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 78/88 · 2019-10-03 17:00–17:15 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/4b07d88cec?rider=1)

- Automatic speeds · Original Bounding Box 15.68 mph, Track-Based Speed 15.68 mph, Direction Shift 15.57 mph, Ridge Regression Correction 16.89 mph, Before/After Classifier (Logistic Regression) 17.07 mph, Before/After Classifier (ResNet18) 15.78 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 78/88 · 2019-10-03 17:00–17:15 · 2 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/4b07d88cec?rider=3)

- Automatic speeds · Before/After Classifier (ResNet18) 11.25 mph, Line-Strip Classifier (Logistic Regression) 12.01 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 04/88 · 2019-10-02 07:00–07:15 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/4ff86993fe?rider=2)

- Automatic speeds · YOLO11n-Pose 13.66 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 45/88 · 2019-10-03 00:45–01:00 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/51796bbea4?rider=1)

- Automatic speeds · Ridge Regression Correction 10.47 mph, Before/After Classifier (Logistic Regression) 12.51 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 67/88 · 2019-10-03 13:00–13:15 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/5183935748?rider=2)

- Automatic speeds · Ridge Regression Correction 9.45 mph, YOLO11n-Pose 12.17 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 38/88 · 2019-10-02 18:45–19:00 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/58289c7906?rider=1)

- Automatic speeds · YOLO11n-Pose 14.22 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 06/88 · 2019-10-02 08:00–08:15 · 1 Excel cyclists · cyclist #544](https://cyclescope-review.tail130b41.ts.net/#/job/593d78bcae?rider=544)

- Automatic speeds · Original Bounding Box 13.55 mph, Before/After Classifier (Logistic Regression) 15.76 mph, Before/After Classifier (ResNet18) 15.14 mph, YOLO11n-Pose 16.33 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 06/88 · 2019-10-02 08:00–08:15 · 1 Excel cyclists · cyclist #545](https://cyclescope-review.tail130b41.ts.net/#/job/593d78bcae?rider=545)

- Automatic speeds · Original Bounding Box 15.41 mph, Direction Shift 14.71 mph, Ridge Regression Correction 17.06 mph, Before/After Classifier (Logistic Regression) 19.45 mph, Before/After Classifier (ResNet18) 18.68 mph, Line-Strip Classifier (Logistic Regression) 17.00 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 56/88 · 2019-10-03 09:30–09:45 · 1 Excel cyclists · cyclist #18](https://cyclescope-review.tail130b41.ts.net/#/job/594ec64546?rider=18)

- Automatic speeds · Ridge Regression Correction 10.79 mph, Before/After Classifier (Logistic Regression) 11.60 mph, Before/After Classifier (ResNet18) 11.51 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=1)

- Automatic speeds · Ridge Regression Correction 8.31 mph, Before/After Classifier (Logistic Regression) 9.79 mph, Before/After Classifier (ResNet18) 9.37 mph, Line-Strip Classifier (Logistic Regression) 9.66 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #8](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=8)

- Automatic speeds · Ridge Regression Correction 14.44 mph, Before/After Classifier (Logistic Regression) 15.41 mph, Before/After Classifier (ResNet18) 16.22 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #12](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=12)

- Automatic speeds · Original Bounding Box 11.36 mph, Before/After Classifier (Logistic Regression) 12.83 mph, Before/After Classifier (ResNet18) 12.80 mph, YOLO11n-Pose 13.84 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #16](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=16)

- Automatic speeds · Original Bounding Box 11.59 mph, Direction Shift 13.85 mph, Before/After Classifier (Logistic Regression) 13.98 mph, Before/After Classifier (ResNet18) 14.20 mph, YOLO11n-Pose 13.14 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #466](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=466)

- Automatic speeds · Direction Shift 14.14 mph, Ridge Regression Correction 14.89 mph, Before/After Classifier (Logistic Regression) 14.82 mph, Before/After Classifier (ResNet18) 18.11 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #467](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=467)

- Automatic speeds · Before/After Classifier (Logistic Regression) 10.87 mph, Before/After Classifier (ResNet18) 11.37 mph, Line-Strip Classifier (Logistic Regression) 10.51 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #470](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=470)

- Automatic speeds · Before/After Classifier (Logistic Regression) 14.35 mph, Before/After Classifier (ResNet18) 13.03 mph, Line-Strip Classifier (Logistic Regression) 12.16 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 55/88 · 2019-10-03 09:15–09:30 · 7 Excel cyclists · cyclist #471](https://cyclescope-review.tail130b41.ts.net/#/job/64c1071e31?rider=471)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.73 mph, Before/After Classifier (ResNet18) 13.30 mph, Line-Strip Classifier (Logistic Regression) 12.16 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 79/88 · 2019-10-03 17:15–17:30 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/68da73c295?rider=1)

- Automatic speeds · Original Bounding Box 11.95 mph, Track-Based Speed 11.95 mph, Direction Shift 12.03 mph, Ridge Regression Correction 12.58 mph, Before/After Classifier (Logistic Regression) 13.69 mph, Before/After Classifier (ResNet18) 12.80 mph, YOLO11n-Pose 12.19 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 79/88 · 2019-10-03 17:15–17:30 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/68da73c295?rider=4)

- Automatic speeds · Before/After Classifier (Logistic Regression) 13.28 mph, Before/After Classifier (ResNet18) 13.90 mph, Line-Strip Classifier (Logistic Regression) 13.60 mph, YOLO11n-Pose 13.67 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 65/88 · 2019-10-03 12:15–12:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/6f5ceba6d0?rider=1)

- Automatic speeds · Ridge Regression Correction 13.35 mph, Before/After Classifier (Logistic Regression) 15.72 mph, Before/After Classifier (ResNet18) 15.09 mph, YOLO11n-Pose 16.44 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 80/88 · 2019-10-03 17:30–17:45 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/70c1e4163c?rider=1)

- Automatic speeds · Original Bounding Box 11.44 mph, Direction Shift 12.24 mph, Ridge Regression Correction 12.58 mph, Before/After Classifier (Logistic Regression) 14.44 mph, Before/After Classifier (ResNet18) 13.02 mph, Line-Strip Classifier (Logistic Regression) 13.81 mph, YOLO11n-Pose 13.75 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [Rinehart Path · 80/88 · 2019-10-03 17:30–17:45 · 2 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/70c1e4163c?rider=5)

- Automatic speeds · Before/After Classifier (Logistic Regression) 11.79 mph, Before/After Classifier (ResNet18) 12.28 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 80/88 · 2019-10-03 17:30–17:45 · 2 Excel cyclists · cyclist #7](https://cyclescope-review.tail130b41.ts.net/#/job/70c1e4163c?rider=7)

- Automatic speeds · Direction Shift 15.28 mph, Before/After Classifier (Logistic Regression) 16.32 mph, Before/After Classifier (ResNet18) 16.14 mph, YOLO11n-Pose 14.61 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 47/88 · 2019-10-03 05:15–05:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/70fa5dc53d?rider=1)

- Automatic speeds · Original Bounding Box 10.11 mph, Direction Shift 10.70 mph, Ridge Regression Correction 11.09 mph, Before/After Classifier (Logistic Regression) 11.54 mph, Before/After Classifier (ResNet18) 11.74 mph, YOLO11n-Pose 11.51 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 34/88 · 2019-10-02 17:45–18:00 · 2 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/78696495c7?rider=2)

- Automatic speeds · Original Bounding Box 14.93 mph, Track-Based Speed 14.93 mph, Direction Shift 14.50 mph, Ridge Regression Correction 13.89 mph, Before/After Classifier (Logistic Regression) 16.14 mph, Before/After Classifier (ResNet18) 15.14 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 34/88 · 2019-10-02 17:45–18:00 · 2 Excel cyclists · cyclist #757](https://cyclescope-review.tail130b41.ts.net/#/job/78696495c7?rider=757)

- Automatic speeds · Before/After Classifier (Logistic Regression) 16.88 mph, Before/After Classifier (ResNet18) 18.02 mph, Line-Strip Classifier (Logistic Regression) 17.58 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (0/2) — Line 1: No compatible direction-shift prior and rider crop on every line.; Line 2: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 34/88 · 2019-10-02 17:45–18:00 · 2 Excel cyclists · cyclist #758](https://cyclescope-review.tail130b41.ts.net/#/job/78696495c7?rider=758)

- Automatic speeds · Before/After Classifier (Logistic Regression) 19.20 mph, Before/After Classifier (ResNet18) 18.42 mph, Line-Strip Classifier (Logistic Regression) 17.76 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 41/88 · 2019-10-02 20:30–20:45 · 1 Excel cyclists · cyclist #118](https://cyclescope-review.tail130b41.ts.net/#/job/899c257896?rider=118)

- Automatic speeds · Before/After Classifier (Logistic Regression) 19.26 mph, Before/After Classifier (ResNet18) 19.77 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 63/88 · 2019-10-03 11:45–12:00 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/8d8a7f7ee1?rider=3)

- Automatic speeds · None.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 51/88 · 2019-10-03 07:30–07:45 · 2 Excel cyclists · cyclist #11](https://cyclescope-review.tail130b41.ts.net/#/job/93309a5d80?rider=11)

- Automatic speeds · Ridge Regression Correction 16.23 mph, Before/After Classifier (Logistic Regression) 18.28 mph, Before/After Classifier (ResNet18) 18.31 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 40/88 · 2019-10-02 19:30–19:45 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/99927af08f?rider=2)

- Automatic speeds · Track-Based Speed 17.95 mph, Before/After Classifier (Logistic Regression) 19.63 mph, Before/After Classifier (ResNet18) 19.45 mph, Line-Strip Classifier (Logistic Regression) 21.77 mph, YOLO11n-Pose 19.64 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 50/88 · 2019-10-03 07:15–07:30 · 1 Excel cyclists · cyclist #493](https://cyclescope-review.tail130b41.ts.net/#/job/9cd1987d01?rider=493)

- Automatic speeds · Before/After Classifier (Logistic Regression) 14.73 mph, Before/After Classifier (ResNet18) 15.47 mph, YOLO11n-Pose 14.90 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The crossing bracket needs closer or more consistent anchors.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 58/88 · 2019-10-03 10:00–10:15 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/9cec4f7bb8?rider=1)

- Automatic speeds · Original Bounding Box 14.17 mph, Direction Shift 15.95 mph, Ridge Regression Correction 15.87 mph, Before/After Classifier (Logistic Regression) 15.69 mph, Before/After Classifier (ResNet18) 15.07 mph, YOLO11n-Pose 18.13 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 13/88 · 2019-10-02 10:30–10:45 · 3 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/9dca3bbe47?rider=2)

- Automatic speeds · Original Bounding Box 12.98 mph, Direction Shift 13.32 mph, Ridge Regression Correction 14.53 mph, Before/After Classifier (Logistic Regression) 14.23 mph, Before/After Classifier (ResNet18) 13.71 mph, Line-Strip Classifier (Logistic Regression) 13.32 mph, YOLO11n-Pose 14.71 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [Rinehart Path · 13/88 · 2019-10-02 10:30–10:45 · 3 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/9dca3bbe47?rider=3)

- Automatic speeds · Direction Shift 13.12 mph, Ridge Regression Correction 17.07 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 13/88 · 2019-10-02 10:30–10:45 · 3 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/9dca3bbe47?rider=4)

- Automatic speeds · Ridge Regression Correction 13.74 mph, Before/After Classifier (Logistic Regression) 14.32 mph, Before/After Classifier (ResNet18) 14.68 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 17/88 · 2019-10-02 12:00–12:15 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/a3f40cedbc?rider=2)

- Automatic speeds · Before/After Classifier (Logistic Regression) 9.43 mph, Before/After Classifier (ResNet18) 9.24 mph, Line-Strip Classifier (Logistic Regression) 8.51 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 18/88 · 2019-10-02 12:15–12:30 · 1 Excel cyclists · cyclist #601](https://cyclescope-review.tail130b41.ts.net/#/job/a46a183a77?rider=601)

- Automatic speeds · Before/After Classifier (Logistic Regression) 11.93 mph, Before/After Classifier (ResNet18) 12.14 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 01/88 · 2019-10-02 06:15–06:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/aa64d19a76?rider=1)

- Automatic speeds · Ridge Regression Correction 25.42 mph, Before/After Classifier (Logistic Regression) 15.19 mph, Before/After Classifier (ResNet18) 15.39 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 09/88 · 2019-10-02 09:00–09:15 · 4 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/b13b4a833d?rider=4)

- Automatic speeds · Before/After Classifier (Logistic Regression) 11.66 mph, Before/After Classifier (ResNet18) 11.91 mph, Line-Strip Classifier (Logistic Regression) 13.55 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 09/88 · 2019-10-02 09:00–09:15 · 4 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/b13b4a833d?rider=6)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.98 mph, Before/After Classifier (ResNet18) 12.38 mph, Line-Strip Classifier (Logistic Regression) 14.13 mph, YOLO11n-Pose 15.15 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 09/88 · 2019-10-02 09:00–09:15 · 4 Excel cyclists · cyclist #490](https://cyclescope-review.tail130b41.ts.net/#/job/b13b4a833d?rider=490)

- Automatic speeds · Original Bounding Box 16.62 mph, Direction Shift 17.41 mph, Ridge Regression Correction 18.04 mph, Before/After Classifier (Logistic Regression) 20.23 mph, Before/After Classifier (ResNet18) 18.86 mph, Line-Strip Classifier (Logistic Regression) 18.90 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 83/88 · 2019-10-03 18:15–18:30 · 2 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/b3b30b356e?rider=2)

- Automatic speeds · Ridge Regression Correction 14.52 mph, Before/After Classifier (Logistic Regression) 14.85 mph, Before/After Classifier (ResNet18) 14.88 mph, Line-Strip Classifier (Logistic Regression) 13.08 mph, YOLO11n-Pose 15.47 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.

### [Rinehart Path · 84/88 · 2019-10-03 18:30–18:45 · 3 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/b52088ad55?rider=2)

- Automatic speeds · Before/After Classifier (Logistic Regression) 14.26 mph, Before/After Classifier (ResNet18) 14.82 mph, Line-Strip Classifier (Logistic Regression) 15.33 mph, YOLO11n-Pose 15.01 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 21/88 · 2019-10-02 13:15–13:30 · 3 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/bf676158f5?rider=1)

- Automatic speeds · Ridge Regression Correction 13.61 mph, Before/After Classifier (ResNet18) 14.31 mph, Line-Strip Classifier (Logistic Regression) 13.75 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 49/88 · 2019-10-03 07:00–07:15 · 1 Excel cyclists · cyclist #339](https://cyclescope-review.tail130b41.ts.net/#/job/bf6b984d9d?rider=339)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.36 mph, Before/After Classifier (ResNet18) 12.30 mph, YOLO11n-Pose 11.74 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 23/88 · 2019-10-02 13:45–14:00 · 3 Excel cyclists · cyclist #7](https://cyclescope-review.tail130b41.ts.net/#/job/c56e915d02?rider=7)

- Automatic speeds · Before/After Classifier (Logistic Regression) 10.49 mph, Before/After Classifier (ResNet18) 10.24 mph, Line-Strip Classifier (Logistic Regression) 10.98 mph, YOLO11n-Pose 10.59 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [Rinehart Path · 36/88 · 2019-10-02 18:15–18:30 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/ca55ae466b?rider=3)

- Automatic speeds · Original Bounding Box 16.35 mph, Direction Shift 17.35 mph, Ridge Regression Correction 17.71 mph, Before/After Classifier (Logistic Regression) 17.90 mph, Before/After Classifier (ResNet18) 19.00 mph, YOLO11n-Pose 10.61 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 85/88 · 2019-10-03 18:45–19:00 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/ddeee83755?rider=1)

- Automatic speeds · Before/After Classifier (ResNet18) 9.15 mph, Line-Strip Classifier (Logistic Regression) 9.46 mph, YOLO11n-Pose 8.74 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 75/88 · 2019-10-03 16:00–16:15 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/e4a6197bd6?rider=1)

- Automatic speeds · Line-Strip Classifier (Logistic Regression) 16.16 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (0/2) — Line 1: No compatible direction-shift prior and rider crop on every line.; Line 2: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 43/88 · 2019-10-02 23:30–23:45 · 1 Excel cyclists · cyclist #81](https://cyclescope-review.tail130b41.ts.net/#/job/e7bbe8c614?rider=81)

- Automatic speeds · Direction Shift 9.53 mph, Ridge Regression Correction 10.09 mph, Before/After Classifier (Logistic Regression) 10.35 mph, Before/After Classifier (ResNet18) 10.31 mph, YOLO11n-Pose 8.94 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The crossing bracket needs closer or more consistent anchors.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 53/88 · 2019-10-03 08:15–08:30 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/eaa6b9cbc7?rider=4)

- Automatic speeds · None.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 53/88 · 2019-10-03 08:15–08:30 · 2 Excel cyclists · cyclist #5](https://cyclescope-review.tail130b41.ts.net/#/job/eaa6b9cbc7?rider=5)

- Automatic speeds · Direction Shift 8.26 mph, Ridge Regression Correction 8.64 mph, Before/After Classifier (Logistic Regression) 8.79 mph, Before/After Classifier (ResNet18) 8.63 mph, Line-Strip Classifier (Logistic Regression) 9.77 mph, YOLO11n-Pose 8.60 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.

### [Rinehart Path · 71/88 · 2019-10-03 14:30–14:45 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/eccdb06372?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 16.53 mph, Before/After Classifier (ResNet18) 16.76 mph, YOLO11n-Pose 16.64 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 71/88 · 2019-10-03 14:30–14:45 · 2 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/eccdb06372?rider=2)

- Automatic speeds · Ridge Regression Correction 9.12 mph, Before/After Classifier (ResNet18) 9.27 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [Rinehart Path · 86/88 · 2019-10-03 19:00–19:15 · 1 Excel cyclists · cyclist #526](https://cyclescope-review.tail130b41.ts.net/#/job/eda207209a?rider=526)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.46 mph, Before/After Classifier (ResNet18) 12.53 mph, YOLO11n-Pose 11.79 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [Rinehart Path · 07/88 · 2019-10-02 08:15–08:30 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/f86a103d27?rider=3)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.77 mph, Before/After Classifier (ResNet18) 12.53 mph, Line-Strip Classifier (Logistic Regression) 14.11 mph, YOLO11n-Pose 13.01 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

## West Orange Path

### [West Orange Path · 19/52 · 2019-10-15 12:45–13:00 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/0366a8a1e5?rider=3)

- Automatic speeds · Before/After Classifier (Logistic Regression) 8.70 mph, Before/After Classifier (ResNet18) 8.95 mph, Line-Strip Classifier (Logistic Regression) 8.92 mph, YOLO11n-Pose 8.57 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [West Orange Path · 02/52 · 2019-10-15 04:45–05:00 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/06417bbef1?rider=1)

- Automatic speeds · Ridge Regression Correction 7.89 mph, Before/After Classifier (Logistic Regression) 9.10 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 02/52 · 2019-10-15 04:45–05:00 · 2 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/06417bbef1?rider=2)

- Automatic speeds · Ridge Regression Correction 10.12 mph, Before/After Classifier (Logistic Regression) 12.04 mph, Before/After Classifier (ResNet18) 11.62 mph, YOLO11n-Pose 11.66 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 44/52 · 2019-10-16 08:30–08:45 · 1 Excel cyclists · cyclist #22](https://cyclescope-review.tail130b41.ts.net/#/job/088a64a5b9?rider=22)

- Automatic speeds · Original Bounding Box 9.15 mph, Direction Shift 9.28 mph, Ridge Regression Correction 9.44 mph, Before/After Classifier (Logistic Regression) 10.22 mph, Before/After Classifier (ResNet18) 9.89 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 22/52 · 2019-10-15 14:45–15:00 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/0941e3c860?rider=4)

- Automatic speeds · Original Bounding Box 13.58 mph, Track-Based Speed 13.58 mph, Direction Shift 13.66 mph, Ridge Regression Correction 12.94 mph, Before/After Classifier (Logistic Regression) 15.30 mph, Before/After Classifier (ResNet18) 14.62 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 29/52 · 2019-10-15 17:45–18:00 · 1 Excel cyclists · cyclist #10](https://cyclescope-review.tail130b41.ts.net/#/job/0dc412a745?rider=10)

- Automatic speeds · Original Bounding Box 11.71 mph, Track-Based Speed 11.71 mph, Direction Shift 11.67 mph, Ridge Regression Correction 11.07 mph, Before/After Classifier (Logistic Regression) 13.61 mph, Before/After Classifier (ResNet18) 12.49 mph, YOLO11n-Pose 12.95 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 12/52 · 2019-10-15 10:00–10:15 · 2 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/106f56e8a1?rider=3)

- Automatic speeds · Original Bounding Box 10.57 mph, Direction Shift 10.52 mph, Ridge Regression Correction 10.04 mph, Before/After Classifier (Logistic Regression) 12.77 mph, Before/After Classifier (ResNet18) 10.76 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The crossing bracket needs closer or more consistent anchors.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 12/52 · 2019-10-15 10:00–10:15 · 2 Excel cyclists · cyclist #11](https://cyclescope-review.tail130b41.ts.net/#/job/106f56e8a1?rider=11)

- Automatic speeds · None.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 35/52 · 2019-10-15 22:15–22:30 · 3 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/16f958a74b?rider=1)

- Automatic speeds · Ridge Regression Correction 17.60 mph, Before/After Classifier (Logistic Regression) 16.09 mph, Before/After Classifier (ResNet18) 16.12 mph, YOLO11n-Pose 14.42 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 35/52 · 2019-10-15 22:15–22:30 · 3 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/16f958a74b?rider=3)

- Automatic speeds · Track-Based Speed 3.10 mph, Direction Shift 3.02 mph, Ridge Regression Correction 3.07 mph, Before/After Classifier (Logistic Regression) 3.33 mph, Before/After Classifier (ResNet18) 3.29 mph, YOLO11n-Pose 3.22 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 1: The crossing falls in a detection gap. Use Track-Based Speed.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 35/52 · 2019-10-15 22:15–22:30 · 3 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/16f958a74b?rider=4)

- Automatic speeds · Ridge Regression Correction 14.85 mph, Before/After Classifier (Logistic Regression) 19.06 mph, Before/After Classifier (ResNet18) 16.20 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 08/52 · 2019-10-15 08:15–08:30 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/1adeea04e4?rider=4)

- Automatic speeds · Direction Shift 8.11 mph, Ridge Regression Correction 8.26 mph, Before/After Classifier (Logistic Regression) 8.66 mph, Before/After Classifier (ResNet18) 8.29 mph, YOLO11n-Pose 8.16 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (1/2) — Line 1: Several crossings are possible. Review the passage and mark the correct one.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 08/52 · 2019-10-15 08:15–08:30 · 2 Excel cyclists · cyclist #10](https://cyclescope-review.tail130b41.ts.net/#/job/1adeea04e4?rider=10)

- Automatic speeds · Track-Based Speed 9.66 mph, Direction Shift 9.76 mph, Ridge Regression Correction 9.94 mph, Before/After Classifier (Logistic Regression) 11.07 mph, Before/After Classifier (ResNet18) 10.53 mph, Line-Strip Classifier (Logistic Regression) 11.19 mph, YOLO11n-Pose 10.14 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 1: The crossing falls in a detection gap. Use Track-Based Speed.

### [West Orange Path · 13/52 · 2019-10-15 10:15–10:30 · 3 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/212773d5f0?rider=3)

- Automatic speeds · Direction Shift 10.08 mph, Ridge Regression Correction 11.25 mph, Before/After Classifier (Logistic Regression) 13.17 mph, Before/After Classifier (ResNet18) 12.56 mph, Line-Strip Classifier (Logistic Regression) 11.17 mph, YOLO11n-Pose 12.41 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.

### [West Orange Path · 13/52 · 2019-10-15 10:15–10:30 · 3 Excel cyclists · cyclist #7](https://cyclescope-review.tail130b41.ts.net/#/job/212773d5f0?rider=7)

- Automatic speeds · Original Bounding Box 8.01 mph, Track-Based Speed 8.01 mph, Direction Shift 8.12 mph, Ridge Regression Correction 8.32 mph, Before/After Classifier (Logistic Regression) 9.28 mph, Before/After Classifier (ResNet18) 8.65 mph, YOLO11n-Pose 8.25 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 17/52 · 2019-10-15 12:15–12:30 · 2 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/227d83a680?rider=3)

- Automatic speeds · Original Bounding Box 16.85 mph, Track-Based Speed 16.85 mph, Direction Shift 16.89 mph, Ridge Regression Correction 16.29 mph, Before/After Classifier (Logistic Regression) 19.17 mph, Before/After Classifier (ResNet18) 17.98 mph, YOLO11n-Pose 18.81 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 17/52 · 2019-10-15 12:15–12:30 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/227d83a680?rider=4)

- Automatic speeds · Original Bounding Box 16.51 mph, Track-Based Speed 16.51 mph, Direction Shift 16.60 mph, Ridge Regression Correction 16.38 mph, Before/After Classifier (Logistic Regression) 19.62 mph, Before/After Classifier (ResNet18) 17.13 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 15/52 · 2019-10-15 11:00–11:15 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/2888888b33?rider=2)

- Automatic speeds · Original Bounding Box 9.25 mph, Track-Based Speed 9.25 mph, Direction Shift 9.40 mph, Ridge Regression Correction 8.96 mph, Before/After Classifier (Logistic Regression) 11.11 mph, Before/After Classifier (ResNet18) 10.54 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 10/52 · 2019-10-15 09:30–09:45 · 2 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/2c2200c4c0?rider=3)

- Automatic speeds · Direction Shift 7.46 mph, Ridge Regression Correction 7.28 mph, Before/After Classifier (Logistic Regression) 8.52 mph, Before/After Classifier (ResNet18) 8.41 mph, Line-Strip Classifier (Logistic Regression) 8.67 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 10/52 · 2019-10-15 09:30–09:45 · 2 Excel cyclists · cyclist #9](https://cyclescope-review.tail130b41.ts.net/#/job/2c2200c4c0?rider=9)

- Automatic speeds · Original Bounding Box 9.95 mph, Track-Based Speed 10.12 mph, Direction Shift 9.73 mph, Ridge Regression Correction 9.59 mph, Before/After Classifier (Logistic Regression) 10.55 mph, Before/After Classifier (ResNet18) 9.84 mph, Line-Strip Classifier (Logistic Regression) 10.23 mph.
- Saved manual crossing marks · 2/2.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 21/52 · 2019-10-15 14:30–14:45 · 1 Excel cyclists · cyclist #6](https://cyclescope-review.tail130b41.ts.net/#/job/36779e7785?rider=6)

- Automatic speeds · Direction Shift 5.10 mph, Ridge Regression Correction 4.96 mph, Before/After Classifier (Logistic Regression) 6.55 mph, Before/After Classifier (ResNet18) 5.72 mph, Line-Strip Classifier (Logistic Regression) 4.61 mph, YOLO11n-Pose 5.72 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.

### [West Orange Path · 46/52 · 2019-10-16 09:15–09:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/44a9cdab1b?rider=1)

- Automatic speeds · Original Bounding Box 14.64 mph, Direction Shift 16.27 mph, Ridge Regression Correction 16.82 mph, Before/After Classifier (Logistic Regression) 17.60 mph, Before/After Classifier (ResNet18) 16.50 mph, YOLO11n-Pose 16.68 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 27/52 · 2019-10-15 16:45–17:00 · 1 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/4fb0305859?rider=4)

- Automatic speeds · Original Bounding Box 8.47 mph, Track-Based Speed 8.47 mph, Direction Shift 8.53 mph, Ridge Regression Correction 9.05 mph, Before/After Classifier (ResNet18) 9.33 mph, YOLO11n-Pose 9.46 mph.
- Saved manual crossing marks · 0/2.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 20/52 · 2019-10-15 13:15–13:30 · 2 Excel cyclists · cyclist #8](https://cyclescope-review.tail130b41.ts.net/#/job/51db950afa?rider=8)

- Automatic speeds · Original Bounding Box 10.99 mph, Track-Based Speed 10.99 mph, Direction Shift 11.13 mph, Ridge Regression Correction 10.78 mph, Before/After Classifier (Logistic Regression) 13.26 mph, Before/After Classifier (ResNet18) 11.27 mph, YOLO11n-Pose 12.69 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 20/52 · 2019-10-15 13:15–13:30 · 2 Excel cyclists · cyclist #13](https://cyclescope-review.tail130b41.ts.net/#/job/51db950afa?rider=13)

- Automatic speeds · Original Bounding Box 13.30 mph, Track-Based Speed 13.30 mph, Before/After Classifier (Logistic Regression) 15.91 mph, Before/After Classifier (ResNet18) 15.02 mph, Line-Strip Classifier (Logistic Regression) 13.47 mph, YOLO11n-Pose 14.14 mph.
- Saved manual crossing marks · 0/2.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 1: No compatible direction-shift prior and rider crop on every line.

### [West Orange Path · 43/52 · 2019-10-16 08:15–08:30 · 1 Excel cyclists · cyclist #13](https://cyclescope-review.tail130b41.ts.net/#/job/581af49912?rider=13)

- Automatic speeds · Original Bounding Box 9.58 mph, Direction Shift 9.71 mph, Ridge Regression Correction 9.70 mph, Before/After Classifier (Logistic Regression) 10.78 mph, Before/After Classifier (ResNet18) 10.38 mph, YOLO11n-Pose 9.62 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 01/52 · 2019-10-15 00:00–00:15 · 1 Excel cyclists · cyclist #10](https://cyclescope-review.tail130b41.ts.net/#/job/5f6b60084e?rider=10)

- Automatic speeds · Original Bounding Box 10.30 mph, Before/After Classifier (Logistic Regression) 11.87 mph, Before/After Classifier (ResNet18) 12.09 mph, Line-Strip Classifier (Logistic Regression) 10.76 mph, YOLO11n-Pose 11.79 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.

### [West Orange Path · 06/52 · 2019-10-15 07:15–07:30 · 1 Excel cyclists · cyclist #3](https://cyclescope-review.tail130b41.ts.net/#/job/65326144f0?rider=3)

- Automatic speeds · Original Bounding Box 9.07 mph, Track-Based Speed 9.07 mph, Direction Shift 8.74 mph, Ridge Regression Correction 8.40 mph, Before/After Classifier (Logistic Regression) 10.20 mph, Before/After Classifier (ResNet18) 9.55 mph, YOLO11n-Pose 9.38 mph.
- Saved manual crossing marks · 0/2.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 03/52 · 2019-10-15 06:15–06:30 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/83fd17b4cc?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 12.63 mph, Before/After Classifier (ResNet18) 12.25 mph, Line-Strip Classifier (Logistic Regression) 10.71 mph, YOLO11n-Pose 11.02 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (0/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.; Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.

### [West Orange Path · 34/52 · 2019-10-15 21:00–21:15 · 1 Excel cyclists · cyclist #267](https://cyclescope-review.tail130b41.ts.net/#/job/96067652c4?rider=267)

- Automatic speeds · Original Bounding Box 5.96 mph, Direction Shift 7.24 mph, YOLO11n-Pose 6.18 mph.
- Saved manual crossing marks · 2/2.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 09/52 · 2019-10-15 08:45–09:00 · 1 Excel cyclists · cyclist #14](https://cyclescope-review.tail130b41.ts.net/#/job/9fbf299e62?rider=14)

- Automatic speeds · Ridge Regression Correction 18.66 mph, Before/After Classifier (Logistic Regression) 20.22 mph, Before/After Classifier (ResNet18) 19.75 mph, YOLO11n-Pose 20.66 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 40/52 · 2019-10-16 03:30–03:45 · 1 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/a1f55e1b49?rider=4)

- Automatic speeds · Direction Shift 12.77 mph, Before/After Classifier (Logistic Regression) 15.17 mph, Before/After Classifier (ResNet18) 14.84 mph, Line-Strip Classifier (Logistic Regression) 12.83 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Ridge Regression Correction (1/2) — Line 2: Direction Shift used RT-DETR redetection. The current ridge model requires the original geometric prior.
- YOLO11n-Pose (1/2) — Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 31/52 · 2019-10-15 19:30–19:45 · 2 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/bfbd4f0f1e?rider=1)

- Automatic speeds · Ridge Regression Correction 14.67 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Before/After Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Before/After Classifier (ResNet18) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 31/52 · 2019-10-15 19:30–19:45 · 2 Excel cyclists · cyclist #4](https://cyclescope-review.tail130b41.ts.net/#/job/bfbd4f0f1e?rider=4)

- Automatic speeds · Ridge Regression Correction 13.49 mph, Before/After Classifier (Logistic Regression) 16.92 mph, Before/After Classifier (ResNet18) 16.80 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 33/52 · 2019-10-15 20:45–21:00 · 1 Excel cyclists · cyclist #2](https://cyclescope-review.tail130b41.ts.net/#/job/c90e166927?rider=2)

- Automatic speeds · Track-Based Speed 4.87 mph, Before/After Classifier (Logistic Regression) 5.34 mph, Before/After Classifier (ResNet18) 4.96 mph, Line-Strip Classifier (Logistic Regression) 4.21 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 47/52 · 2019-10-16 09:45–10:00 · 2 Excel cyclists · cyclist #8](https://cyclescope-review.tail130b41.ts.net/#/job/d35d82d1d2?rider=8)

- Automatic speeds · Direction Shift 6.33 mph, Ridge Regression Correction 6.17 mph, Before/After Classifier (Logistic Regression) 7.09 mph, Before/After Classifier (ResNet18) 7.08 mph.
- Saved manual crossing marks · 2/2.
- Original Bounding Box (1/2) — Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Track-Based Speed (0/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.; Line 2: Several crossings are possible. Review the passage and mark the correct one.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (1/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 47/52 · 2019-10-16 09:45–10:00 · 2 Excel cyclists · cyclist #11](https://cyclescope-review.tail130b41.ts.net/#/job/d35d82d1d2?rider=11)

- Automatic speeds · Track-Based Speed 7.69 mph, Direction Shift 8.02 mph, Ridge Regression Correction 8.14 mph, Before/After Classifier (Logistic Regression) 9.18 mph, Before/After Classifier (ResNet18) 8.61 mph, Line-Strip Classifier (Logistic Regression) 9.01 mph, YOLO11n-Pose 8.53 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.

### [West Orange Path · 51/52 · 2019-10-16 11:45–12:00 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/d9e18c5806?rider=1)

- Automatic speeds · Ridge Regression Correction 20.72 mph, Before/After Classifier (Logistic Regression) 25.51 mph, Before/After Classifier (ResNet18) 23.13 mph.
- Saved manual crossing marks · 2/2.
- A supplemental detector point is available in Original Bounding Box for review.
- Original Bounding Box (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 1: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 1: The classifier did not return a supported before/after transition on every line.
- YOLO11n-Pose (0/2) — Line 1: The pose model did not return a usable tire-contact crossing on every line.; Line 2: The pose model did not return a usable tire-contact crossing on every line.

### [West Orange Path · 41/52 · 2019-10-16 05:15–05:30 · 1 Excel cyclists · cyclist #14](https://cyclescope-review.tail130b41.ts.net/#/job/e0d4b2bf07?rider=14)

- Automatic speeds · Before/After Classifier (Logistic Regression) 5.54 mph, Before/After Classifier (ResNet18) 5.52 mph, YOLO11n-Pose 4.95 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (0/2) — Line 1: Add correction boxes or use a track with at least two observed positions.; Line 2: Add correction boxes or use a track with at least two observed positions.
- Track-Based Speed (1/2) — Line 2: The crossing bracket needs closer or more consistent anchors.
- Direction Shift (1/2) — Line 1: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (0/2) — Line 1: No compatible direction-shift prior and rider crop on every line.; Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (0/2) — Line 1: The classifier did not return a supported before/after transition on every line.; Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 38/52 · 2019-10-16 01:30–01:45 · 1 Excel cyclists · cyclist #1](https://cyclescope-review.tail130b41.ts.net/#/job/f17cdd0ecc?rider=1)

- Automatic speeds · Before/After Classifier (Logistic Regression) 9.58 mph, Before/After Classifier (ResNet18) 9.82 mph, YOLO11n-Pose 8.75 mph.
- Saved manual crossing marks · 1/2.
- Original Bounding Box (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Track-Based Speed (1/2) — Line 2: The saved path does not bracket a crossing here. Add a correction box if the rider is visible.
- Direction Shift (1/2) — Line 2: No usable direction-shift crossing on every line after track and detector support checks.
- Ridge Regression Correction (1/2) — Line 2: No compatible direction-shift prior and rider crop on every line.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

### [West Orange Path · 48/52 · 2019-10-16 10:15–10:30 · 1 Excel cyclists · cyclist #19](https://cyclescope-review.tail130b41.ts.net/#/job/f4280f0f76?rider=19)

- Automatic speeds · Track-Based Speed 12.90 mph, Direction Shift 12.59 mph, Ridge Regression Correction 13.20 mph, Before/After Classifier (Logistic Regression) 13.68 mph, Before/After Classifier (ResNet18) 15.10 mph, YOLO11n-Pose 13.97 mph.
- Saved manual crossing marks · 0/2.
- Original Bounding Box (1/2) — Line 2: The crossing falls in a detection gap. Use Track-Based Speed.
- Line-Strip Classifier (Logistic Regression) (1/2) — Line 2: The classifier did not return a supported before/after transition on every line.

