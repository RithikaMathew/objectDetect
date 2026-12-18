"""Shared mutable inputs. Never choose a workstation copy on an Orange outage."""
import os
from pathlib import Path


def shared(relative, local):
    root = os.getenv('CYCLESCOPE_ORANGE')
    return Path(root)/relative if root else Path(local)


def config(root, name):
    path = shared('config/'+name, Path(root)/'cyclescope/config'/name)
    if os.getenv('CYCLESCOPE_ORANGE') and not path.is_file():
        raise RuntimeError('Missing shared configuration: '+name)
    return path


def sessions(path, category):
    return shared(Path('sessions')/category, path)
