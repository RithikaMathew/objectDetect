"""Read-only visualization of saved experimental trajectories."""

import csv, json
from functools import lru_cache
import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, Response
from . import repository, speed_methods, video_cache, team_paths

router = APIRouter()
base = repository.ROOT / "experiments/projective_audit"
jobs = team_paths.shared("jobs",repository.ROOT / "cyclescope/data/jobs")


@router.get("/api/projective-locations")
def locations():
    with (base / "locations.csv").open() as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def records():
    archive = json.loads((base / "archive.json").read_bytes())
    return {
        (r["video"], r["track"]): dict(
            r, archive=archive.get(r["video"] + "-" + r["track"], [])
        )
        for name in ("dev", "baxter")
        for r in json.loads((base / (name + ".json")).read_bytes())
    }


@lru_cache(maxsize=128)
def metadata(video, mtime):
    s = json.loads((jobs / video / "state.json").read_bytes())
    return dict(
        id=s["id"], meta={"input_video_sha256": s["meta"].get("input_video_sha256")}
    )


def resolve(video, track):
    r = records().get((video, track))
    if not r or speed_methods.partition(video) == "test":
        raise HTTPException(404)
    folder = jobs / video
    path = folder / "video.mp4"
    state = folder / "state.json"
    if not path.is_file():
        path = (
            video_cache.local_clip(folder, metadata(video, state.stat().st_mtime_ns))
            if state.exists()
            else None
        )
    if path:
        return r, path, "video"
    if r["site"] == "Baxter":
        for ref in (video, "21a293e4a1"):
            still = jobs / ref / "camera-still-v1.jpg"
            if still.is_file() and speed_methods.partition(ref) != "test":
                return r, still, "reference"
    return r, None, "missing"


@router.get("/api/projective-trace/{video}/{track}")
def trace(video: str, track: str):
    r, path, media = resolve(video, track)
    return dict(
        r,
        media=media,
        referenceVideo=path.parent.name if media == "reference" else None,
    )


@router.get("/api/projective-frame/{video}/{track}/{frame}")
def frame_image(video: str, track: str, frame: int, kind: str):
    r, path, media = resolve(video, track)
    if not path or kind != media or not any(p["f"] == frame for p in r["points"]):
        raise HTTPException(404)
    if media == "video":
        cap = cv2.VideoCapture(str(path))
        try:
            if frame and not cap.set(cv2.CAP_PROP_POS_FRAMES, frame):
                raise HTTPException(422)
            ok, img = cap.read()
            if not ok or round(cap.get(cv2.CAP_PROP_POS_FRAMES)) != frame + 1:
                raise HTTPException(422)
        finally:
            cap.release()
    else:
        img = cv2.imread(str(path))
    if img is None or img.shape[:2] != (480, 720):
        raise HTTPException(422)
    transform = cv2.getPerspectiveTransform(
        np.float32(r["src"]), np.float32([[0, 0], [0, 259], [719, 0], [719, 259]])
    )
    bird = cv2.warpPerspective(img, transform, (720, 260))
    return Response(
        cv2.imencode(".jpg", np.vstack([img, bird]))[1].tobytes(),
        media_type="image/jpeg",
    )


@lru_cache(maxsize=1)
def limit_data():
    folder = base.parent / "projection_limits"
    return tuple(
        json.loads((folder / name).read_bytes())
        for name in ("edges.json", "pose.json", "comparison.json")
    )


@router.get("/api/projection-limits/{video}/{track}")
def projection_limits(
    video: str, track: str, mode: str = "across50", rectangle: str = ""
):
    from experiments.projection_limits.geometry import MODES, fit

    r, _, _ = resolve(video, track)
    comparison, contacts, diagnostics = limit_data()
    key = video + "-" + track
    if mode not in MODES or (mode.startswith("pose") and key not in contacts):
        raise HTTPException(422, "No such experiment for this trajectory.")
    custom = None
    if rectangle:
        try:
            if len(rectangle) > 600:
                raise ValueError
            obj = json.loads(rectangle)
            custom = dict(
                corners=obj["corners"],
                length=float(obj["length"]),
                width=float(obj["width"]),
            )
            if mode not in ("inside", "edge_strip", "full_frame") or not all(
                0.1 <= custom[k] <= 10000 for k in ("length", "width")
            ):
                raise ValueError
        except (KeyError, ValueError, TypeError, OverflowError):
            raise HTTPException(
                422, "Provide four corners and positive dimensions in feet."
            )
    pose = {f: [x, y, c] for f, x, y, c in contacts.get(key, [])}
    try:
        result = fit(r, mode, pose, custom, detail=True)
    except (ValueError, TypeError, OverflowError, cv2.error) as exc:
        raise HTTPException(
            422,
            "Check the four corners. Use a convex A–B–D–C perimeter inside the image.",
        ) from exc
    row = next(
        a for a in comparison["rows"] if a["video"] == video and a["track"] == track
    )
    sites = [r["site"]] + (["Development"] if r["site"] != "Baxter" else [])
    return dict(
        fit=result,
        row=row,
        road=diagnostics["road"] if r["site"] == "Baxter" else [],
        counts=diagnostics["details"][key].get("road"),
        summary=[a for a in comparison["summary"] if a["site"] in sites],
    )


@router.get("/api/assisted-widths")
def assisted_widths():
    """Fixed aggregate comparisons only, independent of live annotations."""
    path = base.parent / "assisted_width" / "summary.json"
    if not path.is_file():
        raise HTTPException(404, "Width study unavailable")
    return json.loads(path.read_bytes())
