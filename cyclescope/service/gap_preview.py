"""Bounded, timestamp-weighted display interpolation. Never measurement inputs."""
import math
from .gate_speed import observed


def estimate(track,times,max_gap_s=2.):
    if not 0<max_gap_s<=10:raise ValueError('Choose a display gap limit between 0 and 10 seconds')
    boxes={int(b[0]):b for b in track.get('boxes',[])};anchors={}
    for r in observed(track):
        if any(str(r.get(k,0)).lower() in ('1','true','yes') for k in ('coasted','predicted','interpolated')):continue
        f=int(r['frame'])-1
        if f in boxes and 0<=f<len(times):anchors[f]=boxes[f]
    result=[];skipped=[];gaps=0
    points=sorted(anchors.items())
    for (first,a),(last,b) in zip(points,points[1:]):
        if last<=first+1:continue
        dt=float(times[last])-float(times[first])
        if not math.isfinite(dt) or dt<=0:raise ValueError('Display interpolation needs increasing frame timestamps')
        if dt>max_gap_s:
            skipped.append(dict(first_frame=first,last_frame=last,duration_s=dt));continue
        added=0
        for f in range(first+1,last):
            if f in boxes:continue # Original display boxes win, including existing assisted boxes.
            u=(float(times[f])-float(times[first]))/dt
            if not math.isfinite(u) or not 0<u<1:raise ValueError('Invalid timestamp inside display gap')
            result.append([f,*[float(a[j])*(1-u)+float(b[j])*u for j in range(1,5)]])
            added+=1
        gaps+=bool(added)
    return dict(boxes=result,method='timestamp_weighted_endpoint_box_interpolation',
        coordinate_units='pixels',display_only=True,measurement_eligible=False,
        max_gap_s=max_gap_s,filled_gaps=gaps,estimated_frames=len(result),skipped_gaps=skipped,
        reason='Estimated boxes between observed sightings; object visibility and intermediate motion are unverified. No extrapolation beyond sightings.')


def apply(state,tid,times,max_gap_s=2.,clear=False):
    import copy
    from datetime import datetime,timezone
    from .review import fingerprint
    track=next((t for t in state['tracks'] if t['id']==tid),None)
    if not track or track.get('deleted') or track.get('suppressed'):raise ValueError('Choose an active object')
    old_hash=fingerprint(track);before=copy.deepcopy(track.get('display_gap_proposal'))
    if clear:track.pop('display_gap_proposal',None)
    else:track['display_gap_proposal']=estimate(track,times,max_gap_s)
    # Display assistance alone need not make a just-completed merge impossible to undo.
    # Never bless unrelated class, box or annotation changes since that merge.
    for record in reversed(state.get('track_merge_history',[])):
        if record['target_id']==tid and not record.get('undone'):
            if record['after_hashes'][1]==old_hash:record['after_hashes'][1]=fingerprint(track)
            break
    state.setdefault('display_tracking_audit',[]).append(dict(track_id=tid,before=before,
        after=copy.deepcopy(track.get('display_gap_proposal')),saved=datetime.now(timezone.utc).isoformat()))


def merge_selected(state,ids,keep_id,times=None,max_gap_s=2.):
    """Validate/merge in isolation; commit once. Existing merge histories remain undoable."""
    import copy,uuid
    from . import review
    ids=list(dict.fromkeys(ids));lookup={t['id']:t for t in state['tracks']}
    if not 2<=len(ids)<=50:raise ValueError('Select between 2 and 50 objects to merge')
    if keep_id not in ids:raise ValueError('The kept object must be selected')
    for tid in ids:
        if tid not in lookup or any(lookup[tid].get(k) for k in ('deleted','suppressed','merged_into')):raise ValueError(f'Object #{tid} is not active')
        if lookup[tid]['cls']!=lookup[keep_id]['cls']:raise ValueError('Selected objects must have the same class')
        if tid!=keep_id and str(tid) in state.get('speed_overrides',{}):raise ValueError(f'Object #{tid} has a reviewed speed; keep that object or resolve its speed first')
    working=dict(tracks=copy.deepcopy([lookup[tid] for tid in ids]),speed_overrides=state.get('speed_overrides',{}),track_merge_history=[])
    for tid in ids:
        if tid!=keep_id:review.merge(working,tid,keep_id)
    if times is not None:apply(working,keep_id,times,max_gap_s)
    for t in working['tracks']:lookup[t['id']].clear();lookup[t['id']].update(t)
    state.setdefault('track_merge_history',[]).extend(working['track_merge_history'])
    state.setdefault('display_tracking_audit',[]).extend(working.get('display_tracking_audit',[]))
    state.setdefault('track_bulk_merge_history',[]).append(dict(id=uuid.uuid4().hex,selected_ids=ids,kept_id=keep_id,
        merge_ids=[r['id'] for r in working['track_merge_history']],display_estimates=times is not None))
