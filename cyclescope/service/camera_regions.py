"""Reusable image polygons for confirmed location folders and matching image sizes."""
import json
import uuid
from datetime import datetime, timezone
from . import team_paths
from pathlib import Path


def legacy_identity(state):
    meta=state.get('meta') or {}
    source=(state.get('remote_source') or {}).get('path','')
    return dict(source_directory=source.rsplit('/',1)[0] if '/' in source else None,
                job_id=None if '/' in source else state.get('id'),image_size=[meta.get('width'),meta.get('height')])


def identity(state):
    from . import library
    site=library.location(state)
    source=(state.get('remote_source') or {}).get('path','')
    # Named archive folders represent a fixed camera, as confirmed by the owner.
    # Unassociated uploads in Other videos must never share geometry by accident.
    if source and site!='Other videos':
        meta=state.get('meta') or {}
        return dict(location=site,image_size=[meta.get('width'),meta.get('height')])
    return legacy_identity(state)


def path(root):return team_paths.config(Path(root),'camera_regions.json')


def current(root,state):
    p=path(root)
    if not p.exists():return None
    key=identity(state)
    keys=[key,legacy_identity(state)]
    return next((r for r in json.loads(p.read_text()) if r['camera'] in keys),None)


def apply(root,state):
    entry=current(root,state)
    if entry:
        state={**state,'regions':entry['regions'],'region_profile':{k:v for k,v in entry.items() if k!='regions'}}
    return state


def store(root,state,regions):
    p=path(root);entries=json.loads(p.read_text()) if p.exists() else []
    entry=dict(id=uuid.uuid4().hex,camera=identity(state),regions=regions,
               saved=datetime.now(timezone.utc).isoformat(),source_job_id=state['id'])
    # Append revisions. Original state polygons and history remain untouched.
    entries.insert(0,entry);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(entries,indent=2));tmp.replace(p)
    return entry
