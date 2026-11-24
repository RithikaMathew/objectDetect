#!/usr/bin/env python3
"""Independent detection evaluation. All-points AP, not COCO AP/mAP.

Input JSON: {clips:[{clip_id,used_for_training,raw:true,frames:[
 {frame,complete,prior_exposure,objects:[{cls,box}],predictions:[{cls,box,score}]}]}]}.
Raw predictions must be supplied for every complete frame, including empty lists.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
CLASSES=('bus','car','cyclist','other_vehicle','person','truck')

def iou(a,b):
    intersection=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union>0 else 0.

def validate(clips):
    identities=set()
    for clip in clips:
        if clip['clip_id'] in identities:raise ValueError('Duplicate clip identity')
        identities.add(clip['clip_id'])
        if clip.get('raw') is not True:raise ValueError('Raw pre-tracker detector output required; assisted tracks are ineligible')
        if not clip.get('prediction_provenance'):raise ValueError('Raw prediction provenance required')
        frames=set()
        for f in clip['frames']:
            if f['frame'] in frames:raise ValueError('Duplicate frame identity')
            frames.add(f['frame'])
            if f.get('complete') is not True:continue
            if 'predictions' not in f:raise ValueError('Missing predictions is not an empty detector result')
            for obj in f.get('objects',[])+f['predictions']:
                box=obj['box']
                if obj['cls'] not in CLASSES or len(box)!=4 or not np.isfinite(box).all() or box[2]<=box[0] or box[3]<=box[1]:raise ValueError('Invalid class/box')
            if any(not np.isfinite(p['score']) or not 0<=p['score']<=1 for p in f['predictions']):raise ValueError('Invalid confidence')

def metrics(clips,threshold=.5,score_threshold=.25,classes=CLASSES):
    frames=[(i,f) for i,c in enumerate(clips) for f in c['frames'] if f.get('complete')]
    output=[];totals=np.zeros(3,dtype=int)
    for cls in classes:
        truth={(i,f['frame']):[o for o in f['objects'] if o['cls']==cls] for i,f in frames};used={k:set() for k in truth}
        predictions=sorted([(p['score'],i,f['frame'],j,p) for i,f in frames for j,p in enumerate(f['predictions']) if p['cls']==cls],key=lambda x:(-x[0],x[1],x[2],x[3]))
        outcomes=[]
        for score,i,frame,_,p in predictions:
            k=(i,frame);candidates=[(iou(p['box'],o['box']),j) for j,o in enumerate(truth[k]) if j not in used[k]]
            best=max(candidates,default=(0,-1))
            match=best[0]>=threshold
            if match:used[k].add(best[1])
            outcomes.append((score,int(match)))
        n=sum(map(len,truth.values()));tp=sum(t for s,t in outcomes if s>=score_threshold);fp=sum(1-t for s,t in outcomes if s>=score_threshold);fn=n-tp
        ap=None
        if n:
            hits=np.cumsum([t for _,t in outcomes]);rec=hits/n;pre=hits/np.arange(1,len(hits)+1)
            mrec=np.r_[0,rec,1];mpre=np.r_[0,pre,0]
            mpre=np.maximum.accumulate(mpre[::-1])[::-1];idx=np.where(mrec[1:]!=mrec[:-1])[0]
            ap=float(np.sum((mrec[idx+1]-mrec[idx])*mpre[idx+1]))
        precision=tp/(tp+fp) if tp+fp else None;recall=tp/n if n else None
        output.append(dict(cls=cls,truth=n,tp=tp,fp=fp,fn=fn,precision=precision,recall=recall,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,ap_all_points=ap))
        totals+=np.array([tp,fp,fn])
    tp,fp,fn=map(int,totals)
    # Spatial matching irrespective of class, to reveal substitutions.
    confusion={c:{p:0 for p in (*CLASSES,'missed')} for c in (*CLASSES,'background')}
    for _,f in frames:
        pairs=sorted([(iou(g['box'],p['box']),i,j) for i,g in enumerate(f['objects']) for j,p in enumerate(f['predictions']) if p['score']>=score_threshold],reverse=True)
        a=set();b=set()
        for overlap,i,j in pairs:
            if overlap<threshold:break
            if i in a or j in b:continue
            a.add(i);b.add(j);confusion[f['objects'][i]['cls']][f['predictions'][j]['cls']]+=1
        for i,g in enumerate(f['objects']):
            if i not in a:confusion[g['cls']]['missed']+=1
        for j,p in enumerate(f['predictions']):
            if j not in b and p['score']>=score_threshold:confusion['background'][p['cls']]+=1
    return dict(iou_threshold=threshold,score_threshold=score_threshold,clips=len(clips),frames=len(frames),per_class=output,
        micro=dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None),
        mean_ap_all_points=float(np.mean([r['ap_all_points'] for r in output if r['ap_all_points'] is not None])) if any(r['truth'] for r in output) else None,confusion=confusion)

def evaluate(clips,iterations=1000,seed=20261117,classes=CLASSES):
    validate(clips)
    if not classes or not set(classes)<=set(CLASSES):raise ValueError('Invalid evaluation classes')
    if any(not set(classes)<=set(c.get('evaluation_classes',CLASSES))for c in clips):raise ValueError('Requested classes were not completely labeled in this sample')
    # Headline requires no training exposure AND no prior model familiarity.
    eligible=[];excluded=[]
    for c in clips:
        clean=[f for f in c['frames'] if f.get('complete') and f.get('prior_exposure')=='no']
        if c.get('used_for_training')=='no' and clean:eligible.append({**c,'frames':clean})
        else:excluded.append(dict(clip_id=c['clip_id'],reason='training_exposure_unknown_or_yes_or_no_complete_unexposed_frames'))
    frame_exclusions=[dict(clip_id=c['clip_id'],frame=f['frame'],complete=f.get('complete'),prior_exposure=f.get('prior_exposure'),reason='incomplete_or_prior_model_exposure_unknown_or_yes') for c in clips for f in c['frames'] if not f.get('complete') or f.get('prior_exposure')!='no']
    result=dict(evaluation_classes=list(classes),frame_exclusions=frame_exclusions,status='ok' if eligible else 'unavailable',headline_clips=len(eligible),excluded=excluded,
        method='class-specific confidence-greedy matching; all-points precision-envelope AP; IoU .3/.5; clip bootstrap',
        caveats='Not COCO AP. Already thresholded/NMS detector stream bounds AP recall. Frames are clustered by clip; sampled clips are a selected historical set. No IDF1/HOTA from isolated frames.',
        exploratory_including_exposure=[metrics(clips,t,classes=classes) for t in (.3,.5)],headline=[])
    rng=np.random.default_rng(seed)
    for t in (.3,.5):
        if not eligible:continue
        m=metrics(eligible,t,classes=classes);draws=[]
        if len(eligible)>1:
            for _ in range(iterations):draws.append(metrics([eligible[i] for i in rng.integers(len(eligible),size=len(eligible))],t,classes=classes))
        intervals={}
        for key in ('precision','recall','f1'):
            v=[d['micro'][key] for d in draws if d['micro'][key] is not None]
            intervals[key]=dict(low=float(np.quantile(v,.025)),high=float(np.quantile(v,.975)),valid_replicates=len(v)) if v else None
        v=[d['mean_ap_all_points'] for d in draws if d['mean_ap_all_points'] is not None]
        intervals['mean_ap_all_points']=dict(low=float(np.quantile(v,.025)),high=float(np.quantile(v,.975)),valid_replicates=len(v)) if v else None
        m.update(clip_bootstrap_intervals=intervals,iterations=iterations,seed=seed);result['headline'].append(m)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--iterations',type=int,default=1000);p.add_argument('--classes',nargs='+',choices=CLASSES,default=list(CLASSES));a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    try:
        if a.iterations<1:raise ValueError('At least one bootstrap iteration required')
        data=json.loads(a.input.read_text());result=evaluate(data['clips'],a.iterations,classes=a.classes)
    except Exception as exc:
        (a.out/'_FAILED').write_text(json.dumps(dict(reason=str(exc),code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())))
        raise
    result['input_sha256']=hashlib.sha256(a.input.read_bytes()).hexdigest()
    (a.out/'detection_eval.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    (a.out/('_SUCCESS' if result['status']=='ok' else '_FAILED')).write_text(json.dumps(dict(status=result['status'],reason='No eligible independent labels' if result['status']!='ok' else 'Evaluation complete',input_sha256=result['input_sha256'],code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())))
    print(a.out/'detection_eval.json')
    if result['status']!='ok':sys.exit(2)
if __name__=='__main__':main()
