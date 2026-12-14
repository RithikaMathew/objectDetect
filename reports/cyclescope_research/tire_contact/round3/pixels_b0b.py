"""Generate trajectory crops and score frozen fold pose weights with no click input."""
import json
import os
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from dev_guard import HERE,check,log
from extract_pixels import decode
from prepare_experiment import crop
from train_pose import infer


def strip_matrix(line,polarity):
    a,b=np.asarray(line,dtype=np.float32)
    along=(b-a)/np.linalg.norm(b-a)
    normal=np.array([-along[1],along[0]],dtype=np.float32)*polarity
    start=a-20*along
    stop=b+20*along
    return cv2.getAffineTransform(np.float32([start-40*normal,start+40*normal,stop-40*normal]),
                                  np.float32([[0,0],[63,0],[0,63]]))


def main():
    path=HERE/'trajectory_requests.json'
    allow=HERE/'development_allowlist.json'
    allowed=json.loads(allow.read_text())
    rows=json.loads(path.read_text())
    for row in rows:
        check(row['video'],allowed)
        if row['fold']!=allowed[row['video']]:
            raise PermissionError('Development fold mismatch')
    shard=int(os.environ['SLURM_ARRAY_TASK_ID'])
    log('B0b_pixel_inference',dict(shard=shard,pose='round2 matching OOF fold',seed=20261204),
        [path,allow],git_head=os.environ['B0_HEAD'])
    images,masks,samples,strip_images,strip_samples=[],[],[],[],[]
    positives={}
    records={}
    for row in rows[shard::3]:
        work={}
        for task in row['tasks']:
            key=task['mark']
            records[key]=dict(id=key,fold=row['fold'],line_geometry=task['line'],
                              polarity=task['polarity'],human_frame=task['anchor'])
            matrix=strip_matrix(task['line'],task['polarity'])
            for slot in task['slots']:
                work.setdefault(slot['frame'],[]).append((key,slot['pts'],slot['box'],None))
            for f,pts in task['strips']:
                work.setdefault(f,[]).append((key,pts,None,matrix))
        cap=cv2.VideoCapture(row['remote'])
        for f,image,_ in decode(cap,set(work)):
            for key,pts,box,matrix in work[f]:
                if matrix is not None:
                    strip_images.append(cv2.warpAffine(image,matrix,(64,64),borderMode=cv2.BORDER_REPLICATE))
                    strip_samples.append(dict(mark=key,frame=f,pts=pts,box_origin='line_strip'))
                    continue
                r=records[key]
                result=crop(image,box,r['line_geometry'],r['polarity'])
                if result:
                    img,mask,rect=result
                    images.append(img)
                    masks.append(mask)
                    samples.append(dict(mark=key,frame=f,pts=pts,rect=rect,box_origin='trajectory'))
        cap.release()
    data=np.array(images)
    for fold in range(3):
        members=[i for i,s in enumerate(samples) if records[s['mark']]['fold']==fold]
        if not members:
            continue
        path=Path(os.environ['POSE_DIR'])/f'pose_runs/fold_{fold}/weights/last.pt'
        pred,_,_=infer(YOLO(str(path)),[samples[i] for i in members],data[members],records,'0')
        positives.update(pred)
    np.savez_compressed(HERE/f'pixels_{shard}.npz',images=data,masks=np.array(masks),strip=np.array(strip_images))
    (HERE/f'pixels_{shard}.json').write_text(json.dumps(dict(samples=samples,strip=strip_samples,pose=positives),indent=2)+'\n')


if __name__=='__main__':
    main()
