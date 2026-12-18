from raw import *
import sys, cv2, numpy as np, tempfile, hashlib

sys.path.insert(0, str(ROOT))
from cyclescope.service.interval_tracking import follow, iou


def inputs(v):
    meta, _ = check(v)
    path = J / v / "video.mp4"
    if not path.exists():
        path = Path.home() / "cycle-dev-clips" / (v + ".mp4")
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    assert h.hexdigest() == meta["input_video_sha256"]
    d, t = json.loads((D / (v + ".json")).read_text())
    return (
        cv2.VideoCapture(str(path)),
        meta["frames"],
        [(int(f), b) for f, l in d.items() for b in l if b["cls"] == "cyclist"],
        t,
    )


def read(cap, a, b):
    cap.set(1, a)
    images = {}
    for f in range(a, b + 1):
        ok, im = cap.read()
        if not ok:
            break
        images[f] = im
    return images


def sam(v):
    cap, n, d, t = inputs(v)
    f, r = max(d, key=lambda pair: pair[1]["score"])
    ims = read(cap, max(0, f - 90), min(n - 1, f + 90))
    cap.release()
    out = {}
    for sign in [-1, 1]:
        ids = [i for i in range(f, f + sign * 91, sign * 3) if i in ims]
        if len(ids) < 2:
            continue
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "sample.avi")
            w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 10, (720, 480))
            for i in ids:
                w.write(ims[i])
            w.release()
            results = p(source=path, bboxes=[r["box"]])
            assert len(results) == len(ids)
            for i, res in zip(ids[1:], results[1:]):
                if not len(res.boxes):
                    break
                b = res.boxes.xyxy[0].cpu().tolist()
                out[i] = b
                for j in (1, 2):
                    out[i - sign * j] = (
                        (
                            np.array(b) * (3 - j)
                            + np.array(out.get(i - sign * 3, r["box"])) * j
                        )
                        / 3
                    ).tolist()
    return [f, r, out]


if __name__ == "__main__":
    from ultralytics.models.sam import SAM2VideoPredictor

    p = SAM2VideoPredictor(
        overrides=dict(
            model="/tmp/sam2.1_t.pt",
            imgsz=512,
            device="mps",
            verbose=False,
            save=False,
            task="segment",
            mode="predict",
        )
    )
    for v in json.load(open(D / "videos.json")):
        dest = D / ("sam-" + v + ".json")
        if dest.exists():
            continue
        dest.write_text(json.dumps(sam(v)))
        print(v, flush=True)
