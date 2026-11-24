# Pleasant Hill pixel TTC/PET diagnostic — November 22, 2026

Read-only audit of real saved tracks. No application code, thresholds, annotations,
classes, IDs or review decisions changed. The existing timestamp helper may create
its derived presentation-time cache. Tables/plots below are diagnostic artifacts.

## Findings

The primary problem is overly broad candidate generation, not wholesale absence of
trajectories. In the 08:00 job `16f2efafd3`, 515 of 692 pairs do not overlap in time
at all, and another 15 have overlapping time envelopes but no common observed
frame. Person #3 itself has 194 observed points and 164 velocity fits. Its six
vehicle pairings #1249–1254 precede its first observation by 6.006–8.575 seconds.
These comparisons are not evidence of nearby interactions.

Across 14 Pleasant Hill videos the unchanged production pairing logic selects
9,931 comparisons. The website displays at most 2,000 per video; this audit includes
all 4,511 comparisons for the 16:00 video, even those omitted by that display cap.
Results: TTC 9,005 insufficient, 838 no predicted collision, 88 calculated;
PET 9,579 no shared occupancy, 125 insufficient, 227 calculated. These are exploratory
pipeline outputs, not validated physical conflicts or accuracy scores. Of all
comparisons, 7,623 have disjoint observed time envelopes. 7,988 have no identical
observed frame. 9,501 have zero shared occupied cells; 6,334 comparisons have an
empty in-zone occupancy set for at least one track.

## TTC sampling and thresholds

The model stack saved in these jobs is RT-DETR + ByteTrack + X-CLIP, rather than
YOLO tracking. The pipeline reads and increments every decoded frame. Both vehicle
and person trajectory rows are emitted per detected/tracked frame. The pipeline's
`--stride` controls X-CLIP scoring eligibility, not trajectory frame subsampling.
Explicit person coasting rows have `coasted=1` and are correctly excluded.

Decoded presentation timestamps are used. The normal sampling step is approximately
0.033367 seconds at 29.97 fps. Three adjacent points span 0.066734 s, so the combined
`>=3 samples AND >=0.10 s span` rule effectively needs four points (0.1001 s).
This is compatible with full-rate tracks, but many vehicle IDs are too brief.
Among 421 unique vehicle IDs paired in the 08:00 video, 141 have at most three
observed points and 168 produce zero velocity fits.

There is a separate strict continuity rule in `samples`: every nonconsecutive
observed frame starts a new run, as does any time gap above 0.20 s. Therefore one
missing frame at this rate (0.0667 s between observations) resets the fit despite
being below 0.20 s. This is conservative by design but stronger than the time-gap
threshold alone. No velocities are fitted through these gaps.

Person #3: UI frames 34168–34381, PTS 1140.073400–1147.180511 s; 194 real observations,
78 excluded rows (coasted), 11 runs, longest run 45 points / 1.468133 s. Its observed
frame-increment histogram is {1:183, 2:8, 3:1, 11:1}; median gap 0.033367 s and maximum
gap 0.367033 s. It has 164 eligible velocity fits. Insufficient TTC for the six
listed cars is NOT caused by this person's lack of observations.

08:00 TTC breakdown:

| Condition | Pairs |
|---|---:|
| No temporal overlap | 515 |
| Time ranges overlap, but no common observed frame | 15 |
| Common observed frames, at least one track has no usable velocity fit | 70 |
| Both have fits, but none at the same observed frame | 21 |
| Valid fits; no predicted footprint overlap in zone within 5 s | 69 |
| Calculated image-space TTC | 2 |

## Person #3 and vehicles #1249–1254

All six have **zero simultaneous observed frames, zero simultaneous velocity fits,
and zero shared occupied cells**. Distances below compare observed path contact
centers across different times, NOT instantaneous separation, clearance or metres.

| Vehicle | Real points | Velocity fits | In-zone points | Ends before person starts (s) | Minimum path-center distance (px) | Observed frame increments |
|---|---:|---:|---:|---:|---:|---|
| #1249 | 2 | 0 | 0 | 8.575 | 239.3 | {"1": 1} |
| #1250 | 24 | 12 | 16 | 7.508 | 195.0 | {"1": 19, "2": 3, "3": 1} |
| #1251 | 3 | 0 | 3 | 8.075 | 262.3 | {"1": 2} |
| #1252 | 17 | 9 | 17 | 7.007 | 190.1 | {"1": 14, "2": 2} |
| #1253 | 17 | 9 | 9 | 6.506 | 171.3 | {"1": 14, "2": 1, "3": 1} |
| #1254 | 8 | 1 | 0 | 6.006 | 253.6 | {"1": 5, "2": 1, "3": 1} |

The vehicle #1251 has three points spanning only 0.066734 s and cannot meet the
0.10-second criterion. #1249 has two points spanning 0.033367 s. #1250/#1252/#1253
have 12/9/9 fits respectively; they still cannot yield TTC with #3 because none is
at the same time as #3. #1254 has one fit and no in-zone observed footprint.

## PET spatial evidence

At 720×480 resolution the grid cells are 8×8 pixels. Footprints are detected box
width × 15% of box height, centered on bottom-center contact proxies. For person
#3 the median proxy is 56.6×11.055 pixels. The six vehicle proxies have median
heights approximately 2.665–7.994 pixels, with widths 31.7–133.2 pixels.

#3's contact Y range is 280.0–331.3. Across these six vehicle tracks, contact Y
ranges from 23.4–119.0: the paths occupy different bands of the image, separated
by the grass between the path and roadway. The plotted real observations do not
show a shared crossing area. Four vehicles have in-zone points but no cells shared
with #3; #1249 and #1254 have no in-zone occupied cells at all. Even their minimum
asynchronous contact-center distances are 171–262 pixels.

This is not evidence that 8-pixel cells are too fine. Enlarging cells to combine
these disjoint paths would fabricate a shared conflict area. The shallow footprint
is an unvalidated heuristic and can miss some true physical footprints, especially
with perspective or unusual poses; there is no evidence it explains these six
nonintersecting paths. PET also does not connect sampled footprints along missing
track intervals. Some genuine crossings could consequently remain unobserved.

08:00 PET breakdown: 352 comparisons have at least one empty in-zone occupancy set;
317 more have nonempty but disjoint cell sets; one has shared cells without supported
occupancy within the 10-second window; six have truncated/missing entry or exit
boundaries; 16 yield calculated exploratory sampled occupancy values.

## Pair generation and zone verification

Production pairs candidates by 10-second time buckets. A vehicle is registered in
its first-through-last buckets plus one on each side. Subjects query all their
buckets. No exact temporal-gap check or spatial proximity/swept-path prefilter is
applied before a comparison is listed. Across these files that admits gaps as
large as 19.753 seconds. #3 alone is compared with 51 vehicles. The word “candidate”
therefore currently means a broad comparison, not an actual nearby encounter.

The zone polygon is mathematically correct for the selected two extended lines:
(290.743,0), (471.664,0), (638.115,480), (23.134,480). Its area is approximately
191,017 px², or 55.27% of the image. At Y=100, its X bounds are 234.991–506.342;
at Y=300 they are 123.487–575.696. It includes the sidewalk, intervening grass,
and part of the roadway, as intended by this extended-strip definition. The
25-foot reference does not establish a physical road-plane mapping for this
whole strip.

The subject must have an observed footprint touching the zone. PET occupancy is
clipped to the zone and predicted TTC overlap must touch the zone. However,
vehicles need not have observed in-zone points to be listed as comparisons. Keeping
an outside vehicle may make sense if it can enter the zone in the TTC prediction,
but the current broad pairing does not require that plausible entry. It also lists
PET comparisons where no in-zone vehicle occupancy exists. Zone construction is
not reversed; candidate/eligibility filtering is incomplete.

## Recommendations — not implemented

1. Separate TTC and PET eligibility before displaying a candidate. For TTC require
   simultaneous observed velocity fits and a plausible predicted in-zone encounter.
   For PET allow sequential passage, but require spatially shared in-zone footprint
   support and an exact allowed time separation. Do not impose simultaneous frames
   on PET.
2. Report “not eligible: no temporal overlap” separately from “insufficient velocity
   observations.” The present TTC message conflates these very different causes.
   Keep no-predicted-collision distinct from both.
3. Preserve the current thresholds until a documented continuity study is complete.
   Evaluate fitting to real nonconsecutive observations across short known gaps
   with explicit uncertainty; that need not invent observations. Do not simply
   lower the sample/span requirement to obtain more numbers.
4. Review short vehicle IDs/fragmentation with source clips. Some have only 1–3 real
   detections. Current RT-DETR inference already processes each decoded frame; an
   X-CLIP stride change will not recover those missing detections. Study detector
   misses and identity breaks before deciding whether reprocessing is worthwhile.
5. Validate the image-footprint model on genuinely crossing pairs. Do not enlarge
   footprints or grid cells until separate sidewalk/road trajectories overlap.
   Parallel separated passes may legitimately have neither collision TTC nor PET;
   proximity/passing metrics describe those cases more directly.

## Files and interpretation

- `all_pairs.csv`: all 9,931 comparisons, including non-calculated outcomes and
  comparisons beyond the UI cap.
- `failed_pairs.csv`: 9,867 pairs with at least one non-calculated TTC/PET result.
- `track_sampling.csv`: per-track sampling/continuity/footprint diagnostics for
  5,626 job/track identities participating in comparisons.
- `summary.json`: per-video and aggregate result counts, zone polygons and PTS
  intervals. These counts are snapshots of current labels/IDs, not benchmark scores.
- `person3_zone_and_timeline.png`: actual frame, observed contact paths and a timeline.

Every pair CSV row includes observed/excluded point counts, frame increment
histograms, median/max time gaps, first/last frames and PTS, run lengths/spans,
velocity-fit counts, simultaneous observed frames/fits, temporal overlap or gap,
minimum simultaneous pixel-center separation when observable, minimum asynchronous
path-center separation, in-zone point/cell counts, shared cells and exact blocking
condition. Empty simultaneous distance means no simultaneous observations; it is
not zero. All CSV frame numbers use the UI's zero-based convention; source trajectory
CSV frames are one-based. Asynchronous path distance is not a collision metric.

Production source references:
- samples/continuity: `cyclescope/service/pixel_interactions.py:93–119`
- velocity fit eligibility: `cyclescope/service/pixel_interactions.py:123–138`
- occupancy/PET: `cyclescope/service/pixel_interactions.py:164–219`
- pair selection: `cyclescope/service/pixel_interactions.py:267–281`
- per-frame trajectory generation: `vision3/best/test_colonial/code/xclip_overlay_v19_colonial.py:1212,1305,1334,1408`
