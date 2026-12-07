"""One guarded developmental pose fit and inference per Slurm task."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import time

import cv2
import numpy as np
import yaml
from ultralytics import YOLO

from dev_guard import check,sha
from train_pose import infer

HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text())


def main():
    start=time.monotonic()
    cfg=read(HERE/'design.json')
    array=int(os.environ['SLURM_ARRAY_TASK_ID'])
    unit=read(HERE/'plan.json')[array]
    allow=read(HERE/'development_folds.json')
    train_videos=set(unit['train'])
    original=Path(os.environ['B2_ORIGINAL'])
    recovered=Path(os.environ['B2_RECOVERED'])
    labels=original/'physical_marks.json'
    samples_path=original/'crop_samples.json'
    records={r['id']:r for r in read(labels) if not r['duplicate_line'] and r['line'] is not None}
    for v in train_videos:
        check(v,allow)
        if allow[v]==unit['fold']:
            raise PermissionError('Validation video in training set')
    for r in records.values():
        check(r['video'],allow)
        if r['split']!='development' or r['fold']!=allow[r['video']]:
            raise PermissionError('Invalid development fold')
    logs=HERE/'pose_run_records'
    logs.mkdir(exist_ok=True)
    (logs/f'{array}.json').write_text(json.dumps(dict(run='B2_pose_curve_worker',partition_guard='active',
        config=unit,git_head=os.environ['B2_HEAD'],
        data_sha256={p.name:sha(p) for p in (labels,samples_path,HERE/'plan.json',HERE/'design.json')}))+'\n')
    samples=read(samples_path)
    with np.load(original/'crops.npz') as data:
        images=data['images']
    index=defaultdict(list)
    for i,s in enumerate(samples):
        r=records[s['mark']]
        if r['video'] in train_videos and s['frame']==r['human_frame']:
            x0,y0,x1,y1=s['rect']
            origin=np.array([x0,y0])
            size=np.array([x1-x0,y1-y0])
            point=(np.array(r['point'])-origin)/size
            box=((np.reshape(s['box'],(2,2))-origin)/size).clip(0,1)
            if np.all((0<=point)&(point<1)) and np.all(box[1]>box[0]):
                index[r['video']].append((i,[*box.mean(axis=0),*(box[1]-box[0]),*point]))
    rng=random.Random(unit['seed'])
    unique=[item for v in sorted(index) for item in index[v]]
    if not unique:
        raise ValueError('No training pose labels')
    source=unique.copy()
    rng.shuffle(source)
    slots=[source[i%len(source)] for i in range(cfg['pose_labels_per_epoch'])]
    scratch=Path(os.environ.get('SLURM_TMPDIR',os.environ.get('TMPDIR','/tmp')))/f'cyclescope-pose-{os.environ["SLURM_JOB_ID"]}-{array}'
    for name in ('images','labels'):
        (scratch/name/'train').mkdir(parents=True,exist_ok=True)
    for j,(i,target) in enumerate(slots):
        cv2.imwrite(str(scratch/'images/train'/f'{j}.png'),images[i])
        (scratch/'labels/train'/f'{j}.txt').write_text('0 '+' '.join(map(str,target))+' 2\n')
    spec=scratch/'data.yaml'
    spec.write_text(yaml.safe_dump(dict(path=str(scratch),train='images/train',val='images/train',
                          names={0:'cyclist'},kpt_shape=[1,3],flip_idx=[0])))
    model=YOLO(str(original/'yolo11n-pose.pt'))
    trained=model.train(data=str(spec),epochs=cfg['pose_epochs'],imgsz=128,batch=cfg['pose_batch'],
        device='0',workers=0,seed=unit['seed'],deterministic=True,pretrained=True,amp=False,plots=False,
        project=str(scratch/'runs'),name='fit',fliplr=.5,flipud=0,mosaic=0,mixup=0,
        degrees=3,translate=.07,scale=.2,patience=0,val=False,verbose=False)
    model=YOLO(str(Path(trained.save_dir)/'weights/last.pt'))
    val_indexes=[i for i,s in enumerate(samples) if records[s['mark']]['fold']==unit['fold']]
    train_indexes=[i for i,s in enumerate(samples) if records[s['mark']]['video'] in train_videos]
    train_pred,_,_=infer(model,[samples[i] for i in train_indexes],images[train_indexes],records,'0')
    val_samples=[samples[i] for i in val_indexes]
    val_images=[images[i] for i in val_indexes]
    extra=[]
    for shard in range(3):
        path=recovered/f'pixels_{shard}.json'
        manifest=read(path)
        with np.load(recovered/f'pixels_{shard}.npz') as data:
            pixels=data['images']
        for j,s in enumerate(manifest['samples']):
            r=records[s['mark']]
            if r['fold']==unit['fold']:
                val_samples.append(s)
                val_images.append(pixels[j])
                extra.append(s['mark'])
    eval_records={k:dict(r) for k,r in records.items()}
    trajectory=read(HERE/'trajectory_shift.json')
    for k in extra:
        geo=trajectory[str(k)]
        eval_records[k].update(polarity=geo['polarity'],line_geometry=geo['physical_line_geometry'])
    val_pred,_,_=infer(model,val_samples,np.asarray(val_images),eval_records,'0')
    out=HERE/'pose_results'
    out.mkdir(exist_ok=True)
    result=dict(unit=unit,train=train_pred,val=val_pred,unique_labels=len(unique),
                training_crops=len(train_indexes),elapsed=time.monotonic()-start,
                budget=cfg['pose_epochs']*cfg['pose_labels_per_epoch']//cfg['pose_batch'])
    tmp=out/f'{array}.tmp'
    tmp.write_text(json.dumps(result))
    tmp.replace(out/f'{array}.json')


if __name__=='__main__':
    main()
