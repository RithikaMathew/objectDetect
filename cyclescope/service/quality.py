"""Assisted track review scores are separate from independent raw-detector scores."""
import json
import hashlib
import threading
from pathlib import Path
from . import independent

FOCUS=('cyclist','person')
_cache={}
_guard=threading.RLock()


def baseline(folder,state):
    relative=state.get('raw_snapshot')
    if not relative:raise ValueError('Original pipeline snapshot is unavailable; scores cannot be reconstructed from edited tracks alone')
    path=Path(folder)/relative
    if not path.resolve().is_relative_to(Path(folder).resolve()):raise ValueError('Invalid snapshot path')
    token=(path.stat().st_mtime_ns,path.stat().st_size)
    with _guard:
        cached=_cache.get(str(path))
        if cached and cached[0]==token:return cached[1]
        expected=json.loads(path.with_suffix('.sha256.json').read_text())['sha256']
        if independent.sha(path)!=expected:raise ValueError('Original snapshot hash mismatch')
        data=json.loads(path.read_text())
        provenance=[p['value']for p in data.get('provenance',[]) if p.get('value',{}).get('weights_sha256')]
        profile=None
        if len(provenance)==1:
            value=provenance[0];args=value.get('arguments',[])[2:];settings=[];skip=False
            excluded={'--video','--out-root','--run','--chunk-index','--gt-truth-dir','--clock-note','--session-start','--raw-detections','--weights'}
            for arg in args:
                if skip:skip=False;continue
                if arg in excluded:skip=True;continue
                settings.append(arg)
            profile=dict(weights_sha256=value['weights_sha256'],pipeline_sha256=value.get('pipeline_sha256'),settings=settings)
        model_key=hashlib.sha256(json.dumps(profile,sort_keys=True).encode()).hexdigest() if profile else 'unknown_'+expected
        result=dict(model_key=model_key,model_profile=profile,tracks=[{k:t.get(k) for k in ('id','cls','suppressed','deleted')}for t in data['tracks']],
                    snapshot_sha256=expected,raw_detector_available=bool(data.get('raw_detector_files')),created=data.get('created'))
        _cache[str(path)]=(token,result);return result


def rate(tp,fp,fn):
    return dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,
        recall=tp/(tp+fn) if tp+fn else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def compare(original,current):
    original={t['id']:t for t in original if not t.get('deleted') and not t.get('suppressed')}
    active=[t for t in current if not t.get('deleted') and not t.get('suppressed')]
    counts={c:dict(tp=0,fp=0,fn=0)for c in FOCUS};matched=set();seen=set()
    # At most one same-class original proposal earns a TP for a final identity.
    # Extra original proposals for the merged identity are duplicate FPs.
    for t in active:
        ids=set(t.get('merged_member_ids',[t['id']]))
        overlap=seen & ids & original.keys()
        if overlap:raise ValueError('An original ID belongs to multiple active identities; resolve the merge before scoring')
        seen.update(ids)
        if t['cls'] not in FOCUS:continue
        correct=sorted(i for i in ids if i in original and original[i]['cls']==t['cls'])
        if correct:counts[t['cls']]['tp']+=1;matched.add(correct[0])
        else:counts[t['cls']]['fn']+=1
    for tid,t in original.items():
        if t['cls'] in FOCUS and tid not in matched:counts[t['cls']]['fp']+=1
    per_class={c:rate(**v)for c,v in counts.items()}
    return dict(per_class=per_class,combined=rate(**{k:sum(v[k]for v in counts.values())for k in ('tp','fp','fn')}))


def scorecard(folder,state,session_id=None):
    folder=Path(folder);completion=state.get('review_completion') or {}
    coverage=set(completion.get('classes',[]));complete=set(FOCUS)<=coverage and state.get('status')=='ready'
    current=state.get('tracks',[]);active=[t for t in current if not t.get('deleted') and not t.get('suppressed')]
    out=dict(job_id=state['id'],name=state.get('name'),classes=list(FOCUS),class_names={'cyclist':'Cyclists','person':'Pedestrians'},
        review_complete_for_focus=complete,reviewed_at=completion.get('saved'),unit='pipeline track / reviewer identity',
        review_scores=None,baseline_status='unavailable',independent_sessions=[],
        note='Assisted post-tracker/X-CLIP agreement, not detector mAP or independent ground truth. Opening an object is not proof that it is correct.',
        counts={c:dict(current_identities=sum(t['cls']==c for t in active),
                    manually_added_active=sum(t['cls']==c and t['source']=='manual' for t in active))for c in FOCUS},
        audit_events=len(state.get('review_audit',[])),merge_events=len(state.get('track_merge_history',[])))
    try:
        raw=baseline(folder,state);original={t['id']:t for t in raw['tracks']}
        out.update(baseline_status='verified',snapshot_sha256=raw['snapshot_sha256'],model_key=raw['model_key'],model_profile=raw['model_profile'],raw_detector_available=raw['raw_detector_available'])
        for c in FOCUS:
            base=[t for t in raw['tracks'] if t['cls']==c and not t.get('deleted') and not t.get('suppressed')]
            out['counts'][c].update(original_tracks=len(base),
                removed=sum(t['id'] in original and original[t['id']]['cls']==c and t.get('deleted') and not t.get('merged_into') for t in current),
                merged_away=sum(t['id'] in original and original[t['id']]['cls']==c and bool(t.get('merged_into')) for t in current),
                reclassified_from=sum(t['id'] in original and original[t['id']]['cls']==c and t['cls']!=c and not t.get('deleted')for t in current),
                reclassified_to=sum(t['id'] in original and original[t['id']]['cls']!=c and t['cls']==c and not t.get('deleted')for t in current))
        if complete:out['review_scores']=compare(raw['tracks'],current)
        else:out['pending_reason']='Finish the cyclist and pedestrian review, including missed objects, before calculating assisted scores.'
    except (ValueError,FileNotFoundError,KeyError) as exc:out['baseline_reason']=str(exc)
    for p in sorted((folder/'research/independent').glob('*/design.json')):
        design=json.loads(p.read_text())
        if design.get('evaluation_eligible') is False or not set(FOCUS)<=set(design['classes']):continue
        out['independent_sessions'].append(dict(id=design['id'],annotator=design['annotator'],created=design['created']))
    if session_id:
        if session_id not in {s['id']for s in out['independent_sessions']}:raise ValueError('Choose an eligible independent labeling session')
        from tools.export_independent import export
        from tools.detection_eval import evaluate
        try:out['detector_evaluation']=evaluate([export(folder,session_id)],iterations=100,classes=FOCUS)
        except (ValueError,FileNotFoundError,KeyError) as exc:out['detector_evaluation']=dict(status='unavailable',reason=str(exc))
    return out



def aggregate(root):
    from . import library
    groups={};excluded=[]
    for folder in sorted(Path(root).iterdir()):
        path=folder/'state.json'
        if not path.exists():continue
        item=library.read(path)
        if item.get('status')!='ready' or item.get('research_label_only'):continue
        state=json.loads(path.read_text());result=scorecard(folder,state)
        if not result['review_scores']:
            excluded.append(dict(job_id=state['id'],reason=result.get('baseline_reason',result.get('pending_reason'))));continue
        group=groups.setdefault(result['model_key'],dict(model_profile=result['model_profile'],jobs=[],per_class={c:dict(tp=0,fp=0,fn=0)for c in FOCUS}))
        group['jobs'].append(dict(job_id=state['id'],name=state.get('name'),snapshot_sha256=result['snapshot_sha256'],reviewed_at=result['reviewed_at'],scores=result['review_scores']))
        for c in FOCUS:
            for metric in ('tp','fp','fn'):group['per_class'][c][metric]+=result['review_scores']['per_class'][c][metric]
    for group in groups.values():
        combined={k:sum(v[k]for v in group['per_class'].values())for k in ('tp','fp','fn')}
        group['combined']=rate(**combined);group['per_class']={c:rate(**v)for c,v in group['per_class'].items()}
    return dict(classes=list(FOCUS),groups=groups,excluded=excluded,
        note='Assisted pipeline identity agreement on explicitly completed cyclist/pedestrian reviews. Models/settings kept separate. Not independent detector mAP; not unbiased accuracy over the full archive.')
