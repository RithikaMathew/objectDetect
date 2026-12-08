"""Review-only crossing recovery with shared, rider-specific video windows."""
from collections import defaultdict
from pathlib import Path
import json
import sys
from time import perf_counter

import cv2
import numpy as np
from scipy.ndimage import median_filter
from scipy.special import expit

import infer as original
from cyclescope.service import live_speed, speed_methods
from prepare_experiment import box_at
from compare import check_support
from trajectory_b0b import observed


def guided_crossing(rows,center,threshold,max_gap):
    """Require local increasing evidence with persistence on both sides."""
    if len(rows)<5:
        return None
    rows=sorted(rows,key=lambda row:row[0])
    frames=np.array([row[0] for row in rows])
    values=median_filter([row[1] for row in rows],size=3,mode='nearest')
    plausible=[]
    for i in range(2,len(rows)-1):
        distance=frames[i]-frames[i-1]
        a,b=values[i-1],values[i]
        if (not 0<distance<=max_gap or not a<=threshold<b
                or values[i-2]>threshold or values[i+1]<=threshold):
            continue
        if threshold==0 and (b-a)/distance>18:
            continue
        fraction=float((threshold-a)/(b-a))
        hit=float(frames[i-1]+fraction*distance)
        if abs(hit-center)<=8:
            plausible.append(dict(frame=hit,bracket=int(distance),support=[int(frames[i-1]),int(frames[i])]))
    return plausible[0] if len(plausible)==1 else None


def select_windows(methods,manual,track_windows):
    """Choose from saved estimates before opening any frame; one vote per family."""
    families=(('direction_shift','ridge'),('track_based','original_box'),('logistic','resnet18'),('pose',),('line_strip',))
    windows={}
    for line in (1,2):
        if str(line) in manual:
            windows[line]=(manual[str(line)],'manual-assisted')
            continue
        votes=[]
        for family in families:
            values=[methods[m][str(line)]['frame'] for m in family if str(line) in methods.get(m,{})]
            if values:
                votes.append(float(np.median(values)))
        if votes:
            center=float(np.median(votes))
            windows[line]=(center,'automatic-guided')
        elif line in track_windows:
            windows[line]=(track_windows[line]['anchor'],'track-guided')
    return windows


def candidate_boxes(track,meta,lines,cfg,recovered_boxes=None):
    """Use observed and corrected anchor boxes before bounded interpolation."""
    size=[meta['width'],meta['height']]
    box_lookup=original.box_index(track)
    for frame,box in (recovered_boxes or {}).items():
        box_lookup.setdefault(int(frame),list(map(float,box)))
    window_track={**track,'boxes':[[frame,*box] for frame,box in sorted(box_lookup.items())]}
    output={}
    for window in original.windows(window_track,lines,meta,cfg):
        number=window['mark'][1]
        output[number]=window
    return box_lookup,output,size


def observe_pose(model,samples,images,records):
    points=defaultdict(list)
    for start in range(0,len(images),128):
        batch=model.predict(images[start:start+128],imgsz=128,device='cpu',conf=.05,max_det=10,verbose=False)
        for s,result in zip(samples[start:start+128],batch):
            k=result.keypoints
            if k is None or len(k)!=1:
                continue
            x,y,c=k.data[0,0].cpu().tolist()
            h,w=result.orig_shape
            if c<.35 or not (0<x<w and 0<y<h):
                continue
            l,t,r,b=s['rect']
            contact=(l+x*(r-l)/w,t+y*(b-t)/h)
            line=records[s['mark']]
            points[s['mark']].append((s['frame'],original.signed(contact,line['geometry'])*line['polarity']))
    return points


def recover_geometry(track,meta,gate,pts,order,windows,methods,recovered_boxes=None,progress=None):
    results={}
    for name,max_gap,shift,corrections in [('original_box',1,0,False),('track_based',12,0,True),
                                          ('direction_shift',12,.4,True)]:
        started=perf_counter()
        if progress:
            progress(dict(stage='geometry',method=name,status='started'))
        anchors=live_speed.anchors(track,corrections=corrections,recovered_boxes=recovered_boxes)
        for line,(center,mode) in windows.items():
            if str(line) in methods.get(name,{}):
                continue
            geometry=gate['lines'][order[line-1]]
            nearby=[(f,p) for f,p in anchors if abs(f-center)<=16]
            if len(nearby)<2:
                continue
            displacement=np.subtract(nearby[-1][1][:2],nearby[0][1][:2])
            length=float(np.linalg.norm(displacement))
            if length<3:
                continue
            direction=displacement/length
            candidates=[]
            for (f,a),(g,b) in zip(nearby,nearby[1:]):
                gap=g-f
                step=np.linalg.norm(np.subtract(b[:2],a[:2]))
                if gap>max_gap or step>4*max(a[2],b[2],1):
                    continue
                pa=np.asarray(a[:2])+direction*shift*a[2]
                pb=np.asarray(b[:2])+direction*shift*b[2]
                u=original.speed_methods.gate_speed.crossing(pa,pb,geometry,extend=True)
                if u is None:
                    continue
                point=(pa+(pb-pa)*u).tolist()
                if not 0<=original.speed_methods.gate_speed.line_position(point,geometry)<=1:
                    continue
                frame=float(f+u*gap)
                if abs(frame-center)<=8 and not (candidates and abs(frame-candidates[-1]['frame'])<1e-6):
                    candidates.append(dict(frame=frame,pts=original.frame_pts(frame,pts),point=point,bracket=gap,
                                           source=mode,center=center,review_reason='Review local crossing from bounded box evidence'))
            if len(candidates)==1:
                results.setdefault(name,{})[str(line)]=candidates[0]
        if progress:
            progress(dict(stage='geometry',method=name,status='complete',elapsed_s=perf_counter()-started,
                          crossings=len(results.get(name,{}))))
    return results


def recover(task,weights=None,pose_model=None,progress=None):
    total_started=perf_counter()
    def report(stage,method=None,status='complete',started=None,**details):
        if progress:
            progress(dict(stage=stage,method=method,status=status,
                          elapsed_s=perf_counter()-started if started is not None else None,**details))

    video=task['id']
    if task.get('protected') or speed_methods.partition(video)=='test':
        raise PermissionError('Reserved video cannot be processed')
    track,meta,gate=task['track'],task['meta'],task['gate']
    lines=gate['lines']
    pts=task['times']
    order=original.physical_lines(lines)
    design=original.load(original.DESIGN)
    setup_started=perf_counter()
    recovered_boxes={str(frame):box for frame,box in task.get('recovered_boxes',{}).items()}
    recovered_frames={int(frame) for frame in recovered_boxes}
    boxes,track_windows,size=candidate_boxes(track,meta,lines,design['support_upgrade'],recovered_boxes)
    if len(boxes)<2:
        report('recovery_setup',started=setup_started,usable_boxes=len(boxes))
        report('recovery_complete',started=total_started,outputs=0)
        return {}
    manual=task.get('manual_guides',{})
    methods=task['methods']
    windows=select_windows(methods,manual,track_windows)
    fs=sorted(boxes)
    left,_,right,bottom=boxes[fs[0]]
    a=((left+right)/2,bottom)
    left,_,right,bottom=boxes[fs[-1]]
    b=((left+right)/2,bottom)
    records={};queue=defaultdict(list)
    desired=set(task.get('targets',('logistic','line_strip','resnet18','pose','ridge')))
    for line,(center,mode) in windows.items():
        targets={m for m in desired if str(line) not in methods.get(m,{})}
        if not targets:
            continue
        geometry=lines[order[line-1]]
        polarity=1 if original.signed(b,geometry)>original.signed(a,geometry) else -1
        records[line]=dict(center=center,mode=mode,geometry=geometry,polarity=polarity,targets=targets)
        middle=round(center)
        for frame in range(max(0,middle-20),min(meta['frames'],middle+21)):
            queue[frame].append(line)
    report('recovery_setup',started=setup_started,windows=len(records),frames=len(queue),
           targets=sorted({method for record in records.values() for method in record['targets']}))
    output=recover_geometry(track,meta,gate,pts,order,windows,methods,recovered_boxes,progress)
    if not queue:
        report('recovery_complete',started=total_started,outputs=sum(map(len,output.values())))
        return output
    samples=[];images=[];masks=[];cnn=[];strip_ids=[];strips=[]
    transforms={k:original.strip_matrix(r['geometry'],r['polarity']) for k,r in records.items()}
    decode_started=perf_counter()
    report('video_decode',status='started',frames_requested=len(queue))
    cap=cv2.VideoCapture(task['video'])
    try:
        if not cap.isOpened() or [round(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]!=size:
            raise ValueError('Playback dimensions differ from the saved track')
        for frame,im,_ in original.decode(cap,set(queue)):
            box,origin=box_at(boxes,frame,size,fs)
            for line in queue[frame]:
                rec=records[line]
                if 'line_strip' in rec['targets']:
                    strip_ids.append((line,frame))
                    transform=transforms[line]
                    strips.append(cv2.warpAffine(im,transform,(64,64),borderMode=cv2.BORDER_REPLICATE))
                if box is None or not rec['targets']-{'line_strip'}:
                    continue
                result=original.crop(im,box,rec['geometry'],rec['polarity'])
                native=original.full_crop(im,dict(box=box,line=rec['geometry'],polarity=rec['polarity']),128,.35)
                if result is None or native is None:
                    continue
                crop,mask,rect=result
                images.append(crop);masks.append(mask);cnn.append(native)
                samples.append(dict(mark=line,frame=frame,pts=original.frame_pts(frame,pts),rect=rect,box=box,
                                    box_origin='recovered_detection' if frame in recovered_frames
                                    else 'saved' if origin=='saved' else 'trajectory'))
    finally:
        cap.release()
    report('video_decode',started=decode_started,decoded_samples=len(samples),
           decoded_frames=len(queue),status='complete')
    if weights is None:
        weights=np.load(original.LINEAR)
    traces=defaultdict(lambda:defaultdict(list))
    method_started=perf_counter()
    report('classifier',method='line_strip',status='started',samples=len(strips))
    if strips and 'strip' in weights:
        for (line,f),p in zip(strip_ids,expit(original.strip_features(strips)@weights['strip'])):
            traces['line_strip'][line].append((f,float(p)))
    report('classifier',method='line_strip',started=method_started,samples=len(strips),
           transitions=sum(len(rows) for rows in traces['line_strip'].values()))
    method_started=perf_counter()
    report('classifier',method='logistic',status='started',samples=len(images))
    if images and any('logistic' in rec['targets'] for rec in records.values()) and 'classifier' in weights:
        for s,p in zip(samples,expit(original.features(images,masks)@weights['classifier'])):
            traces['logistic'][s['mark']].append((s['frame'],float(p)))
    report('classifier',method='logistic',started=method_started,samples=len(images),
           transitions=sum(len(rows) for rows in traces['logistic'].values()))
    method_started=perf_counter()
    report('classifier',method='resnet18',status='started',samples=len(cnn))
    if cnn and any('resnet18' in rec['targets'] for rec in records.values()):
        for s,p in zip(samples,original.cnn_prob(np.asarray(cnn))):
            traces['resnet18'][s['mark']].append((s['frame'],float(p)))
    report('classifier',method='resnet18',started=method_started,samples=len(cnn),
           transitions=sum(len(rows) for rows in traces['resnet18'].values()))
    method_started=perf_counter()
    report('pose',method='pose',status='started',samples=len(images))
    if images and any('pose' in rec['targets'] for rec in records.values()):
        model=pose_model if pose_model is not None else original.YOLO(str(original.POSE))
        traces['pose']=observe_pose(model,samples,images,records)
    report('pose',method='pose',started=method_started,samples=len(images),
           contacts=sum(len(rows) for rows in traces['pose'].values()))
    support=observed(track); policy=original.load(original.POLICY)['acceptance']
    for method,group in traces.items():
        for line,trace in group.items():
            rec=records[line]
            if method not in rec['targets']:
                continue
            hit=guided_crossing(trace,rec['center'],0 if method=='pose' else .5,6 if method=='pose' else 3)
            if hit is None:
                continue
            frame=hit['frame']
            note,point=check_support(support,frame,rec['geometry'],size,policy)
            if point is None:
                point=original.location(boxes,frame,rec['geometry'])
            output.setdefault(method,{})[str(line)]=dict(**hit,pts=original.frame_pts(frame,pts),point=point,
                source=rec['mode'],center=rec['center'],review_reason=note)
    # Apply the archived residual model only to its original unredetected
    # prior. A recovered/redetected prior needs its own validated coefficients.
    direct=original.predict_track(track,lines,meta,pts,design['settings'])
    width=gate.get('distance_feet')
    direct_speed=original.speed([dict(distance_ft=width,fps=meta['fps'])]*2,
                               [direct.get(1),direct.get(2)]) if width else None
    method_started=perf_counter()
    report('regression',method='ridge',status='started')
    if 'weights' in weights and not track.get('keys') and track['source']!='manual':
        for line,rec in records.items():
            prior=direct.get(line)
            candidates=[(s,im) for s,im in zip(samples,images) if s['mark']==line]
            if ('ridge' not in rec['targets'] or not prior or not candidates or
                    abs(prior['frame']-rec['center'])>8):
                continue
            row=dict(line=line-1,site=task['site'],polarity=rec['polarity'])
            x=original.descriptor(row,prior,candidates,direct_speed)
            shift=float(np.clip(((x-weights['center'])/weights['scale'])@weights['weights']+weights['offset'],-12,12))
            frame=prior['frame']+shift
            if abs(frame-rec['center'])<=8:
                output.setdefault('ridge',{})[str(line)]=dict(frame=frame,pts=original.frame_pts(frame,pts),
                    point=original.location(boxes,frame,rec['geometry']),source=rec['mode'],center=rec['center'],
                    review_reason='Ridge correction of the original geometric prior in a recovered window')
    report('regression',method='ridge',started=method_started,crossings=len(output.get('ridge',{})))
    report('recovery_complete',started=total_started,outputs=sum(map(len,output.values())))
    return output


if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(recover(original.load(Path(sys.argv[1]))),allow_nan=False))
