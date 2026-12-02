Proceed with the practical implementation stages from PLAN.md and RESEARCH_BRIEFING.md.

I want to improve the reliability of CycleScope's TTC and PET calculations using our existing single-camera historical CCTV footage. Do not unnecessarily redesign the website or replace the entire detection and tracking pipeline.

**Phase 1 — Implement now**

- Provide specific reasons why TTC or PET cannot be calculated for each interaction, rather than displaying only "not enough observations."
- Identify short tracks, missing frames, interrupted trajectories, insufficient velocity observations, and possible duplicate or fragmented tracking IDs.
- Flag suspicious tracks for human review without automatically merging or deleting them.
- Make the interaction review show the exact frame and timestamp responsible for the reported TTC or PET value.
- Clearly distinguish TTC = 0 caused by overlapping estimated footprints from a verified physical collision.
- Preserve the existing bulk review functionality.
- Keep the website interface simple. Place technical diagnostics inside expandable details.

**Phase 2 — Improve PET reliability**

- Investigate and test the proposed PET occupancy-episode aggregation method so that repeated occupancy of neighboring grid cells does not produce misleading results.
- Fix the calibrated PET eligibility logic so that valid sequential passages can be evaluated even when the two objects are not visible simultaneously.
- Test ordinary following, crossing paths, repeated passages, simultaneous overlap, missing observations, and unrelated objects.
- Compare the proposed results against the existing implementation before making any new calculation method the default.
- Preserve legacy results and identify which calculation version produced each result.

**Phase 3 — Controlled experiments only**

Experiment with the following using existing saved trajectories and representative footage:

- Trajectory smoothing to reduce noisy movement estimates.
- More reliable ground-contact point estimation.
- Alternative footprint sizes and geometry.
- Velocity estimation for short or interrupted tracks.
- Tracking improvements for fragmented or incorrect IDs.

Compare each experiment against the existing baseline independently. Do not automatically enable these changes in production.

Do not assume that smoother trajectories or more calculated TTC/PET values necessarily mean greater accuracy.

**Important restrictions**

- Preserve all existing manual annotations, review decisions, and two-click speed corrections.
- Do not change yellow-line speed calculations.
- Do not invent camera calibration or physical distances.
- Do not interpolate missing observations in the production calculations without validation.
- Do not introduce arbitrary near-miss thresholds.
- Do not classify image-space overlap as a confirmed physical collision.
- Do not assume that findings from the 22 replayed pairs apply to every video.
- Do not replace RT-DETR, ByteTrack, or X-CLIP at this stage.

**Testing and reporting**

Run the existing test suite and add regression tests for the new changes. Evaluate the changes across the available 14 Pleasant Hill videos where feasible using saved tracking data.

Report:

1. What was implemented.
2. What was tested experimentally.
3. Before-and-after TTC/PET results.
4. Which interactions changed and why.
5. Whether any existing annotations or speed results were affected.
6. What still requires manual validation or camera calibration.

Update HANDOFF.md and RESEARCH_BRIEFING.md with the findings.

Proceed with implementation, not just another research plan. Stop before promoting any unvalidated experimental calculation into the default production pipeline.