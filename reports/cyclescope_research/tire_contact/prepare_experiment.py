"""Freeze geometry-corrected labels and model inputs before evaluation."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random

import cv2
import numpy as np
from scipy.signal import savgol_filter

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]

CFG = json.loads((OUT/'experiment_config.json').read_text())


def read_csv(name):
    with (OUT/name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def write_json(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def signed(point, line):
    a, b = np.asarray(line, dtype=float)
    u = b-a
    v = np.asarray(point)-a
    return float((u[0]*v[1]-u[1]*v[0])/np.linalg.norm(u))


def line_assignment(point, lines):
    distances = [abs(signed(point,line)) for line in lines]
    best,other = sorted(range(len(lines)),key=distances.__getitem__)
    if distances[best] > CFG['max_click_line_distance_px']:
        return None, distances, 'far_from_both'
    if distances[other]-distances[best] < CFG['min_line_distance_margin_px']:
        return None, distances, 'ambiguous'
    return best, distances, 'coordinate_assigned'


def split_videos(videos):
    """Set aside whole videos, with each site's annotated videos represented."""
    groups = defaultdict(list)
    for video in videos:
        groups[video['site'],video['has_marks']].append(video)
    rng=random.Random(CFG['seed'])
    result={}
    for (_,has_marks), group in sorted(groups.items()):
        group=sorted(group,key=lambda v:v['video_id'])
        rng.shuffle(group)
        n=round(len(group)*CFG['test_fraction'])
        if has_marks and len(group)>=2:
            n=max(1,min(len(group)-1,n))
        for index,video in enumerate(group):
            result[video['video_id']]={**video,'split':'test' if index<n else 'development',
                                      'fold':None if index<n else (index-n)%CFG['folds']}
    return result


def box_at(boxes,frame,size,frames=None):
    if frame in boxes:
        return boxes[frame], 'saved'
    frames=sorted(boxes) if frames is None else frames
    index=int(np.searchsorted(frames,frame))
    if 0<index<len(frames):
        a,b=frames[index-1:index+1]
        if b-a>CFG['maximum_track_interpolation_gap_frames']:
            return None,'long_gap'
        mode='interpolated'
    elif len(frames)>=2 and min(abs(frame-frames[0]),abs(frame-frames[-1]))<=CFG['maximum_track_extrapolation_frames']:
        a,b=frames[:2] if index==0 else frames[-2:]
        if b-a>CFG['maximum_track_interpolation_gap_frames']:
            return None,'long_gap'
        mode='extrapolated'
    else:
        return None,'unsupported'
    position=np.asarray(boxes[a])+(frame-a)/(b-a)*(np.asarray(boxes[b])-np.asarray(boxes[a]))
    position[::2]=np.clip(position[::2],0,size[0])
    position[1::2]=np.clip(position[1::2],0,size[1])
    if position[2]-position[0]<2 or position[3]-position[1]<2:
        return None,'invalid_estimate'
    return position.tolist(),mode


def supported_crossing(frames, values, polarity, gap_limit=12):
    candidates=[]
    for j in range(1,len(frames)):
        left,right=values[j-1],values[j]
        gap=frames[j]-frames[j-1]
        if not gap or gap>gap_limit:
            continue
        if polarity*left<=0<polarity*right:
            candidates.append((float(frames[j-1]+gap*(-left)/(right-left)),int(gap)))
    return candidates[0] if len(candidates)==1 else (None,None)


def predictions(frames,values,polarity):
    preds={}
    for w in (1,*CFG['smoothing_windows']):
        if w==1:
            signal=values.copy()
        else:
            signal=values.copy()
            groups=np.split(np.arange(len(frames)),np.flatnonzero(np.diff(frames)>1)+1)
            for g in groups:
                if len(g)>=w:
                    signal[g]=savgol_filter(values[g],w,2,mode='interp')
        pred,gap=supported_crossing(frames,signal,polarity)
        residual=float(np.median(np.abs(signal-values)))
        preds['box' if w==1 else f'smooth{w}']={
            'frame':pred,'score':1/(1+(gap or 12)-1+residual) if pred is not None else None,
            'bracket':gap,'residual':residual}
    return preds


def read_frames(cap,frames):
    frames=sorted(set(frames))
    if not frames:
        return {}
    images={}
    for group in np.split(np.array(frames),np.flatnonzero(np.diff(frames)>120)+1):
        lo,hi=int(group[0]),int(group[-1])
        wanted=set(group)
        cap.set(cv2.CAP_PROP_POS_FRAMES,lo)
        for index in range(lo,hi+1):
            ok=cap.grab()
            if not ok:
                break
            if index in wanted:
                ok,image=cap.retrieve()
                if ok:
                    images[index]=image
    return images


def crop(im,box,line,polarity):
    h,w=im.shape[:2]
    x1,y1,x2,y2=box
    pad=CFG['crop_padding_fraction']*max(x2-x1,y2-y1)
    x1,y1=max(0,math.floor(x1-pad)),max(0,math.floor(y1-pad))
    x2,y2=min(w,math.ceil(x2+pad)),min(h,math.ceil(y2+pad))
    if x2<=x1 or y2<=y1:
        return None
    size=CFG['crop_size']
    pixels=cv2.resize(im[y1:y2,x1:x2],(size,size),interpolation=cv2.INTER_AREA)
    A,B=np.asarray(line)
    grid_x=np.linspace(x1,x2,size,endpoint=False)
    grid_y=np.linspace(y1,y2,size,endpoint=False)
    u=B-A
    distances=polarity*(u[0]*(grid_y[:,None]-A[1])-u[1]*(grid_x[None,:]-A[0]))/np.linalg.norm(u)
    mask=np.clip(128+distances*5,0,255).astype(np.uint8)
    return pixels,mask,[x1,y1,x2,y2]


def prepare():
    from extract_ground_truth import JOBS, box_index, digest, frame_pts, gate_speed, timing
    from cyclescope.service import invalid_marks
    marks=[m for m in read_csv('ground_truth.csv') if m['role']=='current' and m['usable_mark']=='True' and not invalid_marks.ledger_entry(m)]
    videos=read_csv('video_manifest.csv')
    by_video=defaultdict(list)
    for m in marks:
        by_video[m['video_id']].append(m)
    for v in videos:
        v['has_marks']=v['video_id'] in by_video
        v['local_playback']=(JOBS/v['video_id']/'video.mp4').is_file()
    split=split_videos(videos)
    write_json('split_manifest.json',dict(seed=CFG['seed'],videos=list(split.values()),config_sha256=digest(OUT/'experiment_config.json')))
    output, all_images, all_masks, samples = [], [], [], []
    for jid,video_marks in sorted(by_video.items()):
        folder=JOBS/jid
        state=json.loads((folder/'state.json').read_text())
        meta=state['meta']
        lines=gate_speed.config(ROOT,state)
        times,pts_source=timing(meta,folder,True)
        tasks=[]
        for m in video_marks:
            point=[float(m['x']),float(m['y'])]
            assigned,distances,status=line_assignment(point,lines['lines'])
            m.update(assigned_line=assigned,stored_line=int(m['line_id'])-1,distances=distances,assignment_status=status)
        groups=defaultdict(list)
        for m in video_marks:
            groups[int(m['track_id'])].append(m)
        tracks={t['id']:t for t in state['tracks']}
        for tid, group in sorted(groups.items()):
            boxes=box_index(tracks[tid])
            frames=np.array(sorted(boxes),dtype=int)
            positions=[((boxes[f][0]+boxes[f][2])/2,boxes[f][3]) for f in frames]
            assigned=[m['assigned_line'] for m in group if m['assigned_line'] is not None]
            duplicate_line=len(assigned)!=len(set(assigned))
            for m in group:
                idx=len(output)
                frame=int(m['frame'])
                box,box_origin=box_at(boxes,frame,(meta['width'],meta['height']),frames)
                row=dict(id=idx,video=jid,site=m['site'],track=tid,category=m['track_category'],
                         line=m['assigned_line'],stored_line=m['stored_line'],distances=m['distances'],
                         assignment=m['assignment_status'],duplicate_line=duplicate_line,
                         human_frame=frame,human_pts=frame_pts(frame,times),pts_source=pts_source,
                         point=[float(m['x']),float(m['y'])],label_box=box,label_box_origin=box_origin,
                         distance_ft=lines['distance_feet'],fps=meta['fps'],split=split[jid]['split'],
                         fold=split[jid]['fold'],predictions={})
                output.append(row)
                if duplicate_line or m['assigned_line'] is None or len(frames)<2:
                    continue
                line=lines['lines'][m['assigned_line']]
                values=np.array([signed(p,line) for p in positions])
                edge=max(1,min(8,len(values)//3))
                delta=np.median(values[-edge:])-np.median(values[:edge])
                if abs(delta)<3:
                    continue
                polarity=1 if delta>0 else -1
                row['predictions']=predictions(frames,values,polarity)
                rough=row['predictions']['box']['frame']
                closest=int(np.argmin(abs(values)))
                if rough is None and abs(values[closest])>CFG['candidate_distance_limit_px']:
                    continue
                anchor=round(rough) if rough is not None else int(frames[closest])
                row.update(anchor=anchor,polarity=polarity,line_geometry=line)
                tasks.append((row,boxes,frames,line,polarity))
        if not (folder/'video.mp4').is_file() or not tasks:
            continue
        wanted=set()
        track_boxes={}
        for row,boxes,frames,line,polarity in tasks:
            radius=CFG['crop_context_frames']
            for frame in range(max(0,row['anchor']-radius),min(meta['frames'],row['anchor']+radius+1)):
                box,kind=box_at(boxes,frame,(meta['width'],meta['height']),frames)
                if box is not None:
                    track_boxes[row['id'],frame]=(box,kind)
                    wanted.add(frame)
        cap=cv2.VideoCapture(str(folder/'video.mp4'))
        try:
            images=read_frames(cap,wanted)
        finally:
            cap.release()
        for row,_,_,line,polarity in tasks:
            for frame in sorted(wanted):
                geom=track_boxes.get((row['id'],frame))
                if geom is None or frame not in images:
                    continue
                cut=crop(images[frame],geom[0],line,polarity)
                if cut is None:
                    continue
                rgb,mask,rect=cut
                pts=frame_pts(frame,times)
                all_images.append(rgb)
                all_masks.append(mask)
                samples.append(dict(mark=row['id'],frame=frame,pts=pts,rect=rect,box=geom[0],box_origin=geom[1]))
    for row in output:
        for pred in row['predictions'].values():
            pred['pts']=None
    # Preserve actual PTS for arbitrary sub-frame predictions with a small per-track support map.
    for jid in by_video:
        folder=JOBS/jid
        meta=json.loads((folder/'state.json').read_text())['meta']
        times,_=timing(meta,folder,False)
        for row in (r for r in output if r['video']==jid):
            for pred in row['predictions'].values():
                pred['pts']=frame_pts(pred['frame'],times)
    write_json('experiment_marks.json',output)
    write_json('crop_samples.json',samples)
    np.savez_compressed(OUT/'crops.npz',images=np.asarray(all_images),masks=np.asarray(all_masks))
    print(f'{len(output)} marks, {len(samples)} eligible video crops')


if __name__=='__main__':
    prepare()
