"""Deterministic direction-shift speed candidate. No click fields are consumed."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1]/'round2')]
from extract_ground_truth import box_index,frame_pts
from gate_a import crossing
from prepare_experiment import box_at,predictions,signed
from trajectory_b0b import observed,support


def physical_lines(lines):
    low=max(min(a[1],b[1]) for a,b in lines)
    high=min(max(a[1],b[1]) for a,b in lines)
    def at(segment,y):
        a,b=segment
        return a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
    return sorted(range(len(lines)),key=lambda i:at(lines[i],(low+high)/2))


def frame_geometry(detected,frame,line,size,box_max_distance):
    frames,boxes=detected
    if not len(frames):
        return None
    i=int(np.argmin(abs(frames-frame)))
    if abs(frames[i]-frame)>box_max_distance:
        return None
    a,b=np.asarray(line)
    u=b-a
    point=a+u*(np.dot(boxes[i,:2]-a,u)/np.dot(u,u))
    x,y=point
    w,h=size
    return dict(edge_clearance_px=float(min(x,w-x,y,h-y)),track_gap_frames=support(frames,frame)[1])


def predict_track(track,geometry,meta,times,config):
    boxes=box_index(track)
    frames=sorted(boxes)
    if len(frames)<2:
        return {}
    point_array=np.array([((boxes[f][0]+boxes[f][2])/2,boxes[f][3]) for f in frames])
    edge=max(1,min(8,len(frames)//3))
    vector=np.median(point_array[-edge:],axis=0)-np.median(point_array[:edge],axis=0)
    magnitude=np.linalg.norm(vector)
    direction=vector/magnitude if magnitude else np.zeros(2)
    widths=np.array([boxes[f][2]-boxes[f][0] for f in frames])
    detected=observed(track)
    size=(meta['width'],meta['height'])
    output={}
    for physical,slot in enumerate(physical_lines(geometry),1):
        line=geometry[slot]
        ds=np.array([signed(p,line) for p in point_array])
        delta=np.median(ds[-edge:])-np.median(ds[:edge])
        if abs(delta)<3:
            continue
        base=predictions(np.asarray(frames),ds,1 if delta>0 else -1)['box']['frame']
        if base is None:
            index=int(np.argmin(abs(ds)))
            if abs(ds[index])>config['anchor_near_line_px']:
                continue
            anchor=frames[index]
        else:
            anchor=round(base)
        radius=config['anchor_support_frames']
        start,stop=max(0,anchor-radius),min(meta['frames'],anchor+radius+1)
        if not any(box_at(boxes,f,size,frames)[0] is not None for f in range(start,stop)):
            continue
        proposal=crossing((frames,point_array,widths,direction,times),line,config['box_width_fraction'])
        if proposal is None:
            continue
        info=frame_geometry(detected,proposal['frame'],line,size,config['max_detected_distance_frames'])
        if info is None:
            output[physical]=dict(proposal,review_reason='unverified_detected_support')
        else:
            reason='edge_under_48px' if info['edge_clearance_px']<config['minimum_edge_clearance_px'] else (
                   'track_gap' if info['track_gap_frames']>config['maximum_track_gap_frames'] else None)
            output[physical]=dict(proposal,**info,review_reason=reason)
    return output


def accepted_pair(crossings):
    return len(crossings)==2 and all(p is not None and p.get('review_reason') is None for p in crossings)
