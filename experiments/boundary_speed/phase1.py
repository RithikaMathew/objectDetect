"""Paired, local inference on the frozen development roster. No training or detector runs."""

import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TIRE = ROOT / "reports/cyclescope_research/tire_contact"
sys.path[:0] = [str(ROOT), str(TIRE / "live_deployment"), str(TIRE / "round3")]
from cyclescope.service import gate_speed, live_speed
import dev_guard

SITES = {"Pleasant Hill Path", "Rinehart Path", "West Orange Path"}
BASE = ROOT / "experiments/independent_speed/results"
OUT = HERE / "results"
METHODS = (
    "original_box",
    "track_based",
    "direction_shift",
    "ridge",
    "logistic",
    "resnet18",
    "line_strip",
    "pose",
)


def roster():
    # No contact times, locations or model outputs enter the predictor.
    allowed = dev_guard.partition()
    ids = {}
    with (BASE / "crossings.csv").open() as stream:
        for row in csv.DictReader(stream):
            v = row["video"]
            dev_guard.check(v, allowed)
            if (
                allowed[v]["site"] not in SITES
                or allowed[v]["site"] != row["site"]
                or int(row["fold"]) != allowed[v]["fold"]
            ):
                raise ValueError(v)
            ids.setdefault(v, set()).add(int(row["track"]))
    assert len(ids) == 82 and sum(map(len, ids.values())) == 126
    return ids, allowed


def inputs(v, ids):
    folder = ROOT / "cyclescope/data/jobs" / v
    state = json.loads((folder / "state.json").read_bytes())
    assert state["id"] == v
    meta = state["meta"]
    gate = gate_speed.config(ROOT, state)
    for t in state["tracks"]:
        if t["id"] not in ids:
            continue
        extra = live_speed.display_path(state, t)
        clean = {
            k: t[k]
            for k in (
                "id",
                "source",
                "boxes",
                "observations",
                "keys",
                "manual_display_frames",
            )
            if k in t
        }
        yield clean, merge_display(state, t, clean, extra), meta, gate


def merge_display(state, t, clean, extra):
    """Share displayed geometry without promoting estimates to detector observations."""
    path = (
        state.get("analysis", {}).get("assisted_paths", {}).get(str(t["id"]))
        or t.get("assisted_path")
        or {}
    )
    tops = {
        f: y for f, x, y, u, b in (t.get("display_gap_proposal") or {}).get("boxes", [])
    }
    tips = {p["frame"]: p["box"] for p in path.get("points", [])}
    raw = {f: b for f, *b in t["boxes"]}
    keys = {int(k): v for k, v in t.get("keys", {}).items()}
    last = (path.get("anchor_frames") or [None])[-1]
    anchor = keys.get(last) or raw.get(last)
    for f, (x, y, w, kind) in extra.items():
        if not 0 <= f < state["meta"]["frames"] or f in keys:
            raise ValueError(f)
        if kind == "estimated_gap":
            top = tops[f]
        else:
            _, top, _, bottom = tips[f]
            if kind == "predicted_continuation" and anchor:
                top = max(0, (top + bottom - anchor[3] + anchor[1]) / 2)
        raw[f] = [x - w / 2, top, x + w / 2, y]
    raw.update(keys)
    return dict(
        clean, boxes=[[f, *b] for f, b in sorted(raw.items())], _display_speed=extra
    )


def replay():
    ids, allowed = roster()
    output = OUT / "phase1"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(YOLO_CONFIG_DIR=tmp, MPLCONFIGDIR=tmp, YOLO_OFFLINE="true")
        import infer

        infer.torch.set_num_threads(4)
        infer.cv2.setNumThreads(1)
        for n, v in enumerate(sorted(ids), 1):
            dst = output / (v + ".json")
            if dst.exists():
                raise FileExistsError(dst)
            video = ROOT / "cyclescope/data/jobs" / v / "video.mp4"
            if not video.exists():
                video = Path(
                    os.getenv("CYCLE_DEV_DIR", Path.home() / "cycle-dev-clips")
                ) / (v + ".mp4")
            digest = dev_guard.sha(video)
            results = {}
            for t, aug, m, g in inputs(v, ids[v]):
                if digest != m["input_video_sha256"]:
                    raise ValueError("Clip hash mismatch " + v)
                times = m.get("frame_timestamps_s") or []
                meta = {k: m[k] for k in ("width", "height", "fps", "frames")}
                task = dict(
                    id=v,
                    gate=dict(lines=g["lines"], distance_feet=g["distance_feet"]),
                    meta=meta,
                    times=times,
                    site=allowed[v]["site"],
                    protected=False,
                    video=str(video),
                )
                # Controlled ablation: no new RT-DETR support in either arm.
                with (
                    patch.object(infer, "load_detector", return_value=None),
                    patch.object(
                        infer,
                        "upgrade",
                        side_effect=lambda tracks, initial, *args, **kw: (initial, {}),
                    ),
                ):

                    def run(track):
                        methods = infer.evaluate(dict(task, track=track))["methods"]
                        assert set(methods) == set(METHODS)
                        return {
                            name: {line: p["frame"] for line, p in hits.items()}
                            for name, hits in methods.items()
                        }

                    before = run(t)
                    extra = aug["_display_speed"]
                    after = run(aug) if extra else before
                assert before["original_box"] == after["original_box"]
                results[t["id"]] = dict(
                    before=before,
                    after=after,
                    extra={f: b[3] for f, b in extra.items()},
                )
            assert set(results) == ids[v]
            dst.write_text(
                json.dumps(
                    dict(sha256=digest, riders=results), allow_nan=False, default=float
                )
            )
            print(n, v, flush=True)


if __name__ == "__main__":
    replay()
