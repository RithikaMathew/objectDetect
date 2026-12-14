"""Explicit display-only reconstruction from timestamped anchors; never metric observations."""
import copy,math
from datetime import datetime,timezone
from .gate_speed import observed


def infer(track,times,width,height,max_gap_s=2.,extrapolate_s=.5):
    if not 0<max_gap_s<=10 or not 0<=extrapolate_s<=1:raise ValueError('Use gap ≤10 seconds and continuation ≤1 second')
    anchors={};raw={int(b[0]):b[1:] for b in track.get('boxes',[])}
    for row in observed(track):
        if any(str(row.get(k,0)).lower() in ('1','true','yes') for k in ('coasted','predicted','interpolated')):continue
        f=int(row['frame'])-1
        if 0<=f<len(times):
            if f in raw:anchors[f]=raw[f]
            else:
                try:
                    x,y,w,h=[float(row[k]) for k in ('foot_x','foot_y','box_w','box_h')]
                    if all(math.isfinite(v) for v in (x,y,w,h)) and w>0 and h>0:anchors[f]=[x-w/2,y-h,x+w/2,y]
                except (ValueError,KeyError,TypeError):pass
    for f,b in track.get('keys',{}).items():
        if 0<=int(f)<len(times):anchors[int(f)]=list(b)
    if len(anchors)<2:raise ValueError('Add at least two correction boxes or reliable detections')
    points=sorted(anchors.items());result=[];skipped=[]
    def add(f,a,b,u,kind):
        box=[float(x+(y-x)*u) for x,y in zip(a,b)]
        if kind=='predicted_continuation':
            dx=(box[0]+box[2]-b[0]-b[2])/2
            dy=(box[1]+box[3]-b[1]-b[3])/2
            box=[b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy]
        box=[max(0,min(width if i%2==0 else height,v)) for i,v in enumerate(box)]
        if box[2]-box[0]<4 or box[3]-box[1]<4:return False
        result.append(dict(frame=f,box=box,kind=kind));return True
    for (f,a),(g,b) in zip(points,points[1:]):
        dt=times[g]-times[f]
        if not math.isfinite(dt) or dt<=0:raise ValueError('Increasing recorded timestamps required')
        if dt>max_gap_s:skipped.append([f,g]);continue
        for k in range(f+1,g):add(k,a,b,(times[k]-times[f])/dt,'interpolated')
    (f,a),(g,b)=points[-2:];dt=times[g]-times[f]
    if dt<=max_gap_s:
        for k in range(g+1,len(times)):
            if times[k]-times[g]>extrapolate_s:break
            if not add(k,a,b,(times[k]-times[f])/dt,'predicted_continuation'):break
    return dict(points=result,anchor_frames=sorted(anchors),method='timestamped_anchor_linear_interpolation_and_bounded_constant_velocity_continuation',
        display_only=True,measurement_eligible=False,max_gap_s=max_gap_s,extrapolate_s=extrapolate_s,skipped_gaps=skipped,
        warning='Inferred image path; motion, visibility and identity between anchors are unverified. Not TTC/PET evidence.')


def apply(state,tid,times,clear=False,**options):
    t=next((t for t in state['tracks'] if t['id']==tid and not t.get('deleted') and not t.get('suppressed')),None)
    if t is None:raise ValueError('Choose an active object')
    before=copy.deepcopy(t.get('assisted_path'))
    if clear:t.pop('assisted_path',None)
    else:t['assisted_path']=infer(t,times,state['meta']['width'],state['meta']['height'],**options)
    state.setdefault('assisted_path_audit',[]).append(dict(track_id=tid,before=before,after=copy.deepcopy(t.get('assisted_path')),saved=datetime.now(timezone.utc).isoformat()))
