"""Fit the convex learning curves on the frozen video subsets."""
import json
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
from scipy.special import expit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from dev_guard import load,log,check
from b1_models import load_pixels,descriptor,ridge
from evaluate_experiment import classifier_predictions,features,speed
from score_b0b import strip_features
from extract_ground_truth import JOBS,timing,frame_pts

ROOT=HERE.parent


def read(path):
    return json.loads(path.read_text())


def fixed_logistic(x,y,l2,steps):
    """Deterministic full-batch accelerated gradient with an iteration cap."""
    weight=np.where(y==1,.5/y.sum(),.5/(len(y)-y.sum()))
    gram=(x.T*weight)@x
    lipschitz=.25*np.linalg.eigvalsh(gram)[-1]+l2
    current=np.zeros(x.shape[1])
    momentum=current.copy()
    penalty=np.ones(x.shape[1])
    penalty[-1]=0
    for k in range(steps):
        grad=x.T@(weight*(expit(x@momentum)-y))+l2*penalty*momentum
        update=momentum-grad/lipschitz
        momentum=update+k/(k+3)*(update-current)
        current=update
    return current


def main():
    allow,all_rows=load()
    rows=[r for r in all_rows if r['line'] is not None and not r['duplicate_line']]
    records={r['id']:r for r in rows}
    cfg=read(HERE/'design.json')
    plan=read(HERE/'plan.json')
    original,recovered,used=load_pixels(records)
    a,im,mask=original
    b,im2,mask2=recovered
    box_samples=a+b
    x=features(np.concatenate([im,im2]),np.concatenate([mask,mask2]))
    strips,strip_images,base_flags=[],[],[]
    for shard in range(3):
        for root,prefix,images_key,samples_key in [(ROOT/'gpu','part','images','samples'),
                                                  (ROOT,'pixels','strip','strip')]:
            manifest=root/f'{prefix}_{shard}.json'
            pixels=root/f'{prefix}_{shard}.npz'
            used.extend([manifest,pixels])
            meta=read(manifest)[samples_key]
            assert all(s['mark'] in records for s in meta)
            strips.extend(meta)
            base_flags.extend([prefix=="part"]*len(meta))
            with np.load(pixels) as data:
                strip_images.extend(data[images_key])
    strip_x=strip_features(strip_images)
    l2=read(ROOT.parent/'round2/frozen_round2_policy.json')['classifier_l2']
    prior={int(k):v for k,v in read(ROOT/'b1_predictions.json')['direction_shift'].items()}
    branch=read(ROOT/'b1_models.json')['ridge_by_fold']
    log('B2_convex_curve',dict(seed=cfg['seed'],budget=cfg['convex_updates'],ridge='closed form',l2=l2),
        [*used,HERE/'design.json',HERE/'plan.json',ROOT/'b1_predictions.json'])
    proposals=defaultdict(list)
    for samples,images in ((a,im),(b,im2)):
        for q,image in zip(samples,images):
            proposals[q['mark']].append((q,image))
    pairs=defaultdict(list)
    for r in rows:
        pairs[r['video'],r['track']].append(r)
    speeds={k:speed(g,[prior.get(r['id']) for r in g]) for k,g in pairs.items()
            if len(g)==2 and g[0]['line']!=g[1]['line']}
    residual_ids=sorted(k for k in prior if proposals[k])
    dx=np.array([descriptor(records[k],prior[k],proposals[k],speeds.get((records[k]['video'],records[k]['track'])))
                 for k in residual_ids])
    dy=np.array([records[k]['human_frame']-prior[k]['frame'] for k in residual_ids])
    clocks={}
    crop_support={s['mark'] for s in box_samples}
    jobs=HERE/'cpu_results'
    jobs.mkdir(exist_ok=True)
    for job,unit in enumerate(plan):
        if unit['fraction']==1 and unit['rep']>0:
            continue
        path=jobs/f'{job}.json'
        train=set(unit['train'])
        fold=unit['fold']
        for v in train:
            check(v,allow)
            if allow[v]['fold']==fold:
                raise PermissionError('Validation video requested for training')
        validation={r['video'] for r in rows if r['fold']==fold}
        populations={'train':train,'val':validation}
        result={'unit':unit}
        for name,samples,matrix,limit in [('classifier_a',box_samples,x,len(a)),('line_strip',strips,strip_x,len(strips))]:
            # Follow the Gate B1 training distribution: no recovered centered pixels in training.
            fit=np.array([i<limit and records[s['mark']]['video'] in train and
                          abs(s['frame']-records[s['mark']]['human_frame'])>2 for i,s in enumerate(samples)])
            if name=='line_strip':
                fit &= np.asarray(base_flags)
            y=np.array([int(s['frame']>records[s['mark']]['human_frame']) for s in samples])
            result[name]={'training_crops':int(fit.sum()),'training_marks':len({samples[i]['mark'] for i in np.flatnonzero(fit)})}
            if fit.any() and len(set(y[fit]))==2:
                w=fixed_logistic(matrix[fit],y[fit],l2,cfg['convex_updates'])
                for population,vs in populations.items():
                    use=np.array([records[s['mark']]['video'] in vs and s['mark'] in crop_support for s in samples])
                    grouped={}
                    # When a recovered strip and the original strip overlap, use the original stream.
                    indexes=np.flatnonzero(use)
                    if name=='line_strip':
                        indexes=sorted(indexes,key=lambda i:not base_flags[i])
                    for i in indexes:
                        s=samples[i]
                        grouped.setdefault((s['mark'],s['frame']),i)
                    ix=list(grouped.values())
                    result[name][population]=classifier_predictions([samples[i] for i in ix],expit(matrix[ix]@w))
            else:
                result[name].update(train={},val={})
        fitting=np.array([i for i,k in enumerate(residual_ids) if records[k]['video'] in train])
        result['hybrid']={'training_marks':len(fitting),'training_crops':sum(min(len(proposals[residual_ids[i]]),5) for i in fitting)}
        for name,vs in populations.items():
            hybrid=dict(result['classifier_a'][name])
            fitted=ridge(dx,dy,fitting,float(branch[str(fold)])) if len(fitting) else None
            for i,k in enumerate(residual_ids):
                r=records[k]
                if r['video'] not in vs:
                    continue
                t=prior[k]['frame']+float(fitted(dx[i:i+1])[0]) if fitted else prior[k]['frame']
                if t<0:
                    continue
                if r['video'] not in clocks:
                    check(r['video'],allow)
                    folder=JOBS/r['video']
                    clocks[r['video']]=timing(read(folder/'state.json')['meta'],folder,True)[0]
                hybrid[k]=dict(prior[k],frame=t,pts=frame_pts(t,clocks[r['video']]))
            result['hybrid'][name]=hybrid
        path.write_text(json.dumps(result))
    print('Finished',len(list(jobs.glob('*.json'))),'CPU curve fits')


if __name__=='__main__':
    main()
