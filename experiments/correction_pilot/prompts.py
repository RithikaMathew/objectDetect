from inventory import D, clip, state, json
from transformers import XCLIPModel, XCLIPProcessor
import torch, numpy as np, cv2
from collections import defaultdict
from pathlib import Path

modelpath = next(
    (
        Path.home()
        / ".cache/huggingface/hub/models--microsoft--xclip-base-patch32/snapshots"
    ).iterdir()
)
model = XCLIPModel.from_pretrained(modelpath, local_files_only=True).eval().to("mps")
processor = XCLIPProcessor.from_pretrained(modelpath, local_files_only=True)
prompts = [
    "a person riding a bicycle",
    "a person riding a bike on the road",
    "a person walking",
    "a person standing still",
    "a cyclist pedaling a bicycle",
    "a person seated on a bicycle with two wheels",
    "a pedestrian moving on foot",
    "a person walking or jogging without a bicycle",
    "a surveillance camera video of a cyclist riding a bicycle",
    "an overhead view of someone riding a bike",
    "a surveillance camera video of a pedestrian walking",
    "an overhead view of someone on foot",
]
(D / "prompts.json").write_text(json.dumps(prompts))


def crop_square(frame, cx, cy, w, h, pad, out=224):
    H, W = frame.shape[:2]
    side = max(max(w, h) * (1 + pad), 48)
    x1, y1 = max(0, int(cx - side / 2)), max(0, int(cy - side / 2))
    x2, y2 = min(W, int(cx + side / 2)), min(H, int(cy + side / 2))
    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        return None
    return cv2.resize(crop, (out, out), interpolation=cv2.INTER_CUBIC)


jobs = defaultdict(list)
for r in json.loads((D / "inventory.json").read_bytes()):
    if (
        not r["deleted"]
        and r["cls"] in ["person", "cyclist"]
        and r["xclip_bicyclist"] is not None
    ):
        jobs[r["video"]].append(r)
(D / "scores").mkdir(exist_ok=True)
for v, rows in jobs.items():
    s = state(v)
    path = clip(v, s)
    if not path:
        continue
    cap = cv2.VideoCapture(str(path))
    for row in rows:
        dest = D / "scores" / f"{v}-{row['track']}.json"
        if dest.exists():
            continue
        t = next(t for t in s["tracks"] if t["id"] == row["track"])
        boxes = {int(f): b for f, *b in t["boxes"]}
        fs = sorted(boxes)
        if len(fs) < 8:
            continue
        mid = len(fs) // 2
        window = fs[max(0, mid - 15) : mid + 15]
        ids = [
            window[i] for i in np.linspace(0, len(window) - 1, 8).round().astype(int)
        ]
        if ids[-1] - ids[0] > 120:
            continue
        cap.set(1, ids[0])
        images = []
        for f in range(ids[0], ids[-1] + 1):
            ok, im = cap.read()
            if f in ids and ok:
                x, y, u, b = boxes[f]
                crop = crop_square(im, (x + u) / 2, (y + b) / 2, u - x, b - y, 0.6)
                if crop is not None:
                    images.append(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        if len(images) != 8:
            continue
        inputs = processor(
            text=prompts, videos=[images], return_tensors="pt", padding=True
        )
        with torch.inference_mode():
            pred = model(**{k: z.to("mps") for k, z in inputs.items()})
            a = (
                pred.logits_per_video.view(-1, 4)
                .softmax(1)[:, :2]
                .sum(1)
                .cpu()
                .tolist()
            )
            vec = pred.video_embeds[0].cpu().tolist()
        dest.write_text(json.dumps(dict(frames=ids, prob=a, embedding=vec)))
        print(dest.name, flush=True)
    cap.release()
