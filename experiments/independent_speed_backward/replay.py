"""Matched development replay. Fit on other videos, run each method in isolation."""

from collections import Counter
import json
from time import perf_counter
import torch
import numpy as np
from scipy.special import expit
from evidence import cohort, WORK, RADII, infer, R3, read
from rules import transition, geometry, ridge, fit_ridge, ridge_features
from fit_cnn import model
from evaluate_experiment import fit_classifier

GEOMETRY = ("original_box", "track_based", "direction_shift", "ridge_direct")
IMAGE = ("logistic", "line_strip", "pose", "resnet18")


def load(k, augmented):
    with np.load(WORK / f"{k}-{int(augmented)}.npz") as archive:
        data = dict(archive)
    row = json.loads(str(data.pop("info")))
    for name in ("boxes", "obs", "extra"):
        row[name] = {int(f): b for f, b in row[name].items()}
    return row, data


def features(method, data):
    if method == "line_strip":
        return data["strip_f"], infer.strip_features(data["strip"])
    return data["img_f"], infer.features(data["img"], data["mask"])


def fit(records, fold):
    # Only this step can access annotation times from training videos.
    inputs = {m: ([], []) for m in ("ridge_direct", "logistic", "line_strip")}
    for k, r in records.items():
        if r["fold"] == fold:
            continue
        rec, data = load(k, False)
        for m, (X, Y) in inputs.items():
            if m == "ridge_direct":
                boxes = {
                    f: b
                    for f, b in rec["boxes"].items()
                    if abs(f - rec["anchor"]) <= 24
                }
                f, x = ridge_features(boxes, rec["line"], rec["polarity"])
                if len(f):
                    X.append(x)
                    Y.append(r["human_frame"] - f)
            else:
                if m == "logistic" and "img" not in data:
                    continue
                f, x = features(m, data)
                offset = f - r["human_frame"]
                keep = abs(offset) > 2
                X.append(x[keep])
                Y.append((offset[keep] > 0).astype(float))
    penalty = read(R3.parent / "round2/frozen_round2_policy.json")["classifier_l2"]
    return {
        m: fit_ridge(X, Y)
        if m == "ridge_direct"
        else fit_classifier(np.vstack(X), np.concatenate(Y), penalty)
        for m, (X, Y) in inputs.items()
    }


def pose_trace(net, rec, data):
    counts = Counter()
    frames, signal = [], []
    results = net.predict(
        list(data["img"]), imgsz=128, device="cpu", conf=0.05, max_det=10, verbose=False
    )
    for f, rect, result in zip(data["img_f"], data["rect"], results, strict=True):
        p = result.keypoints
        if p is None or not len(p):
            counts["no_detection"] += 1
            continue
        if len(p) != 1:
            counts["multiple_detections"] += 1
            continue
        x, y, conf = p.data[0, 0].cpu().tolist()
        h, w = result.orig_shape
        if conf < 0.35:
            counts["low_confidence"] += 1
            continue
        if not (0 < x < w and 0 < y < h):
            counts["out_of_bounds"] += 1
            continue
        a, b, c, d = rect
        contact = [a + x * (c - a) / w, b + y * (d - b) / h]
        frames.append(f)
        signal.append(infer.signed(contact, rec["line"]) * rec["polarity"])
    return np.asarray(frames), np.asarray(signal), dict(counts)


def trace(m, rec, data, weights):
    key = {"resnet18": "cnn", "line_strip": "strip"}.get(m, "img")
    if key not in data:
        return np.array([]), np.array([]), {"missing_crop_stream": 1}
    if m == "pose":
        return pose_trace(weights[m], rec, data)
    if m == "resnet18":
        with torch.inference_mode():
            output = []
            for batch in torch.from_numpy(data["cnn"]).split(32):
                output.extend(
                    weights[m](infer.prep(batch, False)).flatten().sigmoid().tolist()
                )
        return data["cnn_f"], np.asarray(output), {}
    frames, x = features(m, data)
    return frames, expit(x @ weights[m]), {}


def predict(m, rec, data, weights, radii):
    t = perf_counter()
    attempts = []
    support = {}
    if m in IMAGE:
        f, signal, support = trace(m, rec, data, weights)
    else:
        boxes = rec["obs"] if m == "original_box" else rec["boxes"]
        if rec["extra"]:
            boxes = boxes | rec["extra"] | rec["obs"]
    for radius in radii:
        if m in IMAGE:
            mask = abs(f - rec["anchor"]) <= radius
            frame, note = transition(f[mask], signal[mask], m)
        else:
            local = {i: b for i, b in boxes.items() if abs(i - rec["anchor"]) <= radius}
            if m == "ridge_direct":
                frame, note = ridge(local, rec["line"], rec["polarity"], weights[m])
            else:
                frame, note = geometry(local, rec["line"], rec["fps"], m)
        attempts.append(dict(radius=radius, **note))
        if frame is not None:
            break
    return dict(
        frame=frame, attempts=attempts, support=support, seconds=perf_counter() - t
    )


def run(cnn=False):
    records = cohort()
    torch.set_num_threads(4)
    for fold in range(3):
        if cnn:
            net = model()
            net.load_state_dict(
                torch.load(
                    WORK / f"fold-{fold}.pt", weights_only=True, map_location="cpu"
                )
            )
            weights = {"resnet18": net.eval()}
            methods = ["resnet18"]
        else:
            weights = fit(records, fold)
            weights["pose"] = infer.YOLO(str(WORK / f"pose-{fold}.pt"))
            methods = GEOMETRY + IMAGE[:-1]
        result = {}
        for k, r in records.items():
            if r["fold"] != fold:
                continue
            base, first = load(k, False)
            aug, second = load(k, True)
            row = dict(
                base_counts=base["counts"],
                expanded_counts=aug["counts"],
                supplemental_boxes=len(aug["extra"]),
                corrected=base["corrected"],
                preparation=[base["seconds"], aug["seconds"]],
                methods={},
            )
            for m in methods:
                before = predict(m, base, first, weights, [24])
                retry = (
                    predict(m, aug, second, weights, RADII)
                    if before["frame"] is None
                    else None
                )
                row["methods"][m] = dict(before=before, retry=retry)
            result[k] = row
        dest = WORK / f"{'cnn' if cnn else 'other'}-{fold}.json"
        dest.write_text(json.dumps(result, allow_nan=False))
        print(dest, len(result), flush=True)


if __name__ == "__main__":
    import sys

    run("--cnn" in sys.argv)
