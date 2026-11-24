I'm still seeing person #3 paired with cars #1249–1259, with TTC showing "insufficient data" and PET showing "no shared occupancy."

Your previous diagnostics confirmed that several of these pairs have no temporal overlap and are spatially separated.

Please investigate why these unrelated pairs are still appearing.

1. Verify whether the candidate-pairing fixes were actually implemented in the code currently running.
2. Check whether the website is displaying old saved interaction results instead of recalculated results.
3. Ensure TTC candidates require overlapping observation times and plausible spatial proximity.
4. Ensure PET candidates require evidence of shared spatial occupancy, allowing sequential passage within the existing 10-second window.
5. Exclude unrelated pairs from the displayed near-miss candidate list rather than showing them as unreviewed candidates.
6. Verify that the website displays the correct object IDs, timestamps, and calculated results.

Please test the actual Pleasant Hill 08:00 video and confirm whether person #3 is still paired with vehicles #1249–1259. Report exactly why any of these pairs remain.

Do not change the existing TTC/PET thresholds or invent missing tracking observations. Fix the candidate-generation or stale-results issue first, then verify the updated interface.

Based on your diagnostics of all 9,931 Pleasant Hill comparisons, please implement the recommended fixes to the pixel-based TTC/PET pipeline.

1. **Fix candidate pairing first.** For TTC, require overlapping observation times and plausible spatial proximity within the yellow-line monitoring zone. For PET, allow sequential observations but require supported shared spatial occupancy within the existing 10-second window.

2. Do not pair unrelated objects simply because they fall within neighboring 10-second buckets. Exclude pairs with no relevant spatial or temporal relationship from the interaction candidate list.

3. Separate TTC and PET eligibility. A pair that cannot support TTC may still support PET.

4. Improve status messages to distinguish:
   - No temporal overlap
   - Insufficient observations or velocity fits
   - No predicted collision
   - No shared conflict area
   - Valid approximate TTC/PET

5. Investigate fragmented vehicle tracks and short observation sequences. Do not merge IDs unless there is strong evidence they represent the same physical object.

6. Review the velocity-fit continuity rule. Determine whether short observation gaps can be handled using real timestamps and observed positions without inventing intermediate frames.

7. Preserve the current 8×8-pixel PET grid, footprint assumptions, five-second TTC horizon, and existing yellow-line geometry until they can be validated against genuine crossing examples.

8. Keep calibrated TTC/PET and the existing 25-foot speed calculation unchanged.

After implementing, rerun the 14 Pleasant Hill videos and report the before-and-after candidate counts, valid TTC/PET results, and remaining rejection reasons. Include visual examples of genuine candidate interactions so we can verify that the filtering is not removing real near-misses.

Please run the relevant tests and verify the website displays the updated results.