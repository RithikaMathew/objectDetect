"""Shared review on a mounted HiPerGator Orange filesystem."""

from contextvars import ContextVar
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from fastapi import HTTPException

MARKER = "cyclescope-orange-v1"
request_version = ContextVar("request_version", default=None)


class SharedState(dict):
    """Revision stays out of the research JSON."""


def workspace(root):
    root = Path(root)
    if (root / "READY").read_text().strip() != MARKER or not (root / "jobs").is_dir():
        raise RuntimeError("HiPerGator review library unavailable. Reconnect Orange.")
    return root / "jobs"


def loaded(state, raw):
    result = SharedState(state)
    result.revision = hashlib.sha256(raw).hexdigest()
    context = request_version.get()
    if context is not None:
        context.setdefault("current", result.revision)
    return result


def store(path, state):
    """Serialize editors across machines. A crash leaves a visible lock, never a partial file."""
    root = path.parents[2]
    workspace(root)
    lock = path.parent / ".editing"
    try:
        lock.mkdir()
    except FileExistsError:
        raise HTTPException(
            409, "This video is being saved elsewhere. Reload before editing."
        )
    tmp = path.parent / (uuid.uuid4().hex + ".tmp")
    try:
        old = path.read_bytes()
        revision = hashlib.sha256(old).hexdigest()
        context = request_version.get()
        expected = (context or {}).get("expected")
        if getattr(state, "revision", None) != revision or (
            expected and expected != revision
        ):
            raise HTTPException(
                409, "Another edit was saved. Reload this video before retrying."
            )
        data = json.dumps(state).encode()
        if data == old:
            return
        history = root / "history" / path.parent.name
        history.mkdir(parents=True, exist_ok=True)
        with gzip.open(
            history / (uuid.uuid4().hex + ".json.gz"), "xb", compresslevel=1
        ) as stream:
            stream.write(old)
        with tmp.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        tmp.replace(path)
        state.revision = hashlib.sha256(data).hexdigest()
        if context is not None:
            context.update(current=state.revision, expected=state.revision)
    finally:
        tmp.unlink(missing_ok=True)
        lock.rmdir()


def protect(app, root):
    from fastapi.responses import JSONResponse

    @app.middleware("http")
    async def shared_review(request, call_next):
        url = request.url.path
        context = {}
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            # Analysis queues and destructive administration belong to the original owner.
            allowed = re.fullmatch(
                r"/api/jobs/[a-zA-Z0-9]{10}/(tracks(?:/.*)?|review-completion|merges/[^/]+/undo|events/.*|interaction-moments/.*|interaction-settings|regions|calibration|ground-planes|possible-near-misses)",
                url,
            )
            if (
                not allowed
                or request.method == "DELETE"
                or url.endswith("/blind-speed")
            ):
                return JSONResponse(
                    {"detail": "Shared storage is for review edits only."},
                    status_code=403,
                )
            context["expected"] = request.headers.get("X-CycleScope-Version")
            if not context["expected"] and not url.endswith("/speed-methods/run"):
                return JSONResponse(
                    {"detail": "Open the latest video before editing."}, status_code=409
                )
        token = request_version.set(context)
        try:
            workspace(root)
            response = await call_next(request)
            if context.get("current"):
                response.headers["X-CycleScope-Version"] = context["current"]
            return response
        except (OSError, RuntimeError):
            return JSONResponse(
                {"detail": "Shared library unavailable. Reconnect Orange and reload."},
                status_code=503,
            )
        finally:
            request_version.reset(token)
