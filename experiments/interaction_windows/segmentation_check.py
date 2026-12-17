"""Compare area overlap against latest existing labels, without saving proposals."""

import sys, json, time, cv2, numpy as np
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cyclescope.service import facility_drafts as fd, gate_speed, speed_methods

seen = set()
for item in json.loads((root / "cyclescope/config/camera_regions.json").read_text()):
    site = item["camera"].get("location")
    if not site or site in seen:
        continue
    seen.add(site)
    v = item["source_job_id"]
    if speed_methods.partition(v) == "test":
        continue
    folder = root / "cyclescope/data/jobs" / v
    s = json.loads((folder / "state.json").read_bytes())
    start = time.perf_counter()
    proposals = fd.proposals(
        folder / "camera-still-v1.jpg", site, gate_speed.config(root, s), []
    )
    print(site, round(time.perf_counter() - start, 3), [r["type"] for r in proposals])
    for category, prefix in [
        ("Travel lane", ("road", "travel")),
        ("Grass", ("grass",)),
        ("Shared-use path", ("path",)),
    ]:
        masks = []
        for rows in (item["regions"], proposals):
            m = np.zeros((480, 720), np.uint8)
            for r in rows:
                if (
                    r.get("name", "").lower().startswith(prefix)
                    or r.get("type") == category
                ):
                    cv2.fillPoly(m, [np.int32(r["points"])], 1)
            masks.append(m)
        a, b = masks
        if a.any():
            print(category, round((a & b).sum() / (a | b).sum(), 3))
