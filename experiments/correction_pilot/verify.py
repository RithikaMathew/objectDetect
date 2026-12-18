from inventory import D, clip, state, json, sys
import cv2, numpy as np, tempfile
from cyclescope.service.interval_tracking import iou
from ultralytics.models.sam import SAM2VideoPredictor
from pathlib import Path

p = SAM2VideoPredictor(
    overrides=dict(
        model=sys.argv[1],
        imgsz=512,
        device=sys.argv[2],
        verbose=False,
        save=False,
        task="segment",
        mode="predict",
    )
)
(D / "return").mkdir(exist_ok=True)
for file in sorted((D / "sam").glob("*.json")):
    dest = D / "return" / file.name
    if dest.exists():
        continue
    a = json.loads(file.read_text())
    v = a["video"]
    f = a["frame"]
    results = {}
    for r in a["rows"]:
        if r["agreement"] < 0.60:
            continue
        i = r["frame"]
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "reverse.avi")
            w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 8, (720, 480))
            for k in range(i, f + (1 if i < f else -1), 4 if i < f else -4):
                w.write(cv2.imread(str(D / "images" / f"{v}-{k}.jpg")))
            w.release()
            res = p(source=path, bboxes=[r["box"]])[-1]
            results[i] = (
                iou(res.boxes.xyxy[0].cpu().tolist(), a["box"])
                if len(res.boxes)
                else 0.0
            )
    dest.write_text(json.dumps(results))
    print(dest.name, flush=True)
