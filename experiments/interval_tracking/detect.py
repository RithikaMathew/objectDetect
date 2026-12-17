"""Offline targeted re-detection. Only study intervals are decoded."""

from pathlib import Path
import cv2, json, sys, torch
from ultralytics import RTDETR

D = Path(__file__).resolve().parent
root = D.parents[1]
sys.path.insert(0, str(root))
from cyclescope.service import speed_methods, video_cache

model = RTDETR(root / "vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt")
print(model.names, flush=True)
for r in json.loads((D.parent / "trajectory_review/unresolved.json").read_bytes()):
    v = r["video"]
    assert speed_methods.partition(v) != "test"
    dest = D / (v + "-" + r["track"] + ".json")
    if dest.exists():
        continue
    folder = root / "cyclescope/data/jobs" / v
    path = folder / "video.mp4"
    if not path.exists():
        path = video_cache.local_clip(
            folder, json.loads((folder / "state.json").read_bytes())
        )
    cap = cv2.VideoCapture(str(path))
    start, end = min(r["contacts"]) - 12, max(r["contacts"]) + 12
    cap.set(1, start)
    frames = {}
    for i in range(start, end + 1):
        ok, img = cap.read()
        assert ok
        if (i - start) % 4 == 0:
            frames[i] = img
    cap.release()
    out = {}
    for aug in [False, True]:
        images = list(frames.values())
        if aug:

            def boost(im):
                lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
                lab[:, :, 0] = cv2.createCLAHE(2, (8, 8)).apply(lab[:, :, 0])
                return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

            images = list(map(boost, images))
        for i in range(0, len(images), 4):
            results = model.predict(
                images[i : i + 4],
                imgsz=640,
                device="mps" if torch.backends.mps.is_available() else "cpu",
                conf=0.12,
                verbose=False,
            )
            for f, res in zip(list(frames)[i:], results):
                out.setdefault(f, []).extend(
                    [
                        list(map(float, b)) + [int(aug)]
                        for b in res.boxes.data.cpu().numpy()
                    ]
                )
    dest.write_text(json.dumps(out))
    print(v, len(out), flush=True)
