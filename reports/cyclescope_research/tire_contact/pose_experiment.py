"""Train one front-contact keypoint with video-grouped development splits."""
import json
import os
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml
from scipy.ndimage import median_filter

from prepare_experiment import CFG, OUT, signed, supported_crossing, write_json


def read(name):
    return json.loads((OUT/name).read_text())

os.environ.setdefault('YOLO_CONFIG_DIR', str(OUT/'yolo_config'))


def dataset(samples, images, records, fold):
    root = OUT/'pose_dataset'/str(fold)
    for subset in ('train', 'val'):
        for kind in ('images', 'labels'):
            (root/kind/subset).mkdir(parents=True, exist_ok=True)
    counts = defaultdict(int)
    for sample, image in zip(samples, images):
        row = records[sample['mark']]
        if row['split'] != 'development' or sample['frame'] != row['human_frame']:
            continue
        x0,y0,x1,y1 = sample['rect']
        origin = np.array([x0,y0])
        size = np.array([x1-x0,y1-y0])
        point = (np.array(row['point'])-origin)/size
        if np.any(point < 0) or np.any(point >= 1):
            continue
        box = ((np.reshape(sample['box'], (2,2))-origin)/size).clip(0,1)
        if np.any(box[1]<=box[0]):
            continue
        subset = 'val' if row['fold']==fold else 'train'
        stem = str(row['id'])
        cv2.imwrite(str(root/'images'/subset/(stem+'.png')), image)
        target = [*box.mean(axis=0),*(box[1]-box[0]),*point]
        (root/'labels'/subset/(stem+'.txt')).write_text('0 '+' '.join(map(str,target))+' 2\n')
        counts[subset]+=1
    spec = root/'data.yaml'
    spec.write_text(yaml.safe_dump(dict(path=str(root),train='images/train',val='images/val',
                                        names={0:'cyclist'},kpt_shape=[1,3],flip_idx=[0])))
    return spec,dict(counts)


def predictions(model, samples, images, records, device):
    grouped = defaultdict(list)
    for start in range(0,len(samples),128):
        batch = images[start:start+128]
        inputs = [image for image in batch]
        results = model.predict(inputs, imgsz=64, device=device, conf=.05, max_det=2, verbose=False)
        for sample,result in zip(samples[start:start+128],results):
            points = result.keypoints
            if points is None or len(points)!=1:
                continue
            x,y,conf = points.data[0,0].cpu().tolist()
            h,w = result.orig_shape
            if conf < .35 or x <= 0 or y <= 0 or x>=w or y>=h:
                continue
            x0,y0,x1,y1=sample['rect']
            contact=(x0+x*(x1-x0)/w,y0+y*(y1-y0)/h)
            row=records[sample['mark']]
            dist=signed(contact,row['line_geometry'])*row['polarity']
            grouped[row['id']].append((sample['frame'],sample['pts'],dist,conf))
    out={}
    for key, series in grouped.items():
        series.sort()
        if len(series)<5:
            continue
        frames, times, raw, confidence = map(np.array, zip(*series))
        values=median_filter(raw,size=3,mode='nearest')
        if np.median(values[-3:])<=np.median(values[:3]):
            continue
        frame,gap=supported_crossing(frames,values,1,gap_limit=3)
        if frame is None:
            continue
        left=np.searchsorted(frames,frame,side='right')-1
        right=left+1
        if right>=len(frames):
            continue
        speed=abs(raw[right]-raw[left])/gap
        if speed>18:
            continue
        pts=None
        if times[left] is not None and times[right] is not None:
            pts=float(np.interp(frame,frames[[left,right]],times[[left,right]].astype(float)))
        residual=float(np.median(abs(values-raw)))
        score=float(min(confidence[left],confidence[right])/(gap*(1+residual)))
        out[key]=dict(frame=float(frame),pts=pts,score=score,bracket=int(gap),residual=residual)
    return out


def main():
    import argparse
    from ultralytics import YOLO
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',default='cpu')
    parser.add_argument('--epochs',type=int,default=8)
    args=parser.parse_args()
    records={row['id']:row for row in read('experiment_marks.json')}
    samples=read('crop_samples.json')
    with np.load(OUT/'crops.npz') as data:
        images=data['images']
    out={}
    runs={}
    for fold in range(CFG['folds']):
        spec,counts=dataset(samples,images,records,fold)
        model=YOLO('yolo11n-pose.yaml')
        trained=model.train(data=str(spec),epochs=args.epochs,imgsz=64,batch=8,
                            device=args.device,workers=0,seed=CFG['seed'],deterministic=True,
                            pretrained=False,amp=False,plots=False,project=str(OUT/'pose_runs'),
                            name=f'fold_{fold}',fliplr=0,flipud=0,mosaic=0,mixup=0)
        weights=Path(trained.save_dir)/'weights'/'last.pt'
        model=YOLO(str(weights))
        indexes=[i for i,sample in enumerate(samples)
                 if records[sample['mark']]['fold']==fold]
        out.update(predictions(model,[samples[i] for i in indexes],images[indexes],records,args.device))
        runs[fold]=dict(labels=counts,weights=str(weights.relative_to(OUT)))
    write_json('pose_development.json',dict(predictions=out,runs=runs,device=args.device,epochs=args.epochs))


if __name__=='__main__':
    main()
