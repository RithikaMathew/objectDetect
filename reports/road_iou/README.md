# CycleScope road segmentation audit

**The workbook-priority change produced no measurable IoU change.** Earlier changes to grass and lane processing improved Edgewater but reduced overlap on several path cameras. Treat these as diagnostic comparisons against saved annotations. The small sample and uncertain annotation independence preclude a claim of general accuracy.

[Interactive overlays](overlays.html) · [Frame inventory](frames.csv) · [All pixel counts](scores.csv) · [Location scores](location_summary.csv)

## Scope and scoring

The audit scanned saved camera profiles and local job states. Six named camera locations had usable reference polygons. A separate Colonial upload in Other videos had a main road annotation. Other locations lacked usable saved labels. Repeated profile revisions and shared copies in job states were counted once. The Colonial upload was scored independently of Colonial North.

The primary comparison uses the original camera JPEG at each named site except Pleasant Hill. Its source belongs to the reserved test split, so the comparison averages two development stills using the same camera profile. For the Colonial upload, the service's one-second JPEG extraction was reproduced in memory. The remaining six non-test cached stills are sensitivity checks, excluded from the main averages. The overlays contain all 14 frames. Different recording conditions or camera movement can affect transferred references.

Each mask is the union of all polygons in one class, rasterized at native resolution with OpenCV and integer-truncated vertices as in the existing check. Road includes Travel lane and main road. Path includes Shared-use path. IoU is intersection pixels divided by union pixels. Missing predictions score zero when labeled. Blank reference classes are unscored, since absent labels may be incomplete. This cannot measure false positives on unannotated classes. Each labeled site–class pair gets equal weight after averaging multiple primary frames within a site.

## Current IoU by location

| Camera | Road | Grass | Sidewalk | Shared-use path | Bike lane |
|---|---:|---:|---:|---:|---:|
| Aloma Path | 45.3% | 67.8% | — | 56.6% | — |
| Baxter | 90.0% | — | — | — | — |
| Colonial upload | 59.3% | — | — | — | — |
| Edgewater N | 69.7% | — | 34.3% | — | 58.7% |
| Pleasant Hill Path | 11.8% | 37.5% | — | 28.8% | — |
| Rinehart Path | 88.4% | 67.2% | — | 63.1% | — |
| West Orange Path | 0.0% | 55.5% | — | 23.3% | — |

## Comparing versions

| Facility | Sites | Original rules | Before Excel priority | Current | Current without timing lines |
|---|---:|---:|---:|---:|---:|
| Road | 7 | 58.8% | 52.1% | 52.1% | 47.1% |
| Grass | 4 | 70.6% | 57.0% | 57.0% | 46.0% |
| Sidewalk | 1 | 26.6% | 34.3% | 34.3% | 34.3% |
| Shared-use path | 4 | 51.3% | 42.9% | 42.9% | 0.0% |
| Bike lane | 1 | 0.0% | 58.7% | 58.7% | 58.7% |
| All 17 labeled pairs | | 54.5% | 50.4% | 50.4% | 35.7% |

The original and previous rules were reconstructed from the previous code using identical images, weights, gates and workbook inputs. Archived executables were unavailable. The original broad green-mask replay reproduces all ten published rounded scores for Aloma, Baxter, Rinehart and West Orange. On these ten pairs alone, mean IoU fell from 70.5% to 55.7%. Across all 14 frames the immediate predecessor and current version returned identical IoUs. Sorting a proposal first does not change its boundary.

## What is automated

The deployed NVIDIA SegFormer-B0 Cityscapes checkpoint produces a semantic mask from a 768 × 512 RGB input. Scores are resized to native dimensions before choosing each pixel's class. The service loads fixed weights in evaluation mode and runs inference only. No additional CycleScope training or fine-tuning was performed for these changes or this evaluation. The SHA-256 of the cached checkpoint matched the pinned value 027ed78d8ff9c535df5a66361c92b9673cca3cb923cbeb8c5802385b6b93194c.

* **Road and sidewalk** start from the network's road and sidewalk labels. A travel-lane polygon can cover several motor lanes.
* **Grass** requires terrain plus green color after smoothing and morphological opening. Other terrain remains Terrain. Broad grass between roadway bands can become Median. The old rule could overwrite road pixels with grass. Removing it can reconnect road and path pavement.
* **Bike lane** requires a facility hint from Excel, or the location name when Excel is unavailable. The near-side rule looks for at least four aligned elongated white marks spanning over half the image width. It fits a line, requires at least 65% road pixels just below it and follows neutral pavement toward the near edge. Solid white boundaries, loss of pavement support and the bottom image margin stop expansion. Vegetation and grass are excluded. Median strip height must be between 4% and 45% of image height. Parking, shoulders and turn lanes can look similar.
* **Shared-use path and fallback bike lane** use an unambiguous facility hint and the mean position of the timing-line endpoints. The service joins road and sidewalk pixels into a paved mask, opens it with a 13 × 13 kernel and relabels the connected component containing that point if it covers less than half the frame. The timing lines locate the facility. They do not trace its edges. If the marking rule already found a bike lane, the fallback is skipped.
* Each class gets a 7 × 7 closing operation. External contours covering less than 0.8% of the frame are discarded. Remaining contours are simplified. Small strips and holes may be lost.

No road polygon was supplied to inference or manually repaired before scoring. With neither facility hints nor timing lines the image pipeline averaged 30.9% over the 17 pairs and returned no bike-lane or shared-use path class. With facility hints and no gates it averaged 35.7%. The main 50.4% result includes saved timing geometry where available. It measures automatic drafting with setup information. A post-correction accuracy score would require independent reference drawings.

## Review priorities

1. **West Orange** had zero road overlap on both available frames. On the primary frame the path proposal covers 83.1% of the annotated road. The older road score was 66.9%. Inspect the connected component before accepting a path.
2. **Pleasant Hill** road scored 0% and 23.6% on its two alternate frames. Path scored 57.5% and 0%. Check alignment before attributing the entire difference to the model.
3. **Edgewater** had about 98.5% bike-lane reference coverage but only 59.3% precision. The proposed strip was too wide overall. The sidewalk proposal covered 21,095 pixels against 7,788 reference pixels. Review both boundaries. Six of 14 bike-lane vertices and nine of 18 sidewalk vertices exactly match a suggestion. This is consistent with AI-assisted editing. Saved profiles lack per-vertex provenance, so neither class has demonstrated independent validation.
4. **Rinehart** path scored 63.1% on its main frame but zero on three of four extra frames. Grass also scored zero on three extras. A single favorable still is insufficient evidence for unattended use.

The thresholds in the current implementation are heuristic. No validated IoU cutoff defines acceptance. Review difficult boundaries and obtain independent drawings across more cameras before claiming deployment accuracy.

## Reproduction

Run `cyclescope/.venv/bin/python reports/road_iou/evaluate.py` and then `python3 reports/road_iou/summary.py` from the repository root. Outputs use the local profiles and model code at runtime. The audit verified unchanged hashes for the camera profiles and standalone job state. The profile hash was 82d2b1a06435703512e9a13320c9c2e0f15ed7142037064df1a7ac4bef8c6727.
