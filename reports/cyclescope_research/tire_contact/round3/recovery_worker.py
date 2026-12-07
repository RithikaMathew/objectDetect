"""Run the detector rescue and the box-free crop extraction as separate options."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import time

import cv2
import numpy as np

from dev_guard import HERE,check,log
from extract_pixels import decode
from manual_tracker import follow


def make_strip(line,polarity):
    a,b=np.asarray(line,dtype=np.float32)
    along=(b-a)/np.linalg.norm(b-a)
    normal=np.array([-along[1],along[0]],dtype=np.float32)*polarity
    start=a-along*20
    end=b+along*20
    points=np.array([start-40*normal,start+40*normal,end-40*normal],dtype=np.float32)
    transform=cv2.getAffineTransform(points,np.float32([[0,0],[63,0],[0,63]]))
    return transform


def rescue(model,video,r,image,device):
    if image is None:
        return dict(mark=r['mark'],status='decode_failed')
    pred=model.predict(image,imgsz=640,conf=.25,device=device,verbose=False)[0]
    candidates=[]
    x,y=r['point']
    for box,category in zip(pred.boxes.xyxy.cpu().numpy(),pred.boxes.cls.cpu().numpy()):
        if pred.names[int(category)].lower() not in {'person','cyclist','bicyclist','bicycle','pedestrian'}:
            continue
        x0,y0,x1,y1=box
        distance=float(np.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1)))
        if distance<=20:
            foot=float(np.hypot(x-(x0+x1)/2,y-y1))
            candidates.append((distance,foot,box.tolist()))
    if not candidates:
        return dict(mark=r['mark'],status='no_detection_near_click')
    candidates.sort(key=lambda obj:obj[:2])
    distance,foot,box=candidates[0]
    if len(candidates)>1 and abs(candidates[1][0]-distance)<4 and abs(candidates[1][1]-foot)<8:
        return dict(mark=r['mark'],status='ambiguous_candidate',candidates=len(candidates))
    before,reason_b=follow(Path(video['path']),r['frame'],box,video['fps'],24/video['fps'],-1)
    after,reason_a=follow(Path(video['path']),r['frame'],box,video['fps'],24/video['fps'],1)
    supported=len(before)>=2 and len(after)>=2
    return dict(mark=r['mark'],status='supported_bidirectional_track' if supported else 'seed_box_only_or_one_sided',
                candidates=len(candidates),seed_box=box,click_box_distance_px=distance,forward=len(after),
                backward=len(before),forward_reason=reason_a,backward_reason=reason_b,
                trajectory=[*reversed(before),[r['frame'],*box],*after])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=('gpu','strip-only'),default='gpu')
    parser.add_argument('--weights')
    parser.add_argument('--git-head',required=True)
    parser.add_argument('--shard',type=int,default=0)
    parser.add_argument('--shards',type=int,default=1)
    parser.add_argument('--requests',type=Path,default=HERE/'worker_requests.json')
    args=parser.parse_args()
    allow=HERE/'development_allowlist.json'
    allowed=json.loads(allow.read_text())
    requests=json.loads(args.requests.read_text())
    for v in requests:
        check(v['video'],allowed)
        if allowed[v['video']]!=v['fold']:
            raise PermissionError('Development fold mismatch')
    log('B0_pixel_recovery',dict(mode=args.mode,shard=args.shard,shards=args.shards,
                                weights=args.weights,detector_conf=.25,seed=20261204),
        [allow,args.requests],git_head=args.git_head)
    start=time.monotonic()
    model=None
    prefix=HERE/f'part_{args.shard}'
    images,samples,out,media=[],[],[],[]
    for v in requests[args.shard::args.shards]:
        check(v['video'],allowed)
        v['path']=v['remote'] if args.mode=='gpu' else v['local']
        cap=cv2.VideoCapture(v['path'])
        count=round(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        size=[round(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]
        valid=cap.isOpened() and count==v['frames'] and size==v['size']
        media.append(dict(video=v['video'],playback_verified=valid))
        by_frame={}
        for request in v['strips']:
            transform=make_strip(request['line'],request['polarity'])
            for f,pts in request['frames']:
                by_frame.setdefault(f,[]).append((request['mark'],pts,transform))
        timed=v['recover'] if args.mode=='gpu' else []
        targets={r['frame'] for r in timed}
        seeds={}
        if valid:
            for f,image,_ in decode(cap,set(by_frame)|targets):
                if f in targets:
                    seeds[f]=image
                for key,pts,transform in by_frame.get(f,[]):
                    images.append(cv2.warpAffine(image,transform,(64,64),borderMode=cv2.BORDER_REPLICATE))
                    samples.append(dict(mark=key,frame=f,pts=pts,box_origin='line_strip'))
        cap.release()
        for r in timed:
            if model is None and r['frame'] in seeds:
                from ultralytics import RTDETR
                model=RTDETR(args.weights)
            out.append(rescue(model,v,r,seeds.get(r['frame']),0))
        print(v['site'],len(images),len(out),flush=True)
    np.savez_compressed(prefix.with_suffix('.npz'),images=np.asarray(images))
    prefix.with_suffix('.json').write_text(json.dumps(dict(samples=samples,rescue=out,media=media,
                                       elapsed_seconds=time.monotonic()-start),indent=2)+'\n')


if __name__=='__main__':
    main()
