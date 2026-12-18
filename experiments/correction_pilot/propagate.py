from inventory import D, clip, state, json, sys
import cv2, numpy as np, tempfile
from cyclescope.service.interval_tracking import follow, iou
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
(D / "sam").mkdir(exist_ok=True)
(D / "images").mkdir(exist_ok=True)
for r in json.loads((D / "inventory.json").read_bytes()):
    if not r["keys"]:
        continue
    v = r["video"]
    s = state(v)
    path = clip(v, s)
    if not path:
        continue
    cap = cv2.VideoCapture(str(path))
    for f, b in r["keys"].items():
        f = int(f)
        dest = D / "sam" / f"{v}-{r['track']}-{f}.json"
        if dest.exists():
            continue
        images = {}
        start = max(0, f - 12)
        end = min(s["meta"]["frames"] - 1, f + 12)
        cap.set(1, start)
        for j in range(start, end + 1):
            ok, im = cap.read()
            assert ok
            images[j] = im
            if (j - f) % 4 == 0:
                cv2.imwrite(
                    str(D / "images" / f"{v}-{j}.jpg"),
                    im,
                    [cv2.IMWRITE_JPEG_QUALITY, 92],
                )
        gray = {i: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) for i, im in images.items()}
        rows = []
        for sign in [-1, 1]:
            ids = list(range(f, start - 1 if sign < 0 else end + 1, 4 * sign))
            flow = follow(gray, {f: b}, sign)
            with tempfile.TemporaryDirectory() as td:
                path_ = str(Path(td) / "short.avi")
                w = cv2.VideoWriter(
                    path_, cv2.VideoWriter_fourcc(*"MJPG"), 8, (720, 480)
                )
                for i in ids:
                    w.write(images[i])
                w.release()
                results = p(source=path_, bboxes=[b])
                assert len(results) == len(ids)
                for i, res in zip(ids[1:], results[1:]):
                    box = res.boxes.xyxy[0].cpu().tolist() if len(res.boxes) else None
                    rows.append(
                        dict(
                            frame=i,
                            box=box,
                            flow=flow.get(i),
                            agreement=iou(box, flow[i]) if box and i in flow else 0,
                        )
                    )
        dest.write_text(
            json.dumps(dict(video=v, track=r["track"], frame=f, box=b, rows=rows))
        )
        print(dest.name, flush=True)
    cap.release()
