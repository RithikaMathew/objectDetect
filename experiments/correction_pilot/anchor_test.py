"""Do not provide the second manual box until scoring the propagated result."""

from inventory import D, state, clip, json, sys
from cyclescope.service.interval_tracking import iou
import tempfile, cv2, csv, numpy as np
from ultralytics.models.sam import SAM2VideoPredictor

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
with (D / "hidden_keys.csv").open("w") as output:
    w = csv.writer(output, lineterminator="\n")
    w.writerow(["site", "video", "track", "seed", "hidden", "gap", "IoU"])
    for r in json.loads((D / "inventory.json").read_bytes()):
        frames = sorted(map(int, r["keys"]))
        if len(frames) < 2:
            continue
        v = r["video"]
        s = state(v)
        path = clip(v, s)
        if not path:
            continue
        a, b = frames[0], frames[-1]
        cap = cv2.VideoCapture(str(path))
        cap.set(1, a)
        imgs = []
        for i in range(a, b + 1):
            ok, im = cap.read()
            assert ok
            imgs.append(im)
        cap.release()
        ids = np.linspace(0, b - a, int(np.ceil((b - a) / 4)) + 1).round().astype(int)
        for seq in [ids, ids[::-1]]:
            seed = int(a + seq[0])
            target = int(a + seq[-1])
            with tempfile.TemporaryDirectory() as td:
                name = td + "/check.avi"
                movie = cv2.VideoWriter(
                    name, cv2.VideoWriter_fourcc(*"MJPG"), 8, (720, 480)
                )
                for j in seq:
                    movie.write(imgs[j])
                movie.release()
                res = p(source=name, bboxes=[r["keys"][str(seed)]])[-1]
                predicted = res.boxes.xyxy[0].cpu().tolist() if len(res.boxes) else None
                overlap = iou(predicted, r["keys"][str(target)]) if predicted else 0.0
                w.writerow([r["site"], v, r["track"], seed, target, b - a, overlap])
                output.flush()
