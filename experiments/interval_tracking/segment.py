"""Run SAM 2.1 Tiny on short forward and reversed clips, with box prompts."""

from pathlib import Path
import numpy as np
import cv2, json, sys, tempfile, torch
from ultralytics.models.sam import SAM2VideoPredictor

D = Path(__file__).resolve().parent
root = D.parents[1]
sys.path.insert(0, str(root))
from cyclescope.service import speed_methods, video_cache

weights = Path(sys.argv[1])
assert weights.stat().st_size == 156008466
predictor = SAM2VideoPredictor(
    overrides=dict(
        model=str(weights),
        imgsz=512,
        device=sys.argv[2],
        verbose=False,
        save=False,
        task="segment",
        mode="predict",
    )
)
for r in json.loads((D.parent / "trajectory_review/unresolved.json").read_bytes()):
    v = r["video"]
    if "--trailer" in sys.argv and v != "106f56e8a1":
        continue
    assert speed_methods.partition(v) != "test"
    dest = D / (v + "-" + r["track"] + "-sam.json")
    if "--trailer" in sys.argv:
        dest = D / "trailer.json"
    if dest.exists():
        continue
    folder = root / "cyclescope/data/jobs" / v
    path = folder / "video.mp4"
    if not path.exists():
        path = video_cache.local_clip(
            folder, json.loads((folder / "state.json").read_bytes())
        )
    start, end = min(r["contacts"]) - 12, max(r["contacts"]) + 12
    options = [
        int(f)
        for f, b in r["boxes"].items()
        if b[0] in ("manual", "detector", "tracker")
        and start <= int(f) <= end
        and b[1] > 1
        and b[3] < 719
    ]
    seed = min(options, key=lambda f: abs(f - r["mid"]))
    box = r["boxes"][str(seed)][1:]
    cap = cv2.VideoCapture(str(path))
    cap.set(1, start)
    images = {}
    for i in range(start, end + 1):
        ok, img = cap.read()
        assert ok
        if (i - seed) % 3 == 0:
            images[i] = img
    cap.release()
    out = {}
    for step in [-3, 3]:
        ids = list(range(seed, start - 1 if step < 0 else end + 1, step))
        with tempfile.TemporaryDirectory() as td:
            p = str(Path(td) / "clip.avi")
            writer = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"MJPG"), 10, (720, 480))
            for i in ids:
                writer.write(images[i])
            writer.release()
            results = predictor(source=p, bboxes=[box])
            assert len(results) == len(ids)
            for f, res in zip(ids, results):
                if not len(res.boxes):
                    continue
                l, t, u, b = res.boxes.xyxy[0].cpu().tolist()
                if "--trailer" in sys.argv:
                    # Right-moving bicycle. Estimate leading wheel contact on the lower silhouette.
                    mask = res.masks.data[0].cpu().numpy().astype("uint8")
                    mask = cv2.resize(mask, (720, 480), interpolation=cv2.INTER_NEAREST)
                    y, x = np.where(mask != 0)
                    lead = x > l + 0.65 * (u - l)
                    if lead.sum() < 10:
                        continue
                    bottom = float(np.percentile(y[lead], 99))
                    contact = float(np.median(x[lead & (y >= bottom - 3)]))
                    out[f] = [contact, bottom]
                else:
                    out[f] = [l, t, u, b]
    dest.write_text(json.dumps(dict(seed=seed, box=box, boxes=out)))
    print(v, seed, len(out), flush=True)
