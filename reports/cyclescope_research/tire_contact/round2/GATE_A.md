# Tire-contact timing round 2 — Gate A

Coverage and label counts describe the fixed dataset. All performance numbers below are exploratory development results. The pilot scored the holdout once. This round has not scored it. The split still contains 122 development and 31 holdout videos.

## Playback and crop coverage

Decoded the existing playback clips using zero-based frame indices. Of 56 marked videos without local clips, 56 were readable on HiPerGator. The inventory lists the original source archive separately from the playback path. Only extracted crops, audit stills and manifests were transferred. A mark counts as covered if at least one geometry-window crop exists.

| Site | Split | Total marks | Before | After | Crop at click frame |
| --- | --- | ---: | ---: | ---: | ---: |
| Pleasant Hill Path | development | 25 | 14 | 14 | 13 |
| Pleasant Hill Path | test | 2 | 1 | 1 | 1 |
| Rinehart Path | development | 172 | 26 | 133 | 127 |
| Rinehart Path | test | 56 | 8 | 49 | 48 |
| West Orange Path | development | 56 | 45 | 45 | 44 |
| West Orange Path | test | 12 | 11 | 11 | 10 |
| **Total** | | **323** | **105** | **253** | **243** |

[Playback inventory](playback_inventory.csv) · [Crop sample manifest](crop_samples.json)

Alignment sample: 20 of 20 requested development frames decoded. 0 decoded timestamps differed from the saved timestamp by more than half a frame or lacked a saved timestamp. Visual inspection found clear front-tire examples, including marks #174 and #139. At marks #0 and #109 the relevant area is clipped at the left edge, and #12 has headlight glare. For these cases the playback index agrees with saved PTS, while the precise contact position remains uncertain.

70 marks still lack a geometry-window crop. Available playback alone cannot recover a crop when the track lacks a supported box sequence or crossing anchor.

[Alignment sheet 1](alignment_01.jpg) · [Alignment sheet 2](alignment_02.jpg)

## Stored and coordinate-assigned line IDs

The audit shows 71 changed marks and 20 unchanged controls. 91 audit frames decoded. Both timing lines and the saved click are overlaid. The assignment rule stays frozen pending review.

| Site | Changed / total |
| --- | ---: |
| Pleasant Hill Path | 1 / 27 |
| Rinehart Path | 38 / 228 |
| West Orange Path | 32 / 68 |

| Estimated direction | Changed / total |
| --- | ---: |
| indeterminate | 0 / 2 |
| towards line 1 | 71 / 121 |
| towards line 2 | 0 / 200 |

All 71 changes are in the **towards line 1** direction. This pattern is consistent with click order being stored as line order for some reverse-direction riders.

Changes appear across 30 videos. The largest counts are `64c1071e31` (8), `0d4f91eab1` (4), `2c2200c4c0` (4), `ba60337466` (4), `01b7c3f03b` (2).

[Line audit sheet 1](line_audit_01.jpg) · [Line audit sheet 2](line_audit_02.jpg) · [Line audit sheet 3](line_audit_03.jpg) · [Line audit sheet 4](line_audit_04.jpg) · [Line audit sheet 5](line_audit_05.jpg) · [Line audit sheet 6](line_audit_06.jpg) · [Line audit sheet 7](line_audit_07.jpg) · [Line audit sheet 8](line_audit_08.jpg)

[Per-mark assignment audit](line_assignment_audit.csv)

## Exploratory development baseline comparison

| Method | Predicted marks | Signed frame bias | Frame MAE (95% video bootstrap CI) | Within ±2 | Rider pairs | Speed MAE (95% video bootstrap CI) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stored line | 141/251 | 5.24 | 20.55 [15.41, 26.31] | 8.5% | 27 | 1.30 [0.99, 1.63] |
| Coordinate line | 141/251 | 4.85 | 4.89 [4.32, 5.51] | 14.9% | 27 | 1.30 [0.99, 1.63] |
| Stored line, common marks | 130/130 | 4.75 | 17.23 [12.17, 22.25] | 9.2% | 27 | 1.30 [0.97, 1.66] |
| Coordinate line, common marks | 130/130 | 4.75 | 4.80 [4.22, 5.36] | 13.8% | 27 | 1.30 [0.97, 1.66] |
| Global time shift | 141/251 | 0.03 | 2.44 [2.03, 2.89] | 59.6% | 27 | 1.30 [0.99, 1.63] |
| Per-site time shift | 141/251 | 0.21 | 2.54 [2.08, 3.05] | 56.7% | 27 | 1.30 [0.99, 1.63] |
| Travel-direction point shift | 150/251 | -0.25 | 1.56 [1.29, 1.82] | 70.0% | 32 | 0.78 [0.52, 1.05] |

The full development fit subtracts 4.85 frames globally. The fitted direction shift uses 40% of box width along travel. The shift rows above use out-of-fold predictions. Intervals resample videos with all their marks and riders.

The global shift nearly removed signed timing bias. Applying the same shift to both crossings leaves the time between them essentially unchanged. The direction-aware point shift improved both timing and speed agreement in development. The number of predicted riders varies by method.

[Baseline metrics and frozen parameters](development_baselines.json)

## Limitations and gate

70 saved marks belong to holdout videos. Their coverage may be reported here. Their crossing errors are reserved for the final evaluation. Rithika confirmed that she marked the crossings independently without seeing the automatic predictions. The experiment covers three camera sites and annotated crossings, and repeat reviewer speed measurements are unavailable.

Gate A preceded retraining and the final holdout evaluation. The later physical-ID standardization is recorded in the round 2 results.
