"""Development-only residual model and pixel uncertainty features."""
from collections import defaultdict
import json
import os
import sys

import cv2
import numpy as np
from scipy.special import expit

from dev_guard import HERE,load,check,log
os.environ.setdefault('MPLCONFIGDIR',str(HERE/'matplotlib_cache'))
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
import evaluate_experiment as ev
from extract_ground_truth import JOBS,timing,frame_pts
from gate_a import metrics
from score_b0b import lenses,variability

SEED=20261204
RIDGE=(.1,1.,10.)
REPEATS=12


def read(name):
    return json.loads((HERE/name).read_text())


def write(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def load_pixels(records):
    original=read('crop_samples.json')
    if not all(s['mark'] in records for s in original):
        raise PermissionError('Original crop outside development')
    with np.load(HERE/'original_dev_pixels.npz') as data:
        images=data['images']
    masks=np.asarray(lenses(original,records))
    recovered,recovered_images,recovered_masks=[],[],[]
    inputs=[HERE/'crop_samples.json',HERE/'original_dev_pixels.npz']
    for shard in range(3):
        path=HERE/f'pixels_{shard}.json'
        npz=HERE/f'pixels_{shard}.npz'
        inputs.extend([path,npz])
        samples=json.loads(path.read_text())['samples']
        if not all(s['mark'] in records for s in samples):
            raise PermissionError('Recovered crop outside development')
        recovered.extend(samples)
        with np.load(npz) as data:
            recovered_images.extend(data['images'])
            recovered_masks.extend(data['masks'])
    return (original,images,masks),(recovered,np.asarray(recovered_images),np.asarray(recovered_masks)),inputs


def probability(records,original,recovered,l2):
    a,im,mask=original
    b,new_images,new_mask=recovered
    x=ev.features(im,mask)
    x_flip=ev.features(im[:,:,::-1],mask[:,:,::-1])
    y=ev.features(new_images,new_mask)
    y_flip=ev.features(new_images[:,:,::-1],new_mask[:,:,::-1])
    folds=np.array([records[s['mark']]['fold'] for s in a])
    new_folds=np.array([records[s['mark']]['fold'] for s in b])
    offsets=np.array([s['frame']-records[s['mark']]['human_frame'] for s in a])
    labels=(offsets>0).astype(float)
    by_mark=defaultdict(list)
    tta={}
    for fold in range(3):
        train=(folds!=fold)&(abs(offsets)>2)
        weights=ev.fit_classifier(x[train],labels[train],l2)
        for samples,normal,flipped,flags in [(a,x,x_flip,folds==fold),(b,y,y_flip,new_folds==fold)]:
            selected=[s for s,flag in zip(samples,flags) if flag]
            logits=normal[flags]@weights
            tta.update(ev.classifier_predictions(selected,expit(flipped[flags]@weights)))
            for s,z in zip(selected,logits):
                by_mark[s['mark']].append((s['frame'],float(z)))
    return by_mark,tta


def descriptor(row,prior,ranked,auto_mph):
    sequence=sorted(ranked,key=lambda item:abs(item[0]['frame']-prior['frame']))[:5]
    appearance=[]
    for _,im in sequence:
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        base=cv2.resize(gray,(4,4),interpolation=cv2.INTER_AREA)/255
        edges=cv2.Canny(gray,50,120)
        appearance.append(np.r_[base.ravel(),cv2.resize(edges,(3,3),interpolation=cv2.INTER_AREA).ravel()/255])
    sample,im=sequence[0]
    box=sample.get('box') or sample['rect']
    x0,y0,x1,y1=box
    br=prior.get('bracket',0)
    return np.r_[np.mean(appearance,axis=0),((x0+x1)/2)/720,y1/480,(x1-x0)/100,(y1-y0)/100,
                 float(prior.get('polarity',row.get('polarity') or 0)),
                 auto_mph/15 if auto_mph is not None else 0,auto_mph is not None,
                 br,prior.get('gap',0),prior.get('residual',0),prior.get('interval_width',0),
                 sample['box_origin']=='trajectory',prior['frame']-sample['frame'],
                 row['line'],*[row['site'].startswith(s) for s in ('Pleasant','Rinehart','West')]]


def ridge(x,y,ids,alpha):
    training=x[ids]
    center=training.mean(axis=0)
    scale=np.maximum(training.std(axis=0),.03)
    matrix=(training-center)/scale
    offset=y[ids].mean()
    weights=np.linalg.solve(matrix.T@matrix+alpha*np.eye(matrix.shape[1]),matrix.T@(y[ids]-offset))
    return lambda test: np.clip((test-center)/scale@weights+offset,-12,12)


def main():
    allow,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    records={r['id']:r for r in rows}
    before=read('trajectory_scored_predictions.json')['after']
    models={name:{int(k):v for k,v in proposals.items()} for name,proposals in before.items()}
    if not all(k in records for model in models.values() for k in model):
        raise PermissionError('Predictions outside development allowlist')
    o,r,inputs=load_pixels(records)
    l2path=HERE.parent/'round2/frozen_round2_policy.json'
    l2=json.loads(l2path.read_text())['classifier_l2']
    log('B1_hybrid_and_TTA',dict(seed=SEED,resampling=REPEATS,ridge_grid=RIDGE,frame_clip=12,
                               TTA='horizontal reflection, including line mask',l2=l2),
        [*inputs,l2path,HERE/'trajectory_scored_predictions.json',HERE/'physical_marks.json'])
    by_mark,tta=probability(records,o,r,l2)
    ranked=defaultdict(list)
    for media in (o,r):
        for sample,image in zip(media[0],media[1]):
            ranked[sample['mark']].append((sample,image))
    prior=models['direction_shift']
    passages=defaultdict(list)
    for row in rows:
        passages[row['video'],row['track']].append(row)
    speeds={key:ev.speed(pair,[prior.get(r['id']) for r in pair])
            for key,pair in passages.items() if len(pair)==2 and pair[0]['line']!=pair[1]['line']}
    keys=sorted(k for k in prior if ranked[k])
    x=np.array([descriptor(records[k],prior[k],ranked[k],speeds.get((records[k]['video'],records[k]['track']))) for k in keys])
    y=np.array([records[k]['human_frame']-prior[k]['frame'] for k in keys])
    fold_id=np.array([records[k]['fold'] for k in keys])
    video=np.array([records[k]['video'] for k in keys])
    corrected={}
    choices={}
    bagged=[{} for _ in range(REPEATS)]
    rng=np.random.default_rng(SEED)
    for fold in range(3):
        fit=np.flatnonzero(fold_id!=fold)
        v=np.flatnonzero(fold_id==fold)
        inner=sorted(set(fold_id[fit]))
        def loss(alpha):
            errors=[]
            for f in inner:
                a=fit[fold_id[fit]!=f]
                b=fit[fold_id[fit]==f]
                errors.extend(abs(ridge(x,y,a,alpha)(x[b])-y[b]))
            return np.mean(errors)
        alpha=min(RIDGE,key=loss)
        choices[fold]=alpha
        corrected.update({keys[i]:float(d) for i,d in zip(v,ridge(x,y,fit,alpha)(x[v]))})
        groups=[fit[video[fit]==v] for v in sorted(set(video[fit]))]
        for repeat in bagged:
            training=np.concatenate([groups[i] for i in rng.integers(len(groups),size=len(groups))])
            repeat.update({keys[i]:dict(frame=prior[keys[i]]['frame']+float(d)) for i,d in
                           zip(v,ridge(x,y,training,alpha)(x[v]))})
    clocks={}
    hybrid={}
    for row in rows:
        k=row['id']
        if k in corrected:
            check(row['video'],allow)
            if row['video'] not in clocks:
                folder=JOBS/row['video']
                clocks[row['video']]=timing(json.loads((folder/'state.json').read_text())['meta'],folder,True)[0]
            frame=prior[k]['frame']+corrected[k]
            if frame<0:
                continue
            hybrid[k]=dict(prior[k],frame=frame,pts=frame_pts(frame,clocks[row['video']]),hybrid_source='residual')
        elif k in prior:
            hybrid[k]=dict(prior[k],hybrid_source='prior_only')
        elif k in models['classifier_a']:
            hybrid[k]=dict(models['classifier_a'][k],hybrid_source='pixel_fallback')
    models['hybrid']=hybrid
    common=[r for r in rows if all(r['id'] in m for m in models.values())]
    res_rows=[r for r in rows if r['id'] in corrected]
    result=dict(all={k:metrics(rows,m) for k,m in models.items()},
        common={k:metrics(common,m) for k,m in models.items()},
        residual_pairs={k:metrics(res_rows,models[k]) for k in ('direction_shift','hybrid')},
        branches={name:metrics(rows,{k:v for k,v in hybrid.items() if v['hybrid_source']==name})
                  for name in ('residual','prior_only','pixel_fallback')},
        training_video_resampling=variability(res_rows,bagged),ridge_by_fold=choices,
        missing=len(rows)-len(hybrid))
    write('b1_models.json',result)
    write('b1_predictions.json',models)
    write('b1_probability.json',dict(logits_by_mark=by_mark,tta=tta))
    print('Hybrid',len(hybrid),'residual corrections',len(corrected),'common',len(common))


if __name__=='__main__':
    main()
