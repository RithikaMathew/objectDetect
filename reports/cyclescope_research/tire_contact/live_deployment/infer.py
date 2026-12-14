"""Run the named automatic crossing methods on a single unlabelled rider."""
from collections import defaultdict
from functools import lru_cache
import json
import os
from pathlib import Path
import sys
from time import perf_counter

HERE=Path(__file__).resolve().parent
TIRE=HERE.parent
R3=TIRE/'round3'
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT),str(TIRE),str(TIRE/'round2'),str(R3),str(R3/'gate_c'),str(R3/'support'),str(R3/'cnn'),
             str(TIRE/'speed_method_comparison')]
os.environ.setdefault('YOLO_CONFIG_DIR',str(HERE/'yolo_config'))
os.environ.setdefault('MPLCONFIGDIR',str(R3/'matplotlib_cache'))

import cv2
import numpy as np
from scipy.special import expit
import torch
from torch import nn
from torchvision.models import resnet18
from ultralytics import RTDETR, YOLO

from cyclescope.service import live_speed, speed_methods
from b1_models import descriptor
from candidate_model import physical_lines, predict_track
from evaluate_experiment import classifier_predictions, features, speed
from extract_ground_truth import box_index, frame_pts
from extract_pixels import decode
from frozen_supplement import upgrade, windows
from media import crop as full_crop
from pixels_b0b import strip_matrix
from prepare_experiment import crop, signed
from score_b0b import strip_features
from train import prep
from train_pose import infer as pose_infer

DESIGN=R3/'b2/final_evaluation_design.json'
LINEAR=HERE/'linear_models.npz'
CNN=HERE/'live-resnet18-128.pt'
POSE=TIRE/'round2/pose_final.pt'
POLICY=R3/'../speed_method_comparison/design.json'


def load(path):
    return json.loads(path.read_text())


def signature(point,line):
    a,b=np.array(line); d=b-a
    return (a+d*((point-a)@d)/(d@d)).tolist()


def location(points, frame, line):
    if not points:
        return None
    frames=sorted(points)
    if frame<frames[0] or frame>frames[-1]:
        return None
    index=int(np.searchsorted(frames,frame))
    if index and frames[index]!=frame and frames[index]-frames[index-1]>30:
        return None
    matrix=np.asarray([points[f] for f in frames])
    center=np.array([np.interp(frame,frames,(matrix[:,0]+matrix[:,2])/2),
                     np.interp(frame,frames,matrix[:,3])])
    return signature(center,line)


@lru_cache(maxsize=1)
def load_cnn():
    network=resnet18(weights=None)
    network.conv1=nn.Conv2d(4,64,kernel_size=7,stride=2,padding=3,bias=False)
    network.fc=nn.Linear(512,1)
    network.load_state_dict(torch.load(CNN,map_location='cpu',weights_only=True))
    network.eval()
    return network


def cnn_prob(images):
    network=load_cnn()
    with torch.inference_mode():
        return torch.cat([network(prep(torch.from_numpy(batch),False)).flatten().sigmoid()
                          for batch in np.array_split(images,max(1,(len(images)+31)//32))]).numpy()


@lru_cache(maxsize=2)
def load_detector(checkpoint):
    return RTDETR(checkpoint)


@lru_cache(maxsize=1)
def load_linear():
    return np.load(LINEAR)


@lru_cache(maxsize=1)
def load_pose():
    return YOLO(str(POSE))


def annotate(pred, point, reason=None):
    return {**pred,'point':point,'review_reason':reason}


def evaluate(task,progress=None):
    timings={}
    def report(method,stage,started=None,**details):
        elapsed=perf_counter()-started if started is not None else None
        if elapsed is not None:
            timings[f'{method}:{stage}']=elapsed
        if progress:
            progress(dict(stage=stage,method=method,status='complete' if started is not None else 'started',
                          elapsed_s=elapsed,**details))

    if task['protected']:
        raise PermissionError('Protected video cannot be processed by live inference')
    track,gate,meta=task['track'],task['gate'],task['meta']
    lines=gate['lines']
    if len(lines)!=2:
        raise ValueError('Set both timing lines before running automatic methods.')
    design=load(DESIGN)
    params=design['settings']
    supplement=design['support_upgrade']
    path=Path(task['video'])
    timestamps=task['times']
    boxes=box_index(track)
    ordered=physical_lines(lines)
    started=perf_counter();report('direction_shift','geometry')
    direct=predict_track(track,lines,meta,timestamps,params)
    report('direction_shift','geometry',started,crossings=len(direct))
    saved={name:{int(line):hit for line,hit in points.items()} for name,points in task.get('saved',{}).items()}
    original_frozen={str(track['id']):direct}
    recovered_boxes={}
    # The supplemental pass checks other active tracks for competing detections.
    if len(boxes)>1 and 'direction_shift' not in saved:
        has_support=len(direct)==2 and all(q.get('review_reason') in (None,'track_gap') for q in direct.values())
        if not has_support:
            started=perf_counter();report('direction_shift','supplemental_detection')
            det=load_detector(str(ROOT/supplement['checkpoint']))
            original_frozen,recovered=upgrade([track],original_frozen,lines,meta,timestamps,path,det,'cpu',
                supplement,return_boxes=True,reference_boxes=task.get('other_boxes',{}))
            recovered_boxes=recovered.get(str(track['id']),{})
            report('direction_shift','supplemental_detection',started,recovered_boxes=len(recovered_boxes))
    frozen={k:annotate(p,location(boxes,p['frame'],lines[ordered[k-1]]),p.get('review_reason'))
            for k,p in original_frozen.get(str(track['id']),{}).items()}
    def track_crossings(allow_gap,corrections,share_recovered=False):
        hits,_,_=live_speed.estimate(track,meta,gate,timestamps,allow_gap=allow_gap,
            corrections=corrections,recovered_boxes=recovered_boxes if share_recovered else None)
        return {ordered.index(slot)+1:annotate(hit,hit['point'],
                'Crossing is on a line extension' if hit['extension'] else
                'Crossing interpolated across missing boxes' if hit['gap'] is not None else None)
                for slot,hit in hits.items()}

    started=perf_counter();report('original_box','geometry')
    original_hits=saved.get('original_box') or track_crossings(False,False)
    report('original_box','geometry',started,crossings=len(original_hits))
    started=perf_counter();report('track_based','geometry')
    track_hits=track_crossings(True,True,True)
    report('track_based','geometry',started,crossings=len(track_hits))
    methods=dict(original_box=original_hits,track_based=track_hits,
                 direction_shift=frozen, ridge={}, logistic={}, resnet18={}, line_strip={}, pose={})
    methods.update(saved)
    shared_boxes={**boxes,**{int(frame):list(map(float,box)) for frame,box in recovered_boxes.items()}}
    shared_track={**track,'boxes':[[frame,*box] for frame,box in sorted(shared_boxes.items())]}
    tasks=windows(shared_track,lines,meta,supplement)
    if not tasks or len(shared_boxes)<2:
        return dict(methods=methods,recovered_boxes=recovered_boxes,timings=timings)
    frames=sorted(shared_boxes)
    a,b=shared_boxes[frames[0]],shared_boxes[frames[-1]]
    before=[(a[0]+a[2])/2,a[3]]
    after=[(b[0]+b[2])/2,b[3]]
    records={}
    queue=defaultdict(list)
    for t in tasks:
        slot=t['mark'][1]
        line=t['line']
        polarity=1 if signed(after,line)>signed(before,line) else -1
        records[slot]=dict(id=slot,line=slot-1,line_geometry=line,polarity=polarity,site=task['site'])
        anchor=round(direct[slot]['frame']) if slot in direct else t['anchor']
        transform=strip_matrix(line,polarity)
        for frame in range(max(0,anchor-24),min(meta['frames'],anchor+25)):
            queue[frame].append((slot,t['slots'].get(frame),transform))
    samples=[];images=[];masks=[];native=[];strip_samples=[];strips=[]
    started=perf_counter();report('video_decode','decode',None,requested_frames=len(queue))
    cap=cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened() or [round(cap.get(key)) for key in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]!=[meta['width'],meta['height']]:
            raise ValueError('The playback video could not be opened with the saved image size.')
        for f,image,_ in decode(cap,set(queue)):
            for slot,box,transform in queue[f]:
                sample=dict(mark=slot,frame=f,pts=frame_pts(f,timestamps),
                            box_origin='recovered_detection' if f in recovered_boxes else
                            'saved' if f in boxes else 'trajectory')
                strip_samples.append(sample)
                strips.append(cv2.warpAffine(image,transform,(64,64),borderMode=cv2.BORDER_REPLICATE))
                if box is None:
                    continue
                rec=records[slot]
                cropped=crop(image,box,rec['line_geometry'],rec['polarity'])
                full=full_crop(image,dict(box=box,line=rec['line_geometry'],polarity=rec['polarity']),128,.35)
                if cropped is None or full is None:
                    continue
                im,mask,rect=cropped
                samples.append(dict(sample,rect=rect,box=box))
                images.append(im)
                masks.append(mask)
                native.append(full)
    finally:
        cap.release()
    report('video_decode','decode',started,frames_decoded=len(queue),rider_crops=len(samples),line_strips=len(strips))
    weights=load_linear()
    started=perf_counter();report('line_strip','classifier',None,samples=len(strips))
    strips_pred=classifier_predictions(strip_samples,expit(strip_features(strips)@weights['strip'])) if strips and 'line_strip' not in saved else {}
    report('line_strip','classifier',started,predictions=len(strips_pred))
    started=perf_counter();report('logistic','classifier',None,samples=len(images))
    logistic=classifier_predictions(samples,expit(features(images,masks)@weights['classifier'])) if samples and 'logistic' not in saved else {}
    report('logistic','classifier',started,predictions=len(logistic))
    started=perf_counter();report('resnet18','classifier',None,samples=len(native))
    cnn=classifier_predictions(samples,cnn_prob(np.asarray(native))) if native and 'resnet18' not in saved else {}
    report('resnet18','classifier',started,predictions=len(cnn))
    started=perf_counter();report('pose','keypoint_inference',None,samples=len(images))
    pose=pose_infer(load_pose(),samples,images,records,'cpu',include_point=True)[0] if images and 'pose' not in saved else {}
    report('pose','keypoint_inference',started,predictions=len(pose))
    meta_rows=[dict(distance_ft=gate.get('distance_feet'),fps=meta['fps'])]*2
    direct_speed=speed(meta_rows,[direct.get(1),direct.get(2)]) if gate.get('distance_feet') else None
    footprint={t['mark'][1]:t['slots'] for t in tasks}
    settings=load(POLICY)['acceptance']
    from compare import check_support
    from trajectory_b0b import observed
    observed_trace=observed(track)
    # The ridge was fitted to unredetected Direction Shift inputs.
    same_prior=set(frozen)==set(direct) and all(p['frame']==direct[k]['frame'] for k,p in frozen.items())
    started=perf_counter();report('ridge','residual_correction')
    for k,r in records.items():
        line=r['line_geometry']
        prior=frozen.get(k)
        descriptors=[(sample,image) for sample,image in zip(samples,images) if sample['mark']==k]
        if 'ridge' not in saved and same_prior and prior and descriptors and not track.get('keys') and track['source']!='manual':
            x=descriptor(r,prior,descriptors,direct_speed)
            shift=float(np.clip(((x-weights['center'])/weights['scale'])@weights['weights']+weights['offset'],-12,12))
            frame=prior['frame']+shift
            if 0<=frame<meta['frames']:
                methods['ridge'][k]=dict(frame=frame,pts=frame_pts(frame,timestamps),source='ridge',prior_frame=prior['frame'])
        for name,proposals in [('logistic',logistic),('resnet18',cnn),('line_strip',strips_pred),('pose',pose)]:
            if k in proposals:
                methods[name][k]=proposals[k]
        for name in ('ridge','logistic','resnet18','line_strip','pose'):
            if k in methods[name] and name not in saved:
                hit=methods[name][k]
                reason,_=check_support(observed_trace,hit['frame'],line,[meta['width'],meta['height']],settings)
                point=hit.get('point')
                if point is None:
                    point=location(shared_boxes|footprint[k],hit['frame'],line)
                methods[name][k]=annotate(hit,point,reason)
    report('ridge','residual_correction',started,predictions=len(methods['ridge']))
    return dict(methods=methods,recovered_boxes=recovered_boxes,timings=timings)


if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(evaluate(load(Path(sys.argv[1]))),allow_nan=False))
