"""Extract fresh image evidence on trajectory windows without a Direction Shift anchor."""

import os, json, tempfile
from motion import *
from collections import defaultdict


def extract(I, path, t, aug, m, g, site, times):
    measured, support, boxes = evidence(t, aug)
    if len(support) < 2:
        return {}
    weights = I.load_linear()
    work = defaultdict(list)
    results = {}
    for k, line in enumerate(physical(g["lines"]), 1):
        neutral = crossing(support, line, times)
        if not neutral:
            continue
        anchor = neutral[0]
        first, last = [center(support[f]) for f in (min(support), max(support))]
        polarity = 1 if I.signed(last, line) > I.signed(first, line) else -1
        transform = I.strip_matrix(line, polarity)
        results[k] = dict(neutral=anchor, polarity=polarity, line=line)
        for f in range(
            max(0, round(anchor) - 24), min(m["frames"], round(anchor) + 25)
        ):
            work[f].append((k, line, polarity, transform))
    cap = I.cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError(path)
    try:
        for f, image, _ in I.decode(cap, set(work)) if work else []:
            box, kind = box_at(f, boxes, times)
            if f in aug["_display_speed"]:
                kind = aug["_display_speed"][f][3]
            for k, line, pol, transform in work[f]:
                r = results[k]
                strip = I.cv2.warpAffine(
                    image, transform, (64, 64), borderMode=I.cv2.BORDER_REPLICATE
                )
                r.setdefault("strips", []).append((f, strip))
                if box is None:
                    continue
                b = np.clip(box, 0, [m["width"], m["height"]] * 2).tolist()
                if min(b[2] - b[0], b[3] - b[1]) < 4:
                    continue
                cropped = I.crop(image, b, line, pol)
                full = I.full_crop(
                    image, dict(box=b, line=line, polarity=pol), 128, 0.35
                )
                if cropped is None or full is None:
                    continue
                im, mask, rect = cropped
                sample = dict(
                    frame=f,
                    rect=rect,
                    box=b,
                    box_origin="saved" if kind == "saved" else "trajectory",
                )
                r.setdefault("patches", []).append((sample, im, mask, full))
    finally:
        cap.release()
    for k, r in results.items():
        strips = r.pop("strips", [])
        if strips:
            frames, pixels = zip(*strips)
            r["line_strip"] = list(
                zip(frames, I.expit(I.strip_features(list(pixels)) @ weights["strip"]))
            )
        patches = r.pop("patches", [])
        if not patches:
            continue
        samples, images, masks, native = zip(*patches)
        frames = [s["frame"] for s in samples]
        r["logistic"] = list(
            zip(
                frames,
                I.expit(I.features(list(images), list(masks)) @ weights["classifier"]),
            )
        )
        r["resnet18"] = list(zip(frames, I.cnn_prob(np.asarray(native))))
        pts = []
        for s, pred in zip(
            samples,
            I.load_pose().predict(
                list(images),
                imgsz=128,
                device="cpu",
                conf=0.05,
                max_det=10,
                verbose=False,
            ),
        ):
            if pred.keypoints is None or len(pred.keypoints) != 1:
                continue
            x, y, c = pred.keypoints.data[0, 0].cpu().tolist()
            h, w = pred.orig_shape
            if not (0 < x < w and 0 < y < h and c > 0):
                continue
            a, b, u, v = s["rect"]
            d = (
                I.signed([a + x * (u - a) / w, b + y * (v - b) / h], r["line"])
                * r["polarity"]
            )
            pts.append((s["frame"], d, c))
        r["pose"] = pts
        # Ridge's own frozen residual model, with a neutral prior and no external speed.
        row = dict(line=k - 1, site=site, polarity=r["polarity"])
        x = I.descriptor(
            row, dict(frame=r["neutral"]), list(zip(samples, images)), None
        )
        residual = float(
            np.clip(
                ((x - weights["center"]) / weights["scale"]) @ weights["weights"]
                + weights["offset"],
                -12,
                12,
            )
        )
        r["ridge"] = r["neutral"] + residual
    return results


def run():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(YOLO_CONFIG_DIR=tmp, MPLCONFIGDIR=tmp, YOLO_OFFLINE="true")
        sys.modules.pop("score", None)
        import infer as I

        I.torch.set_num_threads(4)
        I.cv2.setNumThreads(1)
        ids, allowed = roster()
        dest = DEST / "signals"
        dest.mkdir(exist_ok=True)
        for n, v in enumerate(sorted(ids), 1):
            path = ROOT / "cyclescope/data/jobs" / v / "video.mp4"
            if not path.exists():
                path = Path(
                    os.getenv("CYCLE_DEV_DIR", Path.home() / "cycle-dev-clips")
                ) / (v + ".mp4")
            h = dev_guard.sha(path)
            out = dest / (v + ".json")
            if out.exists():
                continue
            result = {}
            for t, aug, m, g in inputs(v, ids[v]):
                assert h == m["input_video_sha256"]
                result[t["id"]] = extract(
                    I, path, t, aug, m, g, allowed[v]["site"], clock(v, m)
                )
            out.write_text(json.dumps(result, allow_nan=False, default=float))
            print(n, v, flush=True)


if __name__ == "__main__":
    run()
