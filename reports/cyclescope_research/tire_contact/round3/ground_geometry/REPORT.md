# Development ground-geometry audit

All 122 development videos were checked. Each site used one consistent 720 × 480 gate. No holdout video, prediction, or scoring annotation was used.

## Geometry available

| Site | Development videos | Saved gate | Independent measured path landmarks | Learned calibration | Car support vs. gate, image y |
| --- | ---: | ---: | --- | --- | --- |
| Pleasant Hill Path | 11 | 25 ft | None found | Image-to-road H, 22 car tracks and 170 boxes | Support 15–101 px, gate 255–342 px |
| Rinehart Path | 70 | 30 ft | None found | Image-to-road H, 21 car tracks and 172 boxes | Support 14–86 px, gate 248–406 px |
| West Orange Path | 41 | 29 ft | None found | Image-to-road H, 25 car tracks and 356 boxes | Support 44–175 px, gate 253–416 px |

The Path workbook repeats the same gate length at each site (41, 25, and 25 rows respectively). Repetition supplies no independent pavement baseline. Camera pins and image-only boundaries supply no measured image-to-ground point pairs.

All three learned matrices are full rank and can project pixels onto the learned road plane. Every gate endpoint and sampled gate point lies outside the car-track support hull. The records explicitly flag road-to-path transfer as unverified. A path-specific homography is feasible if the trail section is approximately planar and surveyed correspondences are collected.

Sources: [timing gate registry](../../../../../cyclescope/config/timing_gates.json), [archived learned mappings](../../../../../manual/analysis/final_batch_export.json), [West Orange calibration record](west_orange_calibration.json), [NAVER CCTV method](https://github.com/naver/cctv/blob/main/README.md).

## Gate scale check

Intersected both stripes at the middle image row of their shared vertical span, then projected the endpoints with the archived homography. The original speed estimator treats projected coordinates as metres. Signed error is projected distance minus nominal distance, divided by nominal distance. A scalar then aligns the middle transect with the recorded gate distance. Four other image rows across the same stripes test sensitivity to transect choice.

| Site | Nominal gate | Original learned projection | Signed error | Scale multiplier | Fitted gate error | Other transects vs. nominal after scaling | Independent distance error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Pleasant Hill Path | 25 ft | 28.17 ft | +12.7% | 0.8876 | 0.0% | −0.47% to +0.54% | Unavailable |
| Rinehart Path | 30 ft | 38.17 ft | +27.2% | 0.7859 | 0.0% | −1.17% to +1.37% | Unavailable |
| West Orange Path | 29 ft | 40.45 ft | +39.5% | 0.7169 | 0.0% | −1.44% to +1.95% | Unavailable |

The fitted gate matches by construction. The other transects reuse the same stripes and nominal distance. Their small spread supports local consistency, while scale transfer away from the gate and from road to path remains unverified. None of the sites demonstrated independent scale error under 10%. No trajectory speeds or trajectory-agreement triage metrics were computed.

## Measurements needed

Record pixel coordinates on an unchanged native-resolution frame and surveyed local ground coordinates for at least four non-collinear pavement points per site, preferably six or more. Span the operating portion of the trail in both dimensions. Hold out at least two separately measured segments from the fit, ideally one longitudinal and one cross-path or diagonal. Record exact endpoints, measurement uncertainty, date, and any road-to-path elevation change or grade break.

- **Pleasant Hill Path.** Survey identifiable path-edge or seam corners near each stripe, on both trail edges. Hold out a longitudinal segment beyond the 25-ft zone and a width at a different depth.
- **Rinehart Path.** Survey seam or edge intersections at separated depths on both sides of the path. Hold out one segment near the image-left crossing and another farther along the trail. Use points inside the image when a physical endpoint is clipped.
- **West Orange Path.** Identify pavement or seam corners on both edges in daylight. Survey the gate-area trail plane and an extra longitudinal segment, with a separate width or diagonal check. Measure curb or grade height if reusing the road calibration.

[Per-site projection coordinates and calibration evidence](audit.json) · [Reproduction script](audit.py)
