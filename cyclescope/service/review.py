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
    updated.pop('assisted_path',None)
    updated.pop('display_gap_proposal',None)  # Recompute derived display assistance for the new identity.
    updated['boxes']=sorted({b[0]:b for b in source['boxes']+target['boxes']}.values(),key=lambda b:b[0])
    from .gate_speed import observed
    updated['observations']=sorted({int(r['frame']):r for r in observed(source)+observed(target)}.values(),key=lambda r:int(r['frame']))
    if source['source']!=target['source']:
        updated['source']='merged'
        updated['member_sources']=sorted(set(source.get('member_sources',[source['source']])+target.get('member_sources',[target['source']])))
    if source.get('keys') or target.get('keys'):
        updated['keys']={**source.get('keys',{}),**target.get('keys',{})}
        updated['tracking_boxes']=sorted({b[0]:b for b in source.get('tracking_boxes',[])+target.get('tracking_boxes',[])}.values(),key=lambda b:b[0])
        if updated['source']=='merged':
            from .manual_tracker import update_display
            updated.pop('correction_base_boxes',None)
            update_display(updated,1)
    if source.get('speed_contacts') or target.get('speed_contacts'):
        updated['speed_contacts']={**source.get('speed_contacts',{}),**target.get('speed_contacts',{})}
    updated['merged_member_ids']=sorted(set(source.get('merged_member_ids',[source_id])+target.get('merged_member_ids',[target_id])))
    updated.update(reviewed=True,review_method='identity_merge_confirmed')
    target.clear();target.update(updated)
    source.update(deleted=True,merged_into=target_id,reviewed=True,review_method='identity_merge_confirmed')
    state.setdefault('track_merge_history',[]).append(dict(id=uuid.uuid4().hex,source_id=source_id,target_id=target_id,
        before=before,after_hashes=[fingerprint(source),fingerprint(target)],saved=datetime.now(timezone.utc).isoformat(),
        overlap_policy='explicit manual keys override detector boxes; otherwise kept ID wins; manual-key interpolation is display only',undone=False))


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


def bulk_edit(state, track_ids, action, cls=None):
    """Validate the entire selection before applying audited, reversible edits."""
    classes={'cyclist','person','car','truck','bus','motorcycle'}
    if action not in {'delete','set_class'}:raise ValueError('Unknown bulk action')
    if action=='set_class' and cls not in classes:raise ValueError('Choose a valid object class')
    if action=='delete' and cls is not None:raise ValueError('Delete does not accept a class')
    ids=list(dict.fromkeys(track_ids))
    if not ids:raise ValueError('Select at least one object')
    lookup={t['id']:t for t in state['tracks']}
    for tid in ids:
        if tid not in lookup:raise ValueError(f'Object #{tid} not found')
        if any(lookup[tid].get(k) for k in ('deleted','suppressed','merged_into')):
            raise ValueError(f'Object #{tid} is hidden or merged; select active objects')
    batch_id=uuid.uuid4().hex
    saved=datetime.now(timezone.utc).isoformat()
    changes={('deleted' if action=='delete' else 'cls'):True if action=='delete' else cls,
             'reviewed':True,'review_method':'explicit_confirmation'}
    for tid in ids:
        track=lookup[tid]
        before={k:track.get(k) for k in changes}
        if any(before[k]!=v for k,v in changes.items()):
            track.update(changes)
            state.setdefault('review_audit',[]).append(dict(id=uuid.uuid4().hex,
                batch_id=batch_id,track_id=tid,before=before,after=dict(changes),saved=saved))


def bulk_decide_events(state, keys, status, events):
    """Apply explicit review labels only, validating the whole current candidate set."""
    if status not in ('auto','confirmed','rejected'):raise ValueError('Invalid interaction decision')
    keys=list(dict.fromkeys(keys))
    if not keys:raise ValueError('Select at least one interaction')
    lookup={e['key']:e for e in events}
    for key in keys:
        if key not in lookup:raise ValueError(f'Interaction {key} is no longer available; refresh the list')
    batch=uuid.uuid4().hex;stamp=datetime.now(timezone.utc).isoformat()
    meaning={'auto':'unreviewed','confirmed':'keep_close_interaction','rejected':'dismiss_unrelated'}[status]
    for key in keys:
        before=state.get('decisions',{}).get(key,'auto')
        if before!=status:
            state.setdefault('interaction_decision_audit',[]).append(dict(key=key,batch_id=batch,
                before=before,after=status,meaning=meaning,saved=stamp,
                frame=lookup[key].get('frame'),time_s=lookup[key].get('time_s'),
                interaction_settings=copy.deepcopy(state.get('interaction_settings'))))
        state.setdefault('decisions',{})[key]=status
        lookup[key]['status']=status
