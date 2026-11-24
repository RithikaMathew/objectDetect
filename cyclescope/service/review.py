"""Audited human identity merges and links to saved gate timing measurements."""
import copy
import hashlib
import json
import uuid
from datetime import datetime,timezone
from pathlib import Path


def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def merge(state,source_id,target_id):
    if source_id==target_id:raise ValueError('Choose a different ID to keep')
    lookup={t['id']:t for t in state['tracks']}
    if source_id not in lookup or target_id not in lookup:raise ValueError('Object ID not found')
    source,target=lookup[source_id],lookup[target_id]
    if any(t.get('deleted') or t.get('suppressed') for t in (source,target)):raise ValueError('Both objects must be active')
    if source['cls']!=target['cls']:raise ValueError('Set both objects to the same class before merging')
    overrides=state.get('speed_overrides',{})
    if str(source_id) in overrides:raise ValueError('Clear the source ID’s reviewed speed before merging; the kept ID retains its speed')
    before=copy.deepcopy([source,target]);updated=copy.deepcopy(target)
    updated['boxes']=sorted({b[0]:b for b in source['boxes']+target['boxes']}.values(),key=lambda b:b[0])
    from .gate_speed import observed
    updated['observations']=sorted({int(r['frame']):r for r in observed(source)+observed(target)}.values(),key=lambda r:int(r['frame']))
    if source['source']!=target['source']:
        updated['source']='merged'
        updated['member_sources']=sorted(set(source.get('member_sources',[source['source']])+target.get('member_sources',[target['source']])))
    if source['source']=='manual':updated['keys']={**source.get('keys',{}),**target.get('keys',{})}
    if source.get('speed_contacts') or target.get('speed_contacts'):
        updated['speed_contacts']={**source.get('speed_contacts',{}),**target.get('speed_contacts',{})}
    updated['merged_member_ids']=sorted(set(source.get('merged_member_ids',[source_id])+target.get('merged_member_ids',[target_id])))
    updated.update(reviewed=True,review_method='identity_merge_confirmed')
    target.clear();target.update(updated)
    source.update(deleted=True,merged_into=target_id,reviewed=True,review_method='identity_merge_confirmed')
    state.setdefault('track_merge_history',[]).append(dict(id=uuid.uuid4().hex,source_id=source_id,target_id=target_id,
        before=before,after_hashes=[fingerprint(source),fingerprint(target)],saved=datetime.now(timezone.utc).isoformat(),
        overlap_policy='kept ID wins on shared frames; gaps are not interpolated',undone=False))


def undo(state,merge_id):
    record=next((r for r in state.get('track_merge_history',[]) if r['id']==merge_id),None)
    if not record or record['undone']:raise ValueError('Merge is missing or already undone')
    lookup={t['id']:t for t in state['tracks']}
    tracks=[lookup[record[k]] for k in ('source_id','target_id')]
    if [fingerprint(t) for t in tracks]!=record['after_hashes']:raise ValueError('These objects changed after merging; undo would overwrite later edits')
    for track,before in zip(tracks,record['before']):track.clear();track.update(copy.deepcopy(before))
    record.update(undone=True,undone_at=datetime.now(timezone.utc).isoformat())


def timing_measurements(root,state):
    from . import study
    source=state.get('remote_source',{}).get('path')
    inputs=Path(root)/'manual/analysis/review_inputs.json'
    if not source or not inputs.exists():return []
    keys={r['key'] for r in json.loads(inputs.read_text())['entries'] if r.get('source',{}).get('video')==source}
    if not keys:return []
    folder,clips=study.clip_catalog(root);result=[]
    for clip in clips:
        if clip['source_clip'] not in keys:continue
        base=study.protocol_folder(root,folder.name,clip['clip_id'])
        for session in sorted(base.glob('*')):
            if not session.is_dir():continue
            data=study.protocol_read(root,folder.name,clip['clip_id'],session.name)
            for p in data['passages'].values():
                for i,seg in enumerate(p['segments']):
                    mph=seg.get('workbook_assumed_speed_mph')
                    if mph is None:continue
                    key='/'.join([folder.name,clip['clip_id'],session.name,p['passage_id'],str(i)])
                    description={'pleasant_c01':'Dark clothing · lower rider','pleasant_c02':'Red top · upper rider'}.get(p['passage_id'],p['passage_id'])
                    result.append(dict(id=key,label=f'{description} · {seg["delta_s"]:.3f} s · {mph:.2f} mph',
                        mph=mph,delta_s=seg['delta_s'],distance=p['workbook_distance_assumption'],
                        reference_point=p['reference_point'],primary_eligible=p['primary_eligible'],
                        evidence_source_sha256=p['source_video_sha256'],annotation_saved=p['ts']))
    return result
