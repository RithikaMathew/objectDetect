"""Frozen click-free geometry windows and low-confidence detector supplement."""
from collections import defaultdict
from pathlib import Path
import sys

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT.parent),str(ROOT.parent/'round2'),str(ROOT/'gate_c')]
from extract_ground_truth import box_index,frame_pts
from candidate_model import physical_lines
from trajectory_b0b import observed
from prepare_experiment import box_at,signed,predictions
from extract_pixels import decode
from worker import detect,associate
from score import estimate


def bounds(g):
    x,y,w,h=g
    return [float(x-w/2),float(y-h),float(x+w/2),float(y)]


def windows(track,geometry,meta,config):
    boxes=box_index(track)
    frames=sorted(boxes)
    if not frames:
        return []
    f0,g0=observed(track)
    observed_boxes={int(f):bounds(b) for f,b in zip(f0,g0)}
    size=[meta['width'],meta['height']]
    output=[]
    for physical,slot in enumerate(physical_lines(geometry),1):
        line=geometry[slot]
        d=np.array([signed([(boxes[f][0]+boxes[f][2])/2,boxes[f][3]],line) for f in frames])
        count=max(1,min(8,len(frames)//3))
        delta=np.median(d[-count:])-np.median(d[:count])
        raw=predictions(np.array(frames),d,1 if delta>0 else -1)['box']['frame'] if abs(delta)>=3 else None
        anchor=round(raw) if raw is not None else frames[int(np.argmin(abs(d)))]
        slots={}
        radius=config['window_radius_frames']
        for f in range(max(0,anchor-radius),min(meta['frames'],anchor+radius+1)):
            b,_=box_at(boxes,f,size,frames)
            if b is None and len(frames)>=2:
                loc=int(np.searchsorted(frames,f))
                a,z=frames[:2] if loc==0 else frames[-2:] if loc==len(frames) else frames[loc-1:loc+1]
                if min(abs(f-a),abs(f-z))<=20 and z-a<=32:
                    b=(np.array(boxes[a])+(f-a)/(z-a)*(np.array(boxes[z])-boxes[a])).tolist()
            if b is not None:
                b=np.clip(b,0,[*size,*size]).tolist()
                if b[2]-b[0]>=4 and b[3]-b[1]>=4:
                    slots[f]=b
        if slots:
            output.append(dict(mark=(str(track['id']),physical),track=track['id'],
                              line=line,anchor=anchor,observed=observed_boxes,slots=slots))
    return output


def reference_boxes(tracks,frames,exclude_track=None):
    wanted=set(map(int,frames))
    output=defaultdict(list)
    for track in tracks:
        if track['id']==exclude_track:
            continue
        frame_ids,geometry=observed(track)
        for frame,box in zip(frame_ids,geometry):
            frame=int(frame)
            if frame in wanted:
                output[str(frame)].append([track['id'],*bounds(box)])
    return dict(output)


def upgrade(tracks,initial,geometry,meta,times,playback,detector,device,config,reference_tracks=None,
            return_boxes=False,reference_boxes=None):
    # Gate C support and edge rules precede calibration. A gap-only rejection
    # remains an original proposal, even if a supplemental fit were possible.
    def has_support(pair):
        return len(pair)==2 and all(q.get('review_reason') in (None,'track_gap') for q in pair.values())
    tasks=[]
    for track in tracks:
        if not has_support(initial.get(str(track['id']),{})):
            tasks.extend(windows(track,geometry,meta,config))
    active=defaultdict(list)
    for task in tasks:
        for f,b in task['slots'].items():
            active[f].append((task,b))
    if not active:
        return (initial,{}) if return_boxes else initial
    other=defaultdict(list)
    if reference_boxes is not None:
        for frame,boxes in reference_boxes.items():
            other[int(frame)].extend(boxes)
    else:
        for track in reference_tracks if reference_tracks is not None else tracks:
            frames,coords=observed(track)
            for f,b in zip(frames,coords):
                if f in active:
                    other[int(f)].append([track['id'],*bounds(b)])
    cap=cv2.VideoCapture(str(playback))
    try:
        valid=(cap.isOpened() and round(cap.get(cv2.CAP_PROP_FRAME_COUNT))==meta['frames'] and
               [round(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]
               ==[meta['width'],meta['height']])
        if not valid:
            raise ValueError('Supplement playback does not match frozen clip metadata')
        decoded=list(decode(cap,set(active)))
    finally:
        cap.release()
    boxes=detect(detector,[im for _,im,_ in decoded],device,config['detector_confidence'])
    associated=defaultdict(dict)
    history=defaultdict(list)
    for (f,_,_),d in zip(decoded,boxes):
        for k,b in associate(active[f],d,other[f],history,'lower_confidence',f)[0].items():
            associated[k][f]=b
    pts={f:frame_pts(f,times) for f in active}
    alternatives=defaultdict(dict)
    for task in tasks:
        key,physical=task['mark']
        fit,_=estimate(task,associated.get(task['mark'],{}),pts,[meta['width'],meta['height']])
        if fit is not None and fit['edge']>=config['edge_clearance_px']:
            reason='track_gap' if fit['track_gap']>config['maximum_track_gap_frames'] else None
            alternatives[key][physical]=dict(fit,edge_clearance_px=fit['edge'],track_gap_frames=fit['track_gap'],
                                             review_reason=reason,source='low_confidence_redetection')
    result=initial|{k:pair for k,pair in alternatives.items() if len(pair)==2}
    if not return_boxes:
        return result
    shared=defaultdict(dict)
    for (track_id,_),frames in associated.items():
        shared[str(track_id)].update(frames)
    return result,{track_id:{str(frame):box for frame,box in frames.items()}
                    for track_id,frames in shared.items()}
