"""On-demand gate proposals from observed boxes and saved correction keyframes."""
import math

from . import gate_speed

MAX_GAP_SECONDS = 1.0


def anchors(track, *, corrections=True, recovered_boxes=None):
    good = {}
    for row in gate_speed.observed(track):
        if row.get('point_source') and (not corrections or row['point_source']!='manual_keyframe'):
            continue
        if any(str(row.get(k,0)).lower() in ('1','true','yes') for k in ('coasted','predicted','interpolated')):
            continue
        try:
            frame=int(row['frame'])-1
            x,y=float(row['foot_x']),float(row['foot_y'])
            w=float(row.get('box_w') or 0)
        except (KeyError,ValueError,TypeError):
            continue
        if all(map(math.isfinite,(x,y,w))) and frame>=0:
            good[frame]=(x,y,w)
    for key,(left,_,right,bottom) in (track.get('keys',{}) if corrections else {}).items():
        good[int(key)]=((left+right)/2,bottom,right-left)
    for frame,box in (recovered_boxes or {}).items():
        try:
            frame=int(frame)
            left,_,right,bottom=map(float,box)
        except (TypeError,ValueError):
            continue
        if frame>=0 and all(map(math.isfinite,(left,right,bottom))) and right>left:
            good.setdefault(frame,((left+right)/2,bottom,right-left))
    return sorted(good.items())


def estimate(track,meta,gate,pts,*,allow_gap,shift=0,corrections=True,recovered_boxes=None):
    fps=meta.get('fps')
    if not gate or not fps:
        return {},{},'Save timing lines and a valid video timebase first.'
    track_anchors=anchors(track,corrections=corrections,recovered_boxes=recovered_boxes)
    if len(track_anchors)<2:
        return {},{},'Add correction boxes or use a track with at least two observed positions.'
    pts=pts if len(pts)>track_anchors[-1][0] else []
    if pts and not all(isinstance(pts[f],(int,float)) and math.isfinite(pts[f]) for f,_ in track_anchors):
        pts=[]
    hits=[[],[]]
    rejected=[[],[]]
    for (f,a),(g,b) in zip(track_anchors,track_anchors[1:]):
        start,end=(pts[f],pts[g]) if pts else (f/fps,g/fps)
        gap=end-start
        dx,dy=b[0]-a[0],b[1]-a[1]
        step=math.hypot(dx,dy)
        if not step or gap<=0:
            continue
        pa=(a[0]+shift*a[2]*dx/step,a[1]+shift*a[2]*dy/step)
        pb=(b[0]+shift*b[2]*dx/step,b[1]+shift*b[2]*dy/step)
        for slot,line in enumerate(gate['lines']):
            fraction=gate_speed.crossing(pa,pb,line,extend=True)
            if fraction is None:
                continue
            frame=f+fraction*(g-f)
            if g-f>1 and (not allow_gap or gap>MAX_GAP_SECONDS or step>4*max(a[2],b[2],1)):
                rejected[slot].append(frame)
                continue
            point=[pa[i]+fraction*(pb[i]-pa[i]) for i in (0,1)]
            if hits[slot] and abs(hits[slot][-1]['frame']-frame)<1e-6:
                continue
            hits[slot].append(dict(frame=frame,point=point,pts=start+fraction*gap if pts else None,
                gap=gap if g-f>1 else None,extension=not 0<=gate_speed.line_position(point,line)<=1))
    points,notes={},{}
    for slot,candidates in enumerate(hits):
        if len(candidates)==1 and not rejected[slot]:
            hit=candidates[0]
            points[slot]=hit
            detail=[]
            if hit['gap'] is not None:
                detail.append(f'Interpolated across {hit["gap"]:.2f} s between anchors.')
            if hit['extension']:
                detail.append('Crossing on the line extension. Actual path distance is unknown.')
            if detail:
                notes[slot]=' '.join(detail)
        elif len(candidates)+len(rejected[slot])>1:
            notes[slot]='Several crossings are possible. Review the passage and mark the correct one.'
        elif rejected[slot]:
            notes[slot]='The crossing bracket needs closer or more consistent anchors.' if allow_gap else 'The crossing falls in a detection gap. Use Inferred trajectory.'
        else:
            notes[slot]='The saved path does not bracket a crossing here. Add a correction box if the rider is visible.'
    return points,notes,None
