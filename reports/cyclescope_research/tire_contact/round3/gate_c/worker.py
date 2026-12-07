"""Extract resolution-specific descriptors and blind frames from development playback."""
from collections import defaultdict
import json,os
from pathlib import Path

import cv2
import numpy as np

from dev_guard import HERE,check,log
from extract_pixels import decode


def feature(image,box,line,polarity,size,pad):
    h,w=image.shape[:2]
    x0,y0,x1,y1=box
    margin=pad*max(x1-x0,y1-y0)
    x0,y0=max(0,int(np.floor(x0-margin))),max(0,int(np.floor(y0-margin)))
    x1,y1=min(w,int(np.ceil(x1+margin))),min(h,int(np.ceil(y1+margin)))
    if x1<=x0 or y1<=y0:
        return None
    pix=cv2.resize(image[y0:y1,x0:x1],(size,size),interpolation=cv2.INTER_AREA)
    g=cv2.cvtColor(pix,cv2.COLOR_BGR2GRAY)
    a,b=np.asarray(line)
    u=b-a
    gx=np.linspace(x0,x1,size,endpoint=False)
    gy=np.linspace(y0,y1,size,endpoint=False)
    d=polarity*(u[0]*(gy[:,None]-a[1])-u[1]*(gx[None,:]-a[0]))/np.linalg.norm(u)
    mask=np.clip(128+d*5,0,255).astype('uint8')
    sx=cv2.Sobel(g,cv2.CV_32F,1,0)
    sy=cv2.Sobel(g,cv2.CV_32F,0,1)
    def small(im,n):
        return cv2.resize(im,(n,n),interpolation=cv2.INTER_AREA).ravel()/255
    cls=np.r_[small(g,12),small(mask,8),small(cv2.magnitude(sx,sy),12),1]
    hybrid=np.r_[small(g,4),small(cv2.Canny(g,50,120),3)]
    return np.r_[cls,hybrid]


def main():
    config=json.loads((HERE/'design.json').read_text())
    requests=json.loads((HERE/'requests.json').read_text())
    allowed=json.loads((HERE/'development_allowlist.json').read_text())
    shard=int(os.environ['SLURM_ARRAY_TASK_ID'])
    for v in requests:
        check(v['video'],allowed)
        if v['fold']!=allowed[v['video']]:
            raise PermissionError('Development fold mismatch')
    log('C_crop_and_blind_media',dict(seed=config['seed'],variants=config['variants'],shard=shard),
        [HERE/n for n in ('requests.json','development_allowlist.json','design.json')],git_head=os.environ['C_HEAD'],
        )
    rows,matrix,packets=[],[],[]
    blind_dir=HERE/'blind_frames'
    blind_dir.mkdir(exist_ok=True)
    for v in requests[shard::3]:
        crops,blinds=defaultdict(list),defaultdict(list)
        for s in v['crops']:
            crops[s['frame']].append(s)
        for t in v['blind']:
            packet=dict(t,frames=[])
            packets.append(packet)
            case=blind_dir/t['case']
            case.mkdir(exist_ok=True)
            for frame in range(t['start'],t['end']+1):
                blinds[frame].append((case,packet))
        cap=cv2.VideoCapture(v['remote'])
        if (not cap.isOpened() or round(cap.get(cv2.CAP_PROP_FRAME_COUNT))!=v['frames'] or
            [round(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]!=v['size']):
            cap.release()
            raise ValueError('Playback identity mismatch')
        for frame,image,pts in decode(cap,set(crops)|set(blinds)):
            for case,t in blinds[frame]:
                cv2.imwrite(str(case/f'{frame}.jpg'),image,[cv2.IMWRITE_JPEG_QUALITY,76])
                t['frames'].append([frame,pts])
            for s in crops[frame]:
                value=[feature(image,s['box'],s['line'],s['polarity'],n,p) for n,p in config['variants']]
                if all(x is not None for x in value):
                    rows.append(s|{'video':v['video']})
                    matrix.append(value)
        cap.release()
    (HERE/f'features_{shard}.json').write_text(json.dumps(rows))
    (HERE/f'blind_{shard}.json').write_text(json.dumps(packets))
    np.savez_compressed(HERE/f'features_{shard}.npz',features=np.asarray(matrix,dtype=np.float32))


if __name__=='__main__':
    main()
