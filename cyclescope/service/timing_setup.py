"""Reusable camera timing lines; separate from measured ground-plane calibration."""
import csv
import json
import math
import uuid
from datetime import datetime,timezone
from . import team_paths
from pathlib import Path
from . import gate_speed,library


def registry(root):return team_paths.config(Path(root),'timing_gates.json')


def options(root,state):
    path=registry(root);gates=json.loads(path.read_text()) if path.exists() else []
    size=[state['meta']['width'],state['meta']['height']]
    existing=[dict(id=g['id'],name=g.get('name',(g.get('source_directory')or g['id']).split('/')[-2] if g.get('source_directory') else g['id']))for g in gates if g['image_size']==size]
    site=library.location(state)
    # Map only saved repository camera associations, never fuzzy street aliases.
    inputs=Path(root)/'manual/analysis/review_inputs.json'
    names={site}
    if inputs.exists():
        for row in json.loads(inputs.read_text()).get('entries',[]):
            if row.get('camera')==site:names.add(row.get('source',{}).get('reference_location',''))
    path=Path(root)/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    distances=set()
    if path.exists():
        with path.open() as f:
            distances={float(r['zone_length_feet'])for r in csv.DictReader(f) if r['street'] in names and r['zone_length_feet']}
    return dict(gate=gate_speed.config(root,state),cameras=existing,location=site,
                workbook_distance_feet=next(iter(distances)) if len(distances)==1 else None,
                workbook_distance_candidates=sorted(distances))


def validate_pair(lines,distance,size):
    if len(lines)!=2 or any(len(line)!=2 or any(len(p)!=2 for p in line) for line in lines):
        raise ValueError('Mark two endpoints on each line in the pair')
    for line in lines:
        for x,y in line:
            if not all(math.isfinite(v) for v in (x,y)) or not (0<=x<=size[0] and 0<=y<=size[1]):
                raise ValueError('Line endpoints must be inside the image')
        if math.dist(*line)<5:
            raise ValueError('Draw each line across the path, at least five pixels long')
    if distance is not None and (not math.isfinite(distance) or distance<=0):
        raise ValueError('Distance must be positive or left empty')


def save(root,state,body):
    meta=state['meta'];path=registry(root);gates=json.loads(path.read_text()) if path.exists() else []
    size=[meta['width'],meta['height']]
    if body.reuse_id:
        found=next((g for g in gates if g['id']==body.reuse_id and g['image_size']==size),None)
        if not found:raise ValueError('Saved camera view not found at this image size')
        state['timing_gate']=found;state['camera_view_id']=found['id']
        if not state.get('remote_source'):state['camera_view_name']=found.get('name',library.location(state))
        return
    lines=body.lines
    validate_pair(lines,body.distance_feet,size)
    previous=gate_speed.config(root,state) or {}
    known={pair['id'] for pair in previous.get('additional_pairs',[])}
    additional=[]
    for pair in getattr(body,'additional_pairs',[]):
        validate_pair(pair.lines,pair.distance_feet,size)
        if pair.id is not None and (pair.id not in known or any(p['id']==pair.id for p in additional)):
            raise ValueError('Unknown or duplicate timing pair')
        additional.append(dict(id=pair.id or uuid.uuid4().hex,lines=pair.lines,
                               distance_feet=pair.distance_feet,distance_note=pair.distance_note))
    source=state.get('remote_source',{}).get('path','');prefix='MioVision Data/'
    source_directory=source[source.index(prefix):].rsplit('/',1)[0] if prefix in source else None
    gate=dict(id='camera_'+uuid.uuid4().hex[:12],name=body.name.strip() or library.location(state),image_size=size,lines=lines,
        source_directory=source_directory,distance_feet=body.distance_feet,
        assumption='User marked timing lines; supplied distance is assumed to equal their separation. Reuse assumes an unchanged camera view. Automatic speeds use box-bottom contact proxy; not independently validated.',
        provenance=dict(job_id=state['id'],saved=datetime.now(timezone.utc).isoformat(),source='owner_camera_timing_setup',distance_note=body.distance_note))
    if additional:gate['additional_pairs']=additional
    # Append each revision; prefer latest for automatic directory reuse.
    gates.insert(0,gate);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(gates,indent=2)+'\n');tmp.replace(path)
    state['timing_gate']=gate;state['camera_view_id']=gate['id']
    if not state.get('remote_source'):state['camera_view_name']=gate['name']
