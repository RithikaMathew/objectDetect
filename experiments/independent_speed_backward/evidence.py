"""Guarded development playback -> temporary per-line evidence. No crossing times as inputs."""

import os
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
from time import perf_counter, sleep
import cv2
import numpy as np
from media_fetch import ROOT, R3, dev_guard, invalid_marks

LIVE = R3.parent / "live_deployment"
sys.path.insert(0, str(LIVE))
import infer
from cyclescope.service import gate_speed
from frozen_supplement import bounds
from trajectory_b0b import observed
from prepare_experiment import box_at

WORK = Path(os.environ["CYCLE_DEV_DIR"])
SITES = {"Pleasant Hill Path", "Rinehart Path", "West Orange Path"}
RADII = (8, 18, 24, 36)
read = infer.load


def cohort():
    allow, raw = dev_guard.load()
    result = {}
    for r in raw:
        dev_guard.check(r["video"], allow)
        if r["site"] not in SITES or r["fold"] not in (0, 1, 2):
            raise PermissionError("Unexpected development site or fold")
        if r["duplicate_line"] or r["line"] is None:
            continue
        if not invalid_marks.reference_exposure(r["video"], {"id": r["track"]}):
            result[r["id"]] = r
    return result


def supplements():
    """Use only the archived detector associations, never the fitted crossing proposals."""
    allowed = dev_guard.partition()
    boxes = {}
    for path in sorted((R3 / "support").glob("part_*.json")):
        for row in read(path):
            dev_guard.check(row["video"], allowed)
            if row["readable"]:
                for key, frames in row["variants"]["lower_confidence"]["boxes"].items():
                    boxes[row["video"], int(key)] = {
                        int(f): b for f, b in frames.items()
                    }
    return boxes


def backward_boxes():
    """Boxes from backward_detect.py (full run). A missing file is an error."""
    path = ROOT / "experiments/independent_speed/results/backward_boxes.json"
    return {
        (r["video"], int(r["track"])): {int(f): b for f, b in r["boxes"].items()}
        for r in json.loads(path.read_text())
    }


def confirm(extra, observed_boxes):
    return {
        f: b
        for f, b in extra.items()
        if f not in observed_boxes
        and any(g in observed_boxes or g in extra for g in (f - 2, f - 1, f + 1, f + 2))
    }


def center(box):
    return np.array([(box[0] + box[2]) / 2, box[3]])


def isolate(image, box, others):
    # Suppress neighboring riders in the padding only. Preserve every target pixel.
    if not others:
        return image
    x, y, u, v = np.round(box).astype(int)
    pad = int(0.4 * max(u - x, v - y))
    out = image
    for b in others:
        a, c, d, e = np.maximum(0, np.round(b).astype(int))
        if a >= u + pad or c >= v + pad or d <= x - pad or e <= y - pad:
            continue
        if out is image:
            out = image.copy()
        out[c:e, a:d] = 114
    if out is not image:
        out[max(0, y) : v, max(0, x) : u] = image[max(0, y) : v, max(0, x) : u]
    return out


def build(track, meta, gate, slot, additions):
    boxes = infer.box_index(track)
    frames, coords = observed(track)
    obs = {int(f): bounds(b) for f, b in zip(frames, coords)}
    extra = confirm(additions, obs)
    for f, b in track["backward"].items():
        boxes.setdefault(f, b)
        obs.setdefault(f, b)
    line = gate["lines"][slot]
    if not boxes:
        raise ValueError("Missing track geometry")
    # Use the track alone, never a model estimate or reference mark, to set the centre.
    fs = sorted(boxes)
    distances = np.array([infer.signed(center(boxes[f]), line) for f in fs])
    edge = min(8, max(1, len(fs) // 3))
    polarity = 1 if np.median(distances[-edge:]) > np.median(distances[:edge]) else -1
    anchor = fs[int(np.argmin(abs(distances)))]
    return dict(
        anchor=anchor,
        polarity=polarity,
        line=line,
        obs=obs,
        extra=extra,
        boxes=boxes,
        corrected=bool(track.get("keys")),
        fps=meta["fps"],
    )


def sample(image, frame, record, batch, counts, peers, enhanced):
    line, sign = record["line"], record["polarity"]
    boxes = record["boxes"]
    if enhanced:
        boxes = boxes | record["extra"] | record["obs"]
    size = [image.shape[1], image.shape[0]]
    box, origin = box_at(boxes, frame, size)
    transform = infer.strip_matrix(line, sign)
    batch["strip"].append(
        cv2.warpAffine(image, transform, (64, 64), borderMode=cv2.BORDER_REPLICATE)
    )
    batch["strip_f"].append(frame)
    if box is None:
        counts[origin] += 1
        return
    pix = isolate(image, box, peers) if enhanced else image
    counts["isolated"] += int(pix is not image)
    small = infer.crop(pix, box, line, sign)
    native = infer.full_crop(pix, dict(box=box, line=line, polarity=sign), 128, 0.35)
    if small is not None:
        crop, mask, rect = small
        batch["img"].append(crop)
        batch["mask"].append(mask)
        batch["rect"].append(rect)
        batch["img_f"].append(frame)
    else:
        counts["empty_small"] += 1
    if native is not None:
        batch["cnn"].append(native)
        batch["cnn_f"].append(frame)
    else:
        counts["empty_native"] += 1


def extract(video, path, targets, extra):
    dev_guard.check(video, dev_guard.partition())
    folder = ROOT / "cyclescope/data/jobs" / video
    state = read(folder / "state.json")
    meta = state["meta"]
    if state["id"] != video or dev_guard.sha(path) != meta["input_video_sha256"]:
        raise ValueError(f"Playback mismatch {video}")
    gate = gate_speed.config(ROOT, state)
    order = infer.physical_lines(gate["lines"])
    tracks = {
        t["id"]: {
            k: t[k] for k in ("id", "source", "boxes", "keys", "observations") if k in t
        }
        for t in state["tracks"]
    }
    recovered = backward_boxes()
    for _, tid, _ in targets:
        if (video, tid) not in recovered:
            raise KeyError(f"No backward result for {video} track {tid}")
        tracks[tid]["backward"] = recovered[video, tid]
    peers = defaultdict(list)
    for t in state["tracks"]:
        if t.get("deleted") or t.get("suppressed") or t["cls"] != "cyclist":
            continue
        for f, *box in t.get("boxes", []):
            peers[f].append((t["id"], box))
    for enhanced in (False, True):
        started = perf_counter()
        jobs = defaultdict(list)
        data = {}
        radius = max(RADII) if enhanced else 24
        for key, tid, line in targets:
            rec = build(
                tracks[tid],
                meta,
                gate,
                order[line],
                extra.get((video, key), {}) if enhanced else {},
            )
            batch = defaultdict(list)
            counts = Counter()
            data[key] = rec, batch, counts
            for f in range(
                max(0, rec["anchor"] - radius),
                min(meta["frames"], rec["anchor"] + radius + 1),
            ):
                jobs[f].append((tid, key))
                counts["requested"] += 1
        cap = cv2.VideoCapture(str(path))
        try:
            if (
                not cap.isOpened()
                or int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) != meta["frames"]
            ):
                raise ValueError(f"Playback frame count mismatch {video}")
            for f, image, _ in infer.decode(cap, set(jobs)):
                for tid, key in jobs[f]:
                    rec, batch, counts = data[key]
                    counts["decoded"] += 1
                    sample(
                        image,
                        f,
                        rec,
                        batch,
                        counts,
                        [b for i, b in peers[f] if i != tid],
                        enhanced,
                    )
        finally:
            cap.release()
        cost = (perf_counter() - started) / len(targets)
        for key, (rec, batch, counts) in data.items():
            counts["decode_miss"] = counts["requested"] - counts["decoded"]
            dest = WORK / f"{key}-{int(enhanced)}.npz"
            np.savez(
                dest, **batch, info=json.dumps(dict(**rec, counts=counts, seconds=cost))
            )


if __name__ == "__main__":
    extra = supplements()
    pending = defaultdict(list)
    for k, r in cohort().items():
        pending[r["video"]].append((k, r["track"], r["line"]))
    deadline = perf_counter() + 1800
    while pending:
        for v in list(pending):
            local = ROOT / "cyclescope/data/jobs" / v / "video.mp4"
            path = local if local.exists() else WORK / f"{v}.mp4"
            if not path.exists():
                continue
            extract(v, path, pending.pop(v), extra)
            print(v, len(pending), "remaining", flush=True)
        if pending:
            if perf_counter() > deadline:
                raise RuntimeError(f"Missing clips: {list(pending)}")
            sleep(3)
