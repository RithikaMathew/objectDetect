from inventory import D, root, json
from ultralytics import RTDETR
import cv2
from cyclescope.service.interval_tracking import iou

model = RTDETR(root / "vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt")
rows = json.loads((D / "preview.json").read_text())
keys = sorted(
    {f"{x['v']}-{x['f']}" for x in rows if x["status"] in ("Screened", "Human key")}
)
checks = {}
for i in range(0, len(keys), 4):
    batch = keys[i : i + 4]
    out = model.predict(
        [cv2.imread(str(D / "images" / (k + ".jpg"))) for k in batch],
        device="mps",
        imgsz=640,
        conf=0.35,
        verbose=False,
    )
    for k, res in zip(batch, out):
        boxes = [
            r["b"]
            for r in rows
            if f"{r['v']}-{r['f']}" == k and r["status"] in ("Screened", "Human key")
        ]
        checks[k] = [
            [model.names[int(c)], round(float(score), 3), b]
            for *b, score, c in res.boxes.data.cpu().tolist()
            if max(iou(t, b) for t in boxes) < 0.25
        ]
(D / "completeness.json").write_text(json.dumps(checks))
print(len(checks), sum(bool(b) for b in checks.values()))
