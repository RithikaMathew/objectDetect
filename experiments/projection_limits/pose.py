from pathlib import Path
import os, sys, json, collections
import cv2, numpy as np

D = Path(__file__).resolve().parent
root = D.parents[1]
tire = root / "reports/cyclescope_research/tire_contact"
sys.path[:0] = [str(root), str(tire)]
os.environ["YOLO_CONFIG_DIR"] = "/tmp/projection-yolo"
from cyclescope.service import video_cache, speed_methods
from prepare_experiment import crop
import torch

torch.set_num_threads(3)
from ultralytics import YOLO

net = YOLO(str(tire / "round2/pose_final.pt"))
out = {}
videos = collections.defaultdict(list)
for r in json.load(open(D.parent / "projective_audit/dev.json")):
    videos[r["video"]].append(r)
for i, (v, group) in enumerate(videos.items()):
    assert speed_methods.partition(v) != "test"
    d = root / "cyclescope/data/jobs" / v
    s = json.loads((d / "state.json").read_bytes())
    path = d / "video.mp4"
    if not path.exists():
        path = video_cache.local_clip(d, s)
    if not path:
        print(v, "missing")
        continue
    cap = cv2.VideoCapture(str(path))
    work = collections.defaultdict(list)
    for r in group:
        key = v + "-" + r["track"]
        out[key] = []
        tr = next(t for t in s["tracks"] if str(t["id"]) == r["track"])
        boxes = {f: b for f, *b in tr["boxes"]}
        boxes.update({int(f): b for f, b in tr.get("keys", {}).items()})
        for p in r["points"]:
            if p["status"] not in ["outside", "gap", "selected"] or p["source"] not in [
                "tracker",
                "manual",
                "detector",
            ]:
                continue
            b = boxes.get(p["f"])
            if b and abs((b[0] + b[2]) / 2 - p["x"]) < 0.1 and abs(b[3] - p["y"]) < 0.1:
                work[p["f"]].append((key, b, r["src"][:2]))
    crops = []
    last = -1000
    for f in sorted(work):
        if f - last > 20:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        else:
            for _ in range(f - last - 1):
                cap.grab()
        ok, im = cap.read()
        last = f
        if not ok or round(cap.get(cv2.CAP_PROP_POS_FRAMES)) != f + 1:
            continue
        for key, b, line in work[f]:
            data = crop(im, b, line, 1)
            if data:
                crops.append((key, f, data))
    cap.release()
    for j in range(0, len(crops), 48):
        batch = crops[j : j + 48]
        preds = net.predict(
            [c[2][0] for c in batch],
            imgsz=128,
            device="cpu",
            conf=0.05,
            max_det=10,
            verbose=False,
        )
        for (key, f, (im, _, rect)), pred in zip(batch, preds):
            if pred.keypoints is None or len(pred.keypoints) != 1:
                continue
            x, y, c = pred.keypoints.data[0, 0].tolist()
            h, w = im.shape[:2]
            if c < 0.35 or not (0 < x < w and 0 < y < h):
                continue
            a, b, u, vv = rect
            out[key].append([f, a + x * (u - a) / w, b + y * (vv - b) / h, c])
    print(i, v, len(crops), sum(map(len, out.values())), flush=True)
with (D / "pose.json").open("x") as f:
    json.dump(out, f)
