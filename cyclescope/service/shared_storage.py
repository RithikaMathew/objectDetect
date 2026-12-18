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


def index_pending(path):
    folder=path.parents[2]/'team-list'
    if (folder/'seed.json').is_file():
        (folder/(path.parent.name+'.pending')).touch()


def index_saved(path, state):
    folder=path.parents[2]/'team-list'
    pending=folder/(path.parent.name+'.pending')
    if pending.is_file():
        from . import library
        tmp=folder/(uuid.uuid4().hex+'.tmp')
        tmp.write_text(json.dumps(library.remember(path,state)))
        tmp.replace(pending.with_suffix('.json'))
        pending.unlink()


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
        if not (request_version.get() or {}).get('camera_write') and (root/'config'/'.editing').exists():
            raise HTTPException(409,'Camera settings are being saved. Reload before editing.')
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
        index_pending(path)
        tmp.replace(path)
        index_saved(path,state)
        state.revision = hashlib.sha256(data).hexdigest()
        if context is not None:
            context.update(current=state.revision, expected=state.revision)
    finally:
        tmp.unlink(missing_ok=True)
        lock.rmdir()



def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def initialize(path, state):
    # Only the caller that created the new UUID directory can initialize it.
    workspace(path.parents[2])
    index_pending(path)
    with path.open("xb") as out:
        out.write(json.dumps(state).encode())
        out.flush()
        os.fsync(out.fileno())
    index_saved(path,state)


def config_version(root):
    h = hashlib.sha256()
    for name in ('camera_regions.json', 'timing_gates.json'):
        h.update((Path(root)/'config'/name).read_bytes())
    return h.hexdigest()


def protect(app, root):
    from fastapi.responses import JSONResponse
    from starlette.concurrency import run_in_threadpool

    def error(status, detail):
        return JSONResponse({'detail': detail}, status_code=status)

    @app.middleware("http")
    async def shared_review(request, call_next):
        url = request.url.path
        write = request.method not in ('GET', 'HEAD', 'OPTIONS')
        context = {}
        camera = url.endswith(('/regions','/camera-regions','/timing-setup'))
        config_read = url.endswith(('/camera-setup','/timing-setup')) or re.fullmatch(r'/api/jobs/\w{10}',url)
        guard = None
        if write:
            append = re.fullmatch(
                r'/api/research/(?:study/(?:facilities/[^/]+/[^/]+|clips/[^/]+/[^/]+/[^/]+)|gate-review/[^/]+/[^/]+)', url)
            job = re.fullmatch(
                r'/api/jobs/([a-zA-Z0-9]{10})/(tracks(?:/.*)?|review-completion|merges/[^/]+/undo|merge-selected|events/.*|interaction-moments/.*|interaction-settings|regions|camera-regions|timing-setup|calibration|ground-planes|homography-draft|possible-near-misses|independent(?:/.*)?|video-storage|cancel-remote|resume-result-import)', url)
            if request.method == 'DELETE' or not (append or job or url in ('/api/jobs','/api/help')):
                return error(403,'This operation is unavailable in the shared library.')
            if job and not (url.endswith(('/speed-methods/run','/homography-draft','/blind-speed','/cancel-remote','/video-storage','/resume-result-import')) or job[2].startswith('independent')):
                context['expected'] = request.headers.get('X-CycleScope-Version')
                if not context['expected']:
                    return error(409,'Open the latest video before editing.')
        token = request_version.set(context)
        try:
            jobs = await run_in_threadpool(workspace,root)
            if camera and write and job:
                candidate = Path(root)/'config'/'.editing'
                try:
                    candidate.mkdir()
                except FileExistsError:
                    return error(409,'Another camera save is in progress.')
                guard = candidate
                context['camera_write'] = True
                if (jobs/job[1]/'.editing').exists():
                    return error(409,'This recording is being saved. Reload before editing.')
                if (request.headers.get('X-CycleScope-Config') != await run_in_threadpool(config_version,root)
                    or await run_in_threadpool(digest,jobs/job[1]/'state.json') != context['expected']):
                    return error(409,'Camera settings or video changed. Reload before saving.')
            before = await run_in_threadpool(config_version,root) if config_read and not write and os.getenv("CYCLESCOPE_ORANGE") else None
            response = await call_next(request)
            if before or guard:
                response.headers['X-CycleScope-Config'] = before or await run_in_threadpool(config_version,root)
            if context.get('current'):
                response.headers['X-CycleScope-Version'] = context['current']
            return response
        except (OSError, RuntimeError):
            return error(503,'Shared library unavailable. Reconnect Orange and reload.')
        finally:
            request_version.reset(token)
            if guard:
                guard.rmdir()
