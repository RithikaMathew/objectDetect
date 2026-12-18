"""Shared mutable inputs. Never choose a workstation copy on an Orange outage."""
import os
import json
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path


def shared(relative, local):
    root = os.getenv('CYCLESCOPE_ORANGE')
    return Path(root)/relative if root else Path(local)


def config(root, name):
    path = shared('config/'+name, Path(root)/'cyclescope/config'/name)
    if _report.get() is not None and path in _report.get():
        return path
    if os.getenv('CYCLESCOPE_ORANGE') and not path.is_file():
        raise RuntimeError('Missing shared configuration: '+name)
    return path


def sessions(path, category):
    return shared(Path('sessions')/category, path)


# A report can consult the same camera settings hundreds of times.

_report = ContextVar('report_config', default=None)


@contextmanager
def report_settings():
    token = _report.set({})
    try:
        yield
    finally:
        _report.reset(token)


def records(path):
    cache = _report.get()
    if cache is None:
        return json.loads(path.read_bytes())
    if path not in cache:
        cache[path] = json.loads(path.read_bytes())
    return cache[path]
