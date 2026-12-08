"""Pretrained one-keypoint fine-tuning and development-only pose diagnostics."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter

HERE=Path(__file__).resolve().parent
os.environ.setdefault('YOLO_CONFIG_DIR',str(HERE/'yolo_config'))
import pose_experiment as pilot
from prepare_experiment import CFG, signed

pilot.OUT=HERE


def infer(model,samples,images,records,device,size=128,*,include_point=False):
    counts=Counter()
    detections=[]
    confidences=[]
    series=defaultdict(list)
    mark_ids={s['mark'] for s in samples}
    for start in range(0,len(samples),128):
        results=model.predict(list(images[start:start+128]),imgsz=size,device=device,conf=.05,max_det=10,verbose=False)
        for s,result in zip(samples[start:start+128],results):
            points=result.keypoints
            count=len(points) if points is not None else 0
            detections.append(count)
            if count:
                confidences.extend(points.data[:,0,2].cpu().tolist())
            if count!=1:
                counts['multiple_detections' if count else 'no_detection']+=1
                continue
            x,y,c=points.data[0,0].cpu().tolist()
            h,w=result.orig_shape
            if c<.35 or not (0<x<w and 0<y<h):
                counts['low_confidence_or_out_of_bounds']+=1
                continue
            x0,y0,x1,y1=s['rect']
            contact=[x0+x*(x1-x0)/w,y0+y*(y1-y0)/h]
            r=records[s['mark']]
            dist=signed(contact,r['line_geometry'])*r['polarity']
            series[r['id']].append((s['frame'],s['pts'],dist,c,contact))
            counts['supported_frame']+=1
    by_mark=Counter()
    predictions={}
    motion=[]
    for key in sorted(mark_ids):
        track=sorted(series[key])
        human_frame=records[key].get('human_frame')
        nearby=[(f,d,p) for f,_,d,_,p in track if human_frame is not None and abs(f-human_frame)<=3]
        if nearby:
            motion.append(dict(mark=key,sequence=nearby))
        if len(track)<5:
            by_mark['insufficient_support']+=1
            continue
        frames=np.array([r[0] for r in track])
        raw=np.array([r[2] for r in track])
        values=median_filter(raw,size=3,mode='nearest')
        if np.median(values[-3:])<=np.median(values[:3]):
            by_mark['direction_inconsistent']+=1
            continue
        brackets=[i for i in range(1,len(frames)) if frames[i]-frames[i-1]<=3 and values[i-1]<=0<values[i]]
        if len(brackets)!=1:
            by_mark['repeated_upcrossing' if brackets else 'unsupported_bracket']+=1
            continue
        i=brackets[0]
        f0,t0,d0,c0,p0=track[i-1]
        f1,t1,d1,c1,p1=track[i]
        gap=f1-f0
        if abs(d1-d0)/gap>18:
            by_mark['abrupt_jump']+=1
            continue
        fraction=float(-values[i-1]/(values[i]-values[i-1]))
        residual=float(np.median(abs(raw-values)))
        pts=t0+fraction*(t1-t0) if t0 is not None and t1 is not None else None
        proposal=dict(frame=f0+fraction*gap,pts=pts,bracket=gap,residual=residual,
                      score=min(c0,c1)/(gap*(1+residual)))
        if include_point:
            contact=(1-fraction)*np.asarray(p0)+fraction*np.asarray(p1)
            a,b=np.asarray(records[key]['line_geometry'])
            direction=b-a
            # Median filtering can shift the zero relative to the raw keypoints.
            proposal['point']=(a+direction*((contact-a)@direction)/(direction@direction)).tolist()
        predictions[key]=proposal
        by_mark['predicted']+=1
    summary=dict(frames=len(samples),marks=len(mark_ids),detection_count_histogram=dict(Counter(detections)),
                 keypoint_confidence_quantiles=np.quantile(confidences,[0,.25,.5,.75,1]).tolist() if confidences else [],
                 frame_outcomes=dict(counts),mark_outcomes=dict(by_mark))
    return predictions,summary,motion


def main():
    from ultralytics import YOLO
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',default='0')
    parser.add_argument('--epochs',type=int,default=60)
    parser.add_argument('--checkpoint',default='yolo11n-pose.pt')
    args=parser.parse_args()
    records={r['id']:r for r in json.loads((HERE/'physical_marks.json').read_text())}
    samples=json.loads((HERE/'crop_samples.json').read_text())
    assert records and all(r['split']=='development' for r in records.values())
    with np.load(HERE/'crops.npz') as archive:
        images=archive['images']
    all_predictions,diagnostics,all_motion,runs={}, {}, [], {}
    pretrained=YOLO(args.checkpoint)
    for fold in [*range(CFG['folds']), 'final']:
        spec,counts=pilot.dataset(samples,images,records,fold if fold!='final' else -1)
        if fold=='final':
            # All development labels train the final model. Validation is disabled for this fixed refit.
            import yaml
            doc=yaml.safe_load(spec.read_text())
            doc['val']=doc['train']
            spec.write_text(yaml.safe_dump(doc))
        trained=YOLO(str(pretrained.ckpt_path)).train(data=str(spec),epochs=args.epochs,imgsz=128,batch=16,
            device=args.device,workers=0,seed=CFG['seed'],deterministic=True,pretrained=True,amp=False,
            plots=False,project=str(HERE/'pose_runs'),name=f'fold_{fold}',fliplr=.5,flipud=0,mosaic=0,
            mixup=0,degrees=3,translate=.07,scale=.2,patience=0,val=fold!='final')
        path=Path(trained.save_dir)/'weights'/'last.pt'
        runs[str(fold)]=dict(labels=counts,weights=str(path.relative_to(HERE)))
        if fold=='final':
            break
        indices=[i for i,s in enumerate(samples) if records[s['mark']]['fold']==fold]
        predictions,details,motion=infer(YOLO(str(path)),[samples[i] for i in indices],images[indices],
                                         records,args.device)
        all_predictions.update(predictions)
        diagnostics[str(fold)]=details
        all_motion.extend(motion)
        (HERE/'pose_progress.json').write_text(json.dumps(runs,indent=2)+'\n')
    (HERE/'pose_development.json').write_text(json.dumps(dict(predictions=all_predictions,diagnostics=diagnostics,
             motion=all_motion,runs=runs,epochs=args.epochs,checkpoint=args.checkpoint),indent=2)+'\n')


if __name__=='__main__':
    main()
