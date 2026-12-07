"""Incremental object edits: no pair analysis or full trajectory responses."""
import uuid
from collections import Counter
from . import repository,count_comparison,invalid_marks,speed_methods

MAPS=('speeds','computed_speeds','trajectory_speeds','speed_status','speed_diagnostics','facilities','model_evidence')


def response(state,track,changes,*,recompute_speed=False,interactions_changed=False):
    analysis=state.setdefault('analysis',{});maps={};tid=str(track['id'])
    if recompute_speed:
        partial=repository.analyze({**state,'tracks':[track]},include_interactions=False)
        for name in MAPS:
            value=partial.get(name,{}).get(tid)
            target=analysis.setdefault(name,{})
            if value is None:target.pop(tid,None)
            else:target[tid]=value
            visible=speed_methods.mask_automatic(state,{name:{tid:value}}) if value is not None else {}
            maps[name]={tid:visible.get(name,{}).get(tid)}
    totals={k:analysis[k] for k in ('counts','count_comparison') if k in analysis}
    if interactions_changed:
        analysis['counts']=dict(Counter(t['cls'] for t in state['tracks'] if not t.get('deleted') and not t.get('suppressed')))
        analysis['count_comparison']=count_comparison.summarize(state)
        # Never present old pair calculations as fresh after identity/class changes.
        state['analysis_pending_interactions']=True
        analysis['interactions_pending']=True
        analysis['events']=[]
        analysis['pixel_interactions']=dict(status='not_performed',reason='Object edits saved. Open Interactions to refresh pair calculations.')
        totals={k:analysis[k] for k in ('counts','count_comparison','events','pixel_interactions','interactions_pending')}
    elif state.get('analysis_pending_interactions'):
        totals['interactions_pending']=True
    state['review_revision']=uuid.uuid4().hex
    state['edit_version']=int(state.get('edit_version',0))+1
    return dict(id=state['id'],compact_edit=True,track_patch=dict(id=track['id'],changes=changes),
        analysis_map_patch=maps,analysis_patch=totals,review_revision=state['review_revision'],edit_version=state['edit_version'],
        review_completion=state.get('review_completion'))


def merged_response(state,track_ids):
    """Return only changed identities, retaining full audit snapshots on disk."""
    ids=set(track_ids);selected=[t for t in state['tracks'] if t['id'] in ids]
    state.pop('review_completion',None)
    # One speed pass over the changed identities, never either pair kernel.
    partial=repository.analyze({**state,'tracks':selected},include_interactions=False)
    result=response(state,selected[0],{},interactions_changed=True)
    maps=result['analysis_map_patch'];analysis=state['analysis']
    for name in (*MAPS,'assisted_paths'):
        target=analysis.setdefault(name,{})
        patch={}
        for track in selected:
            tid=str(track['id']);value=partial.get(name,{}).get(tid) if name!='assisted_paths' and not track.get('deleted') and not track.get('suppressed') else None
            if value is None:target.pop(tid,None)
            else:target[tid]=value
            patch[tid]=value
        maps[name]=patch
    result.pop('track_patch')
    result['track_patches']=[dict(id=t['id'],replace=not bool(t.get('merged_into')),
        changes={k:t[k] for k in ('deleted','merged_into','reviewed','review_method') if k in t} if t.get('merged_into') else invalid_marks.filtered_track(state['id'],t)) for t in selected]
    result['merge_history_patch']=[{k:v for k,v in r.items() if k!='before'} for r in state.get('track_merge_history',[]) if r['source_id'] in ids and r['target_id'] in ids]
    return result
