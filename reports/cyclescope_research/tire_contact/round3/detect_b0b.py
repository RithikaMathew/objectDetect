"""Diagnostic only: count detector boxes near the saved review click."""
import json
import os
from pathlib import Path

import cv2
import numpy as np
from ultralytics import RTDETR

from dev_guard import HERE,check,log
from extract_pixels import decode


def candidates(model,images,offsets,point,threshold,size):
    hits=[]
    for result,(ox,oy) in zip(model.predict(images,imgsz=size,conf=threshold,verbose=False,device=0),offsets):
        for data in result.boxes.data.cpu().tolist():
            x0,y0,x1,y1,conf,cat=data[:6]
            name=result.names[int(cat)].lower()
            if name not in ('person','cyclist','bicyclist','pedestrian','bicycle'):
                continue
            x0,x1=x0+ox,x1+ox
            y0,y1=y0+oy,y1+oy
            x,y=point
            dist=float(np.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1)))
            if dist<=20:
                hits.append(dict(conf=conf,box=[x0,y0,x1,y1],distance=dist,category=name))
    return sorted(hits,key=lambda r:(r['distance'],-r['conf']))[:5]


def main():
    allow=HERE/'development_allowlist.json'
    path=HERE/'diagnostic_requests.json'
    info=json.loads(path.read_text())
    allowed=json.loads(allow.read_text())
    for v in info:
        check(v['video'],allowed)
        if allowed[v['video']]!=v['fold']:
            raise PermissionError('Development fold mismatch')
    shard=int(os.environ['SLURM_ARRAY_TASK_ID'])
    weights=os.environ['B0_WEIGHTS']
    root='/orange/xiangyan/rithika/vision/vision3/'
    paths={'v3':weights,'v2':root+'finetune_runs/rtdetr_v2_overtriggers/weights/best.pt',
           'night':root+'runs/detect/finetune_runs/rtdetr_v4_night/weights/best.pt'}
    log('B0b_detection_diagnostic',dict(shard=shard,seed=20261204,conf=.05,weights=paths),
        [allow,path],git_head=os.environ['B0_HEAD'])
    models={name:RTDETR(path) for name,path in paths.items() if Path(path).is_file()}
    outputs=[]
    for v in info[shard::3]:
        cap=cv2.VideoCapture(v['remote'])
        frames={f:im for f,im,_ in decode(cap,{r['frame'] for r in v['items']})}
        cap.release()
        for r in v['items']:
            frame=frames.get(r['frame'])
            if frame is None:
                outputs.append(dict(mark=r['mark'],status='decode_failed'))
                continue
            h,w=frame.shape[:2]
            x,y=map(round,r['point'])
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            roi=gray[max(0,y-36):min(h,y+24),max(0,x-36):min(w,x+36)]
            tiles=[]; offsets=[]
            for top in (0,max(0,h-320)):
                for left in (0,max(0,(w-384)//2),max(0,w-384)):
                    tiles.append(frame[top:top+320,left:left+384])
                    offsets.append((left,top))
            variants={key+'_low':candidates(model,[frame],[(0,0)],r['point'],.05,640)
                      for key,model in models.items()}
            variants['v3_tiled']=candidates(models['v3'],tiles,offsets,r['point'],.05,640)
            outputs.append(dict(mark=r['mark'],status='ok',x_norm=x/w,y_norm=y/h,
                edge_distance_px=min(x,w-x,y,h-y),local_luma=float(roi.mean()),
                frame_luma=float(gray.mean()),variants=variants))
    (HERE/f'diag_{shard}.json').write_text(json.dumps(outputs,indent=2)+'\n')


if __name__=='__main__':
    main()
