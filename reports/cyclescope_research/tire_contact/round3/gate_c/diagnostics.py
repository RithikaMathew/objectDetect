"""One-factor crop and temporal diagnostics on the same guarded development folds."""
import json,sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.special import expit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent)]
from dev_guard import load,check,log
import evaluate_experiment as ev
from extract_ground_truth import JOBS,frame_pts,timing
from b1_models import ridge
from write_b0b import avg_ci

SEED=20261204


def read(path):
    return json.loads(path.read_text())


def summary(rows,predictions):
    e=[(r['video'],abs(predictions[r['id']]['frame']-r['human_frame'])) for r in rows if r['id'] in predictions]
    return dict(n=len(e),eligible=len(rows),mae=avg_ci(e))


def contrast(rows,a,b):
    e=[(r['video'],abs(a[r['id']]['frame']-r['human_frame'])-abs(b[r['id']]['frame']-r['human_frame']))
       for r in rows if r['id'] in a and r['id'] in b]
    return avg_ci(e)


def main():
    allow,raw=load()
    records={r['id']:r for r in raw if r['line'] is not None and not r['duplicate_line']}
    rows=list(records.values())
    cfg=read(HERE/'design.json')
    meta,arr,source=[],[],[]
    for i in range(3):
        j=HERE/f'features_{i}.json'
        p=HERE/f'features_{i}.npz'
        source.extend([j,p])
        m=read(j)
        for s in m:
            check(s['video'],allow)
            if records[s['mark']]['video']!=s['video']:
                raise PermissionError('Development feature video mismatch')
        with np.load(p) as f:
            x=f['features']
        if len(m)!=len(x):
            raise ValueError('Feature manifest length mismatch')
        meta.extend(m)
        arr.extend(x)
    values=np.array(arr)
    log('C_one_factor_diagnostics',cfg,[*source,HERE/'design.json',ROOT/'b1_predictions.json',ROOT/'b2/image_edge_records.json'])
    by_video={}
    predictions=read(ROOT/'b1_predictions.json')
    prior={int(k):v for k,v in predictions['direction_shift'].items()}
    for k in prior:
        check(records[k]['video'],allow)
    strat=read(ROOT/'b2/image_edge_records.json')
    groups={'all':rows,'under_48px':[r for r in rows if strat[str(r['id'])]['click_edge']<48],
            'at_least_48px':[r for r in rows if strat[str(r['id'])]['click_edge']>=48]}
    variants=[f'{size}px_pad{pad:.2f}' for size,pad in cfg['variants']]+['64px_temporal']
    folds=np.array([records[m['mark']]['fold'] for m in meta])
    videos=np.array([m['video'] for m in meta])
    labels_offset=np.array([m['frame']-records[m['mark']]['human_frame'] for m in meta])
    original=np.array([m['stream']=='original' for m in meta])
    y=(labels_offset>0).astype(float)
    lookup={(s['mark'],s['frame']):i for i,s in enumerate(meta)}
    current=np.arange(len(meta))
    prev=np.array([lookup.get((s['mark'],s['frame']-1),i) for i,s in enumerate(meta)])
    next_=np.array([lookup.get((s['mark'],s['frame']+1),i) for i,s in enumerate(meta)])
    bundles=defaultdict(list)
    for i,s in enumerate(meta):
        if s['mark'] in prior:
            bundles[s['mark']].append(i)
    keys=sorted(bundles)
    residuals=np.array([records[k]['human_frame']-prior[k]['frame'] for k in keys])
    rf=np.array([records[k]['fold'] for k in keys])
    rv=np.array([records[k]['video'] for k in keys])
    passages=defaultdict(list)
    for r in rows:
        passages[r['video'],r['track']].append(r)
    auto_speed={key:ev.speed(pair,[prior.get(r['id']) for r in pair]) for key,pair in passages.items()
                if len(pair)==2 and pair[0]['line']!=pair[1]['line']}
    existing=read(ROOT/'b1_models.json')['ridge_by_fold']
    l2=read(ROOT.parent/'round2/frozen_round2_policy.json')['classifier_l2']
    plans={}
    for fold in range(3):
        rng=np.random.default_rng(SEED+fold)
        fit=np.flatnonzero((folds!=fold)&original&(abs(labels_offset)>2))
        train_r=np.flatnonzero(rf!=fold)
        fold_groups=[fit[videos[fit]==v] for v in sorted(set(videos[fit]))]
        residual_groups=[train_r[rv[train_r]==v] for v in sorted(set(rv[train_r]))]
        c=[fit]+[np.concatenate([fold_groups[i] for i in rng.integers(len(fold_groups),size=len(fold_groups))])
                 for _ in range(cfg['resamples'])]
        rr=[train_r]+[np.concatenate([residual_groups[i] for i in rng.integers(len(residual_groups),size=len(residual_groups))])
                  for _ in range(cfg['resamples'])]
        plans[fold]=(c,rr)
    stored={}
    for j,name in enumerate(variants):
        temporal=name.endswith('temporal')
        block=values[:,0 if temporal else j]
        frac=block[:,:353].astype(float)
        appearances=block[:,353:]
        if temporal:
            frac=np.column_stack([frac[:,:-1],frac[prev,:-1],frac[next_,:-1],frac[:,-1]])
            appearances=np.column_stack([appearances,appearances[prev],appearances[next_]])
        hx=[]
        for k in keys:
            r=records[k]
            ref=prior[k]
            near=sorted(bundles[k],key=lambda i:abs(meta[i]['frame']-ref['frame']))[:5]
            s=meta[near[0]]
            x0,y0,x1,y1=s['box']
            mph=auto_speed.get((r['video'],r['track']))
            hx.append(np.r_[appearances[near].mean(axis=0),((x0+x1)/2)/720,y1/480,(x1-x0)/100,(y1-y0)/100,
                         float(ref.get('polarity',r.get('polarity') or 0)),mph/15 if mph is not None else 0,mph is not None,
                         ref.get('bracket',0),ref.get('gap',0),ref.get('residual',0),ref.get('interval_width',0),
                         s['box_origin']=='trajectory',ref['frame']-s['frame'],r['line'],
                         *[r['site'].startswith(a) for a in ('Pleasant','Rinehart','West')]])
        hx=np.array(hx)
        all_c=[{} for _ in range(cfg['resamples']+1)]
        all_h=[{} for _ in range(cfg['resamples']+1)]
        for f in range(3):
            vx=folds==f
            vh=np.flatnonzero(rf==f)
            samples=[m for m,k in zip(meta,vx) if k]
            for n,(train,train_r) in enumerate(zip(*plans[f])):
                w=ev.fit_classifier(frac[train],y[train],l2)
                pp=ev.classifier_predictions(samples,expit(frac[vx]@w))
                all_c[n].update(pp)
                delta=ridge(hx,residuals,train_r,float(existing[str(f)]))(hx[vh])
                for i,d in zip(vh,delta):
                    k=keys[i]
                    r=records[k]
                    v=r['video']
                    propose=prior[k]['frame']+float(d)
                    if propose<0:
                        continue
                    if v not in by_video:
                        folder=JOBS/v
                        by_video[v]=timing(read(folder/'state.json')['meta'],folder,True)[0]
                    all_h[n][k]=dict(frame=propose,pts=frame_pts(propose,by_video[v]))
        for n in range(len(all_h)):
            all_h[n]={k:v for k,v in all_c[n].items() if k not in all_h[n]}|all_h[n]
        stored[name]=dict(classifier_a=all_c,hybrid=all_h)
        print(name,len(all_c[0]),len(all_h[0]),flush=True)
    root=variants[0]
    results={}
    for name in variants:
        results[name]={}
        for method,runs in stored[name].items():
            base=stored[root][method]
            output={}
            for g,group in groups.items():
                changes=[contrast(group,a,b) for a,b in zip(runs[1:],base[1:])]
                changes=[r['mean'] for r in changes if r]
                output[g]=dict(result=summary(group,runs[0]),against_base=contrast(group,runs[0],base[0]),
                    against_direction=contrast(group,runs[0],prior),
                    resample_change_sd=float(np.std(changes,ddof=1)) if len(changes)>1 else None,
                    resample_change_range=[min(changes),max(changes)] if changes else None)
            results[name][method]=output
    (HERE/'diagnostics.json').write_text(json.dumps(dict(results=results,direction={k:summary(g,prior) for k,g in groups.items()},
        temporal_boundary_fallback=int(np.sum((prev==current)|(next_==current))),features=len(meta)),indent=2)+'\n')


if __name__=='__main__':
    main()
