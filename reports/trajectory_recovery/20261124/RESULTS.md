# Cyclist #11 / car #14 trajectory recovery test

Source: saved job `aa375a3a2d`, a 6-second nighttime screen recording (2396×1344), decoded presentation timestamps. Original state hash is recorded in both JSON reports. Both experiment scripts assert that the saved state bytes remain unchanged. No recovered boxes were installed into the job, no detections rerun, and no thresholds in the production TTC/PET kernels changed.

## Website changes
Without matching timing lines or a saved outline, image interactions now evaluate the whole image. Saved outlines and existing calibrated calculations retain their behavior. The UI distinguishes analysis not performed, evaluated pairs with insufficient evidence, and completed analysis with no supported candidates. #11/#14 now appears as a candidate on an ordinary GET/refresh, with both timing metrics explicitly insufficient. A manual possible-near-miss flag saves IDs, frame, note and audit record separately; metric values remain null. JSON exports include these records. Manual flags do not replace Keep/Dismiss decisions.

## Why the displayed boxes were not measurements
#11 has 46 accepted points and 33 velocity fits, ending at frame130 (3.891667s). Sixty-one coasted observations are excluded. Its later manual anchors are frames113,121,130. #14 has five human keys at130,134,143,149,161 and zero continuous velocity fits. Manual interpolation, LK assistance and coasted/predicted positions do not establish observed sample continuity. Their accepted observation intervals meet only at frame130. Merge history retains the original members; a combined display is not a continuous observed trajectory.

Overlay labels now distinguish detection, manual, tracker prediction, assisted, estimated gap and unverified display. Nonobserved positions use dashed boxes. Manual keys remain eligible human observations; display reconstructions remain excluded. An Add correction box button keeps subsequent corrections on the selected manual/merged identity and preserves its other detector boxes.

## Experiment A: existing LK / RANSAC
`tools/test_anchor_recovery.py` reuses the existing tracker, seeded independently from each end of every manual-key interval. Reverse-direction decoding was added with the default forward behavior unchanged. Agreement screen: box IoU≥0.5 at the same intermediate frame. This is an experimental screen, not a validated reliability threshold.

| Track | Anchor interval | Forward frames | Backward frames | Intermediate frames passing agreement |
|---|---|---:|---:|---:|
|11|113–121|4|0|0|
|11|121–130|2|0|0|
|14|130–134|1|2|0|
|14|134–143|1|2|0|
|14|143–149|1|2|0|
|14|149–161|0|12|0|

The car's frame130 manual box extends to x=2432.8, beyond width2396. The original tracker rejects this initialization. In the isolated experiment only, the initialization is clipped to the image. Original annotations remain unchanged; clipping is explicitly recorded. Even with that correction, no interval has bidirectionally supported recovery. The separate what-if metric test consequently still returns insufficient TTC and PET.

## Experiment B: available OpenCV MIL tracker
No new detector, downloaded weights or dependency was introduced. The installed OpenCV provides MIL; CSRT/KCF are not available. Independent forward/backward MIL passes run at width720, converted back to native pixels. Endpoint comparison uses the opposite manual annotation as a check (not an independent test set).

| Track | Interval | Forward endpoint IoU | Backward endpoint IoU | Intermediate agreement≥0.5 |
|---|---|---:|---:|---:|
|11|113–121|0.365|0.440|0/7|
|11|121–130|0.003|0.000|0/8|
|14|130–134|0.685|0.665|3/3|
|14|134–143|0.246|0.162|0/8|
|14|143–149|0.379|0.439|0/5|
|14|149–161|0.160|0.384|0/11|

MIL supports one short car interval but fails to connect the other anchors reliably. It does not repair the cyclist or supply simultaneous supported trajectories, so the pair still lacks sufficient evidence for a defensible numeric TTC/PET. Full per-frame boxes are retained in `mil_recovery.json` for inspection, not deployed.

## Practical recommendation
Use a few well-placed correction anchors to maintain identity and the interpolated display; the UI now provides a direct Add correction box action and the existing Track forward action. Neither is a guarantee of recovered measurement evidence. For this difficult example, do not ask the user to annotate every frame or present interpolation as truth. Save a manual possible-near-miss flag now. For automated metric recovery, run a separate pilot on the original clean recording (if available), and compare an existing stronger single-object tracker or detector-assisted re-association against held-out manual boxes around the encounter. Reject drift and occluded stretches; retain proposed and observed tracks separately. The current experiments do not justify deploying a new tracker, changing the detector globally, or relaxing TTC/PET eligibility.

Validation: 289 Python tests passed; frontend production build passed; mocked browser test covers incomplete evidence and metric-free manual flags. Live read-only API verification: whole-image default, one evaluated pair (#11/#14), both metrics insufficient; job state unchanged.
