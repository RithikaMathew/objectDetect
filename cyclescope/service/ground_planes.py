"""Versioned camera calibrations, independent of job state and timing edits."""

import hashlib, json, math
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field
from . import camera_regions


class Approval(BaseModel):
    surface: Literal["Road", "Bike lane", "Shared-use path", "Sidewalk"]
    mode: Literal["automatic", "measured"]
    pair: int = Field(ge=0)
    revision: str
    corners: list[tuple[float, float]] = Field(min_length=4, max_length=4)
    length: float = Field(gt=0, le=10000)
    width: float | None = Field(default=None, ge=0.1, le=10000)


def store_path(data, state):
    identity = camera_regions.identity(state)
    identity["view"] = state.get("camera_view_id")
    return (
        data.parent
        / "ground-planes"
        / hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    )


def read(folder):
    latest = max(folder.glob("*.json"), default=None)
    return json.loads(latest.read_bytes()) if latest else dict(revision="", areas={})


def approve(folder, state, gate, body):
    q = body.corners
    w, h = (state["meta"][k] for k in ("width", "height"))
    if not all(0 <= x < w and 0 <= y < h for x, y in q):
        raise HTTPException(422, "Check the camera bounds.")
    ring = [q[i] for i in (0, 1, 3, 2, 0, 1)]
    turns = [
        (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        for a, b, c in zip(ring, ring[1:], ring[2:])
    ]
    if (
        min(math.dist(a, b) for a, b in zip(ring, ring[1:])) < 12
        or min(turns) <= 0 <= max(turns)
        or abs(turns[0] + turns[2]) < 800
    ):
        raise HTTPException(422, "Check corner spacing and order.")
    if body.mode == "automatic":
        pairs = [gate, *gate.get("additional_pairs", [])] if gate else []
        if body.pair >= len(pairs):
            raise HTTPException(409, "Save the timing pair first.")
        pair = pairs[body.pair]
        if (
            body.width is not None
            or pair.get("distance_feet") != body.length
            or any(
                set(q[2 * i : 2 * i + 2]) != set(map(tuple, line))
                for i, line in enumerate(pair["lines"])
            )
        ):
            raise HTTPException(409, "Save the timing lines first, then approve.")
    elif body.width is None:
        raise HTTPException(422, "Enter the measured width.")
    folder.mkdir(parents=True, exist_ok=True)
    current = read(folder)
    if current["revision"] != body.revision:
        raise HTTPException(409, "Calibration changed. Reload before approving.")
    revision = f"{int(body.revision or 0) + 1:012d}"
    area = body.model_dump(exclude={"revision"})
    area.update(extent="edge_strip", reference=state["id"])
    current["areas"][f"{body.pair}/{body.surface}"] = area
    current["revision"] = revision
    lock = folder / ".approving"
    try:
        lock.mkdir()
    except FileExistsError:
        raise HTTPException(409, "Another approval is in progress.")
    temp = lock / "pending"
    try:
        dest = folder / (revision + ".json")
        if dest.exists():
            raise HTTPException(409, "Calibration changed. Reload before approving.")
        temp.write_text(json.dumps(current, allow_nan=False))
        temp.rename(dest)
    finally:
        temp.unlink(missing_ok=True)
        lock.rmdir()
    return current
