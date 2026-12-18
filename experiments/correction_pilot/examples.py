from inventory import D, clip, state, json
from collections import defaultdict
import cv2

jobs = defaultdict(list)
for r in json.loads((D / "inventory.json").read_text()):
    if r["deleted"] or r["changed"] or r["keys"]:
        jobs[r["video"]].append(r)
examples = []
others = {}
for v, rows in jobs.items():
    s = state(v)
    path = clip(v, s)
    if not path:
        continue
    cap = cv2.VideoCapture(str(path))
    frames = {int(f.stem.split("-")[1]) for f in (D / "images").glob(v + "-*.jpg")}
    for r in rows:
        if not (r["deleted"] or r["changed"]):
            continue
        tr = next(t for t in s["tracks"] if t["id"] == r["track"])
        boxes = [
            b for b in tr["boxes"] if 1 <= b[1] < b[3] < 719 and 1 <= b[2] < b[4] < 479
        ]
        if not boxes:
            boxes = tr["boxes"]
        if not boxes:
            continue
        f, *box = boxes[len(boxes) // 2]
        cap.set(1, f)
        ok, img = cap.read()
        if not ok:
            continue
        frames.add(f)
        cv2.imwrite(
            str(D / "images" / f"{v}-{f}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92]
        )
        examples.append(
            dict(
                video=v,
                track=r["track"],
                frame=f,
                box=box,
                kind="Removal" if r["deleted"] else "Relabel",
            )
        )
    cap.release()
    for f in frames:
        others[f"{v}-{f}"] = []
    for t in s["tracks"]:
        if t.get("deleted") or t.get("suppressed"):
            continue
        for f, *box in t["boxes"]:
            if f in frames:
                others[f"{v}-{f}"].append(
                    [t["id"], t["cls"], t.get("keys", {}).get(str(f), box)]
                )
(D / "examples.json").write_text(json.dumps(examples))
(D / "others.json").write_text(json.dumps(others))
print(len(examples))
