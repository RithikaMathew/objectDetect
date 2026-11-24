# Pleasant Hill end-to-end one-hour pilot

Authorized by owner after staged-run recommendation. Original source chunk 013
contains the previously timed cyclist pair. Main RT-DETR rtdetr_v3 / X-CLIP v19
and b4 reference profile remain unchanged. Use standard website GPU upload path.

The workbook has 2 southbound / 0 northbound bicycles in the nominal 12:00–13:00
hour (both in 12:45–13:00), not 56. Clock alignment must be checked against video.
Full study count 56 and speed sample N=41, mean 9.860867904 mph describe broader,
not person-matched populations. Gate distance 25 ft is owner-authorized assumption.

After inference: preserve initial model snapshot; review all predicted objects,
remove false positives, fix classes and duplicate track identities. Watch the entire
selected window for missed cyclists and add those with manual boxes/keyframes.
No playback or scan coverage is assumed complete until the owner performs it.
Report raw model counts and reviewed counts separately; same-rider gate-timing
comparison requires explicit rider identity and same boundaries, not average fitting.
Do not infer a road-plane calibration or apply a global speed correction.

The two existing manual timings can be reused once each rider is matched to its
new track. Do not ask the owner to repeat completed annotations unnecessarily.
