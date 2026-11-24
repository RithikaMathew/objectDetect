# Pixel interaction candidate fix — November 22, 2026

## Implemented result

Re-ran all 14 saved Pleasant Hill hour jobs. Broad time-bucket comparisons fell
from **9,931 displayed/unreviewed comparisons to 373 evidence-supported candidates**.
**9,558 unrelated comparisons are excluded.** All **88 calculated TTC values and
227 calculated PET values** were retained exactly (absolute difference <1e-10 s).
These counts describe exploratory image-space calculations, not validated physical
near misses or model accuracy. Every baseline pair was matched by job and track IDs.

The previous task explicitly requested diagnosis without code changes. Therefore
candidate pairing had not yet been fixed. `get_job` already recomputed analysis on
GET, and the browser's ready-job response was used directly. This was not primarily
a stale saved-analysis bug. Regression test now injects stale saved events and
verifies the API returns freshly filtered results. The frontend job GET explicitly
uses `cache: no-store`; Interactions has a Refresh interactions button. The current
API identifies this implementation as `pixel_pairing_v2`.

## Candidate eligibility, separate from metric formulas

- TTC: observed time envelopes must overlap; both tracks need eligible fits at an
  identical observed frame/PTS. Existing five-second swept-footprint calculations
  must predict simultaneous footprint overlap inside the unchanged yellow-line
  region. A coarse swept-envelope overlap alone is not enough. No new arbitrary
  pixel proximity radius was introduced. A pair with no predicted collision may
  still remain as a PET candidate and displays that TTC status explicitly.
- PET: real observed footprints must occupy common in-zone grid cells with
  sequential or simultaneous occupancy separated by at most the existing 10 s.
  Entry/exit boundary completeness remains a separate requirement for a calculated
  PET value. A real shared-area candidate with incomplete boundaries can remain
  for review as insufficient data. Simultaneous observations/velocity fits are
  not required for PET.
- The 10 s neighboring buckets remain an internal broad-phase index, never evidence
  that a comparison is a displayed candidate. Pairs failing both checks go only
  into exclusion diagnostics, not the unreviewed/near-miss candidate list.
- No interpolation, imputed observations, automatic ID merges or automatic class
  changes. Existing review decisions are preserved in stored audit state; obsolete
  unrelated comparisons are excluded from current derived results.

TTC status now distinguishes no_temporal_overlap from insufficient_data and
no_predicted_collision. PET exposes no shared conflict area separately from missing
entry/exit evidence and calculated approximate occupancy timing. Eligibility codes
and reasons are present in JSON and audit artifacts; per-video summary includes
candidate and excluded-pair counts.

## Before and after, all videos

| Pleasant Hill hour | Comparisons before | Candidates after | Calculated TTC before → after | Calculated PET before → after |
|---|---:|---:|---:|---:|
| Pleasant Hill noon-hour pilot 2019-11-12.mp4 | 125 | 1 | 0 → 0 | 1 → 1 |
| 00:00:00 | 11 | 1 | 1 → 1 | 1 → 1 |
| 01:00:00 | 19 | 1 | 0 → 0 | 1 → 1 |
| 06:00:00 · 2 study cyclists | 74 | 0 | 0 → 0 | 0 → 0 |
| 07:00:00 · 6 study cyclists | 439 | 8 | 3 → 3 | 8 → 8 |
| 08:00:00 · 6 study cyclists | 692 | 22 | 2 → 2 | 16 → 16 |
| 09:00:00 · 10 study cyclists | 1,393 | 23 | 5 → 5 | 16 → 16 |
| 10:00:00 | 389 | 6 | 2 → 2 | 2 → 2 |
| 13:00:00 | 137 | 1 | 0 → 0 | 1 → 1 |
| 14:00:00 · 4 study cyclists | 447 | 8 | 1 → 1 | 6 → 6 |
| 15:00:00 · 3 study cyclists | 572 | 8 | 8 → 8 | 7 → 7 |
| 16:00:00 · 15 study cyclists | 4,511 | 224 | 45 → 45 | 126 → 126 |
| 17:00:00 · 3 study cyclists | 1,070 | 69 | 20 → 20 | 41 → 41 |
| 21:00:00 | 52 | 1 | 1 → 1 | 1 → 1 |

The 16:00 baseline includes all 4,511 comparisons, even those beyond the old
2,000-row UI cap. Final candidate counts are below that display cap for every job.
Full before/after table: `before_after.csv`. Every decision for all 9,931 pairs,
with original point counts, intervals, separations, new eligibility flags and
reasons: `all_pair_decisions.csv`. No excluded calculated value was hidden or lost.

## Exact requested person #3 check, 08:00

The 08:00 job `16f2efafd3` changed from **692 to 22** candidates. Person #3 has 2 remaining candidates with independently supported PET evidence. None of
#1249–1259 remains. All eleven have no temporal overlap with #3 and zero shared
occupied cells. They end this many seconds before #3 begins:

| Vehicle | Earlier by (s) | TTC exclusion | PET exclusion |
|---|---:|---|---|
| #1249 | 8.575 | no_temporal_overlap | no_shared_conflict_area |
| #1250 | 7.508 | no_temporal_overlap | no_shared_conflict_area |
| #1251 | 8.075 | no_temporal_overlap | no_shared_conflict_area |
| #1252 | 7.007 | no_temporal_overlap | no_shared_conflict_area |
| #1253 | 6.506 | no_temporal_overlap | no_shared_conflict_area |
| #1254 | 6.006 | no_temporal_overlap | no_shared_conflict_area |
| #1255 | 5.539 | no_temporal_overlap | no_shared_conflict_area |
| #1256 | 5.339 | no_temporal_overlap | no_shared_conflict_area |
| #1257 | 4.705 | no_temporal_overlap | no_shared_conflict_area |
| #1258 | 4.471 | no_temporal_overlap | no_shared_conflict_area |
| #1259 | 4.571 | no_temporal_overlap | no_shared_conflict_area |

Two different pairings remain for person #3: **#1277 and #1280**. Each has observed
shared-cell occupancy yielding sampled PET 0 s, but no simultaneous usable vehicle
velocity fits. They are PET-supported candidates, not TTC candidates. The image
`example_16f2efafd3_3-1277.png` shows that the supposed car box covers the same
walking-person area as #3; this appears to be a duplicate/misclassified proposal,
not an actual car interaction. #1280 requires the same identity/class review.
The filter preserves genuine input evidence but cannot certify detector classes.
No automatic relabeling/merging was performed. These two examples make the remaining
human-review task concrete instead of claiming the physical near misses are proven.

## Remaining statuses and reasons

These statuses are per metric on the retained pairs. A pair needs support for
only one metric, so a PET candidate can legitimately say “no temporal overlap”
for TTC. Conversely a TTC prediction can exist without observed shared occupancy.

TTC: calculated: 88, no_predicted_collision: 40, no_temporal_overlap: 81, insufficient_data: 164.

PET: calculated: 227, insufficient_data: 125, no_shared_occupancy: 21.

Excluded pair combinations:

| TTC condition / PET condition | Count |
|---|---:|
| no_temporal_overlap / no_shared_conflict_area | 7,469 |
| insufficient_velocity_fits / no_shared_conflict_area | 1,215 |
| no_predicted_collision / no_shared_conflict_area | 796 |
| no_temporal_overlap / shared_area_outside_window | 73 |
| insufficient_velocity_fits / shared_area_outside_window | 3 |
| no_predicted_collision / shared_area_outside_window | 2 |

## Continuity and fragmented tracks

No production continuity threshold changed. The existing 8×8 px Pleasant Hill grid,
15%-height footprint band, five-second TTC horizon, ten-second PET window,
0.10-second minimum fit span, minimum sample count, strict missing-frame split,
0.20-second maximum observation gap, yellow-line geometry and 25-foot crossing
speed formulas remain unchanged. Calibrated TTC/PET dispatch and formulas are
unchanged; synthetic regression tests cover that branch and speed preservation.

A read-only continuity experiment demonstrates what is possible without inventing
frames: grouping the same observed points solely by the existing 0.20 s timestamp
gap would increase #3's fit count from 164 to 189. Among 421 paired 08:00 vehicle IDs,
zero-fit tracks would fall from 168 to 134. The experiment produces fit counts only,
no altered candidate metrics or labels. This does not fix nonoverlapping unrelated
pairs. Adopting it would change the continuity rule and needs separate validation;
it is not enabled here. Full evidence: `continuity_review.json`.

141 of those 421 vehicle IDs have at most three real observations. Some short IDs
could be fragmentation or missed detections, but ID adjacency is not identity
proof. No IDs were merged. The existing pipeline processes decoded frames; changing
X-CLIP score stride does not fill missing vehicle observations.

## Visual examples and limits of “genuine”

Preserving all prior calculated values confirms the pairing filter did not remove
any previously supported numeric TTC/PET result. It does NOT establish that every
input class, identity or assumed footprint is correct. Visual inspection exposed
important residual errors:

- `example_16f2efafd3_10-2758.png`: pair #10/#2758 retains PET 0.4671335 s. However,
  the cyan box labeled car #2758 appears to cover a cyclist on the path. This is
  image-space occupancy support with an apparent class error, not evidence of a
  cyclist–car near miss. Five-second excerpt: `examples/16f2efafd3_10-2758.mp4`.
- `example_16f2efafd3_12-2758.png`: zero-time proxy overlap is retained. It requires
  checking the #2758 class and whether these IDs refer to the same rider. No merge
  or class correction was guessed.
- `example_d01631903d_3-538.png`: TTC 1.138053 s is preserved, but the saved “car”
  box appears to cover a small object in the grass rather than a vehicle. This
  demonstrates how a numerically supported prediction can still be false when
  its object labels/motion are wrong. Five-second excerpt:
  `examples/d01631903d_3-538.mp4`.

I cannot honestly certify these as genuine physical near misses. The source frames,
contact samples, footprint proxies and clips are included for human verification.
No footage or labels were fabricated. Remaining class errors should be reviewed
before drawing safety conclusions; the candidate filter deliberately does not
silently relabel the detector's outputs.

## Live verification

Using real local GETs, the browser loaded 08:00 with 22 candidates and no #3/#1249–1259
pairs. It verified displayed IDs, selected timestamp, calculated value, and the
Go to interaction video seek for #10/#2758. The event frame 72385 maps to decoded
presentation timestamp 2415.248578 s. Refresh interactions re-requested the current
API and returned the same filtered count. All non-GET browser requests were blocked;
zero mutations occurred. Screenshot: `live_08h_interface.png`.

Validation: 170 Python tests passed, production frontend build passed, mocked
interaction-status browser test passed, and the real 08:00 browser check passed.
The real 14-video before/after audit asserted preservation of every prior
calculated TTC/PET value at <1e-10 s tolerance. No new GPU inference was needed.
