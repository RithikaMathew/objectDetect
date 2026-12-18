"""Independent frame labels are separate from assisted review and model snapshots."""
import hashlib
import json
import math
import os
import shutil
from pathlib import Path
import random
import uuid
from datetime import datetime, timezone

CLASSES=('bus','car','cyclist','other_vehicle','person','truck')

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def exclusive(path,value):
    path=Path(path)
    if not os.getenv('CYCLESCOPE_ORANGE'):
        with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
        path.chmod(0o444)
        return
    temp=path.with_name(uuid.uuid4().hex+'.pending')
    try:
        with temp.open('x') as f:
            json.dump(value,f,indent=2,allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        publish(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def publish(temp,path):
    # SMB may not support hard links. Serialize publication by destination.
    guard=path.with_name('.'+path.name+'.creating')
    guard.mkdir()
    try:
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
        temp.rename(path)
    finally:
        guard.rmdir()

def capture_evidence(dest, source):
    """Retry-safe immutable extraction; existing bytes must match exactly."""
    dest=Path(dest);temp=dest.with_name(dest.name+'.'+uuid.uuid4().hex+'.import')
    try:
        with temp.open('xb') as output:shutil.copyfileobj(source,output,1024*1024)
        digest=sha(temp)
        try:
            if os.getenv('CYCLESCOPE_ORANGE'):
                publish(temp,dest)
            else:
                temp.chmod(0o444)
                os.link(temp,dest)
        except FileExistsError:
            if dest.is_symlink() or sha(dest)!=digest:
                raise ValueError('Conflicting original evidence retained: '+str(dest))
        return digest
    finally:temp.unlink(missing_ok=True)


def snapshot(folder,state):
    """Append-only, content-verified original pipeline output; never call after edits."""
    folder=Path(folder);out=folder/'research'/'snapshots';out.mkdir(parents=True,exist_ok=True)
    raw=[]
    for p in (folder/'inference').rglob('raw_detections.jsonl'):
        raw.append(dict(path=str(p.relative_to(folder)),sha256=sha(p)));p.chmod(0o444)
    archive=folder/'remote-evidence.zip'
    if archive.exists():
        import zipfile
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if name.endswith(('raw_detections.jsonl','provenance.json','command.json')):
                    dest=folder/'research'/'remote_capture'/name
                    if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe evidence path')
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(name) as source:digest=capture_evidence(dest,source)
                    if name.endswith('raw_detections.jsonl'):raw.append(dict(path=str(dest.relative_to(folder)),sha256=digest))
    provenance=[]
    for base in (folder/'inference',folder/'research'/'remote_capture'):
        for p in base.rglob('provenance.json'):
            provenance.append(dict(path=str(p.relative_to(folder)),sha256=sha(p),value=json.loads(p.read_text())))
    value=dict(schema=1,created=datetime.now(timezone.utc).isoformat(),job_id=state['id'],meta=state['meta'],
        tracks=state['tracks'],stream='pipeline_tracks_not_raw_detector_output',raw_detector_files=raw,provenance=provenance,
        detector_evaluation_available=bool(raw),remote=state.get('remote'),
        note='Tracked/X-CLIP/rule outputs cannot substitute for raw detector boxes.')
    path=out/(uuid.uuid4().hex+'.json');exclusive(path,value)
    exclusive(path.with_suffix('.sha256.json'),dict(sha256=sha(path)))
    return str(path.relative_to(folder))

def plan(folder,meta,annotator,seed=20261117,per_stratum=2,training='unknown',classes=None):
    classes=tuple(classes or CLASSES)
    if not set(classes)<=set(CLASSES):raise ValueError('Invalid labeling classes')
    if not annotator.strip():raise ValueError('Annotator name is required')
    n=int(meta['frames'])
    if n<3:raise ValueError('At least three frames are required')
    # Three temporal strata, uniformly sampled without replacement; no predictions consulted.
    rng=random.Random(seed);frames=[]
    for i in range(3):
        candidates=range(i*n//3,(i+1)*n//3)
        frames.extend(dict(frame=f,stratum=i) for f in sorted(rng.sample(candidates,min(per_stratum,len(candidates)))))
    root=Path(folder)/'research'/'independent';root.mkdir(parents=True,exist_ok=True)
    sid=uuid.uuid4().hex;dest=root/sid;dest.mkdir()
    design=dict(id=sid,created=datetime.now(timezone.utc).isoformat(),annotator=annotator.strip(),seed=seed,
        rule='three equal temporal strata; uniform without replacement within each; all selected classes',
        unit='frame',frames=frames,classes=classes,meta={k:meta[k] for k in ('frames','width','height','fps')},
        used_for_training=training,training_eligibility='headline_requires_confirmed_no_training_exposure',
        predictions_hidden=True,prior_exposure='not_established; annotator must declare familiarity in each label',
        tracking_metrics='unavailable; isolated frames have no sequence identities')
    exclusive(dest/'design.json',design)
    return design

def label(folder,design,frame,objects,complete,reason,prior_exposure):
    if design.get('purpose')=='timing_line_inspection':raise ValueError('Inspection images are not detection evaluation labels')
    if frame not in {r['frame'] for r in design['frames']}:raise ValueError('Frame is outside the frozen sample')
    w,h=design['meta']['width'],design['meta']['height']
    if not complete and not reason.strip():raise ValueError('Explain why this frame is excluded/incomplete')
    for obj in objects:
        b=obj['box']
        if obj['cls'] not in design['classes'] or len(b)!=4 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in b):raise ValueError('Invalid class or box')
        if not (0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h):raise ValueError('Box must have positive area inside the image')
    event=dict(frame=frame,objects=objects,complete=complete,reason=reason,prior_exposure=prior_exposure,
        annotator=design['annotator'],saved=datetime.now(timezone.utc).isoformat(),predictions_hidden=True)
    image=Path(folder)/'research/frames'/(str(frame)+'.png')
    event['frame_image_sha256']=sha(image) if image.exists() else None
    dest=Path(folder)/'research'/'independent'/design['id']/'labels';dest.mkdir(exist_ok=True)
    exclusive(dest/(str(frame)+'_'+uuid.uuid4().hex+'.json'),event)
    return event

def read_session(folder,sid):
    if len(sid)!=32 or not sid.isalnum():raise ValueError('Invalid session ID')
    path=Path(folder)/'research'/'independent'/sid
    design=json.loads((path/'design.json').read_text());labels={}
    for p in sorted((path/'labels').glob('[!.]*.json'),key=lambda p:p.stat().st_mtime_ns):
        event=json.loads(p.read_text());labels[str(event['frame'])]=event
    return dict(design=design,labels=labels)
