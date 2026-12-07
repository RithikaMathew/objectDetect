"""Extract native-pixel crops from guarded development playback clips."""
from collections import defaultdict
import json
import os
from pathlib import Path

import cv2
import numpy as np
from dev_guard import HERE,check,log
from extract_pixels import decode


def crop(image,s,size,pad):
    h,w=image.shape[:2]
    x0,y0,x1,y1=s['box']
    margin=pad*max(x1-x0,y1-y0)
    x0,y0=max(0,int(np.floor(x0-margin))),max(0,int(np.floor(y0-margin)))
    x1,y1=min(w,int(np.ceil(x1+margin))),min(h,int(np.ceil(y1+margin)))
    if x1<=x0 or y1<=y0:
        return None
    pixels=cv2.resize(image[y0:y1,x0:x1],(size,size),interpolation=cv2.INTER_AREA)
    a,b=np.array(s['line'])
    u=b-a
    gx=np.linspace(x0,x1,size,endpoint=False)
    gy=np.linspace(y0,y1,size,endpoint=False)
    distance=s['polarity']*(u[0]*(gy[:,None]-a[1])-u[1]*(gx[None,:]-a[0]))/np.linalg.norm(u)
    mask=np.clip(128+5*distance,0,255).astype('uint8')
    return np.dstack([pixels[:,:,::-1],mask])


def main():
    plan=HERE/'requests.json'
    allowed_path=HERE/'development_folds.json'
    cfg_path=HERE/'design.json'
    allowed=json.loads(allowed_path.read_text())
    cfg=json.loads(cfg_path.read_text())
    requests=json.loads(plan.read_text())
    for item in requests:
        check(item['video'],allowed)
        if allowed[item['video']]!=item['fold']:
            raise PermissionError('Development fold mismatch')
    shard=int(os.environ['SLURM_ARRAY_TASK_ID'])
    log('CNN_native_media',dict(seed=cfg['seed'],shard=shard),[plan,allowed_path,cfg_path],git_head=os.environ['CNN_HEAD'])
    grouped={sz:[] for sz in cfg['comparison_sizes']}
    samples=[]
    for v in requests[shard::3]:
        work=defaultdict(list)
        for s in v['crops']:
            work[s['frame']].append(s)
        if not work:
            continue
        cap=cv2.VideoCapture(v['remote'])
        if not cap.isOpened() or round(cap.get(cv2.CAP_PROP_FRAME_COUNT))!=v['frames'] or (
            [round(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]!=v['size']):
            raise ValueError('Development playback metadata mismatch')
        for frame,image,_ in decode(cap,set(work)):
            for s in work[frame]:
                x={sz:crop(image,s,sz,cfg['pad']) for sz in grouped}
                if all(v is not None for v in x.values()):
                    for sz in grouped:
                        grouped[sz].append(x[sz])
                    samples.append({k:s[k] for k in ('mark','frame','pts','stream','box_origin')}|{'video':v['video']})
        cap.release()
        print(v['video'],len(samples),flush=True)
    for sz,images in grouped.items():
        np.save(HERE/f'images_{sz}_{shard}.npy',np.array(images,dtype=np.uint8))
    (HERE/f'samples_{shard}.json').write_text(json.dumps(samples,separators=(',',':')))


if __name__=='__main__':
    main()
