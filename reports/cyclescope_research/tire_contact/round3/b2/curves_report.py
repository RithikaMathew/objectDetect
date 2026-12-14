"""Aggregate video-grouped development learning curves and bootstrap bands."""
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log
from b1_triage import choose,interval
from evaluate_experiment import speed

os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'matplotlib_cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

METHODS=('classifier_a','pose_b','hybrid','line_strip')
OUTCOMES=('frame_mae','within_2','coverage','speed_mae','speed_accept_coverage','speed_accept_precision')


def read(path):
    return json.loads(path.read_text())


def config():
    return read(HERE/'design.json')


def pair_groups(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r['video'],r['track']].append(r)
    return [g for g in groups.values() if len(g)==2 and g[0]['line']!=g[1]['line']]


def pair_data(g,model):
    human=speed(g,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in g])
    values=[model.get(r['id']) for r in g]
    predicted=speed(g,values)
    scores=[p.get('score') if p else None for p in values]
    quality=-min(scores) if all(s is not None for s in scores) else None
    return human,predicted,quality


def fixed_thresholds(rows,models,config):
    groups=pair_groups(rows)
    output={}
    for method,model in models.items():
        items=[]
        for g in groups:
            h,p,q=pair_data(g,model)
            if h is not None:
                items.append(dict(video=g[0]['video'],fold=g[0]['fold'],error=abs(h-p) if p is not None else None,
                                  signals={'quality':q} if q is not None else {}))
        output[method]={fold:choose([r for r in items if r['fold']!=fold],['quality'],
                                    config['speed_precision_target'],1) for fold in range(3)}
    return output


def scoring(rows,model,threshold):
    v=defaultdict(lambda:np.zeros(9))
    for r in rows:
        d=v[r['video']]
        d[0]+=1
        p=model.get(r['id'])
        if p:
            e=abs(p['frame']-r['human_frame'])
            d[1]+=1
            d[2]+=e
            d[3]+=e<=2
    for g in pair_groups(rows):
        h,p,q=pair_data(g,model)
        if h is None:
            continue
        d=v[g[0]['video']]
        d[4]+=1
        if p is not None:
            e=abs(p-h)
            d[5]+=1
            d[6]+=e
            if threshold and q is not None and q<=threshold['threshold']:
                d[7]+=1
                d[8]+=e<=1
    return v


def outcomes(block):
    a=np.asarray(block,float)
    top=a[..., [2,3,1,6,7,8]]
    bottom=a[..., [1,1,0,5,4,7]]
    return np.divide(top,bottom,out=np.full_like(top,np.nan),where=bottom>0)


def finite(x):
    return float(x) if np.isfinite(x) else None


def pack(p,b):
    result={}
    for j,name in enumerate(OUTCOMES):
        result[name]=dict(value=finite(p[j]),ci=interval([float(v) for v in b[:,j] if np.isfinite(v)]))
    return result


def projected_gain(x,y):
    valid=np.isfinite(y)
    if valid.sum()<3:
        return None
    x=np.asarray(x)[valid]
    y=np.asarray(y)[valid]
    ref=max(x)
    best=None
    for c in np.geomspace(.12,2.5,24):
        z=(x/ref)**(-c)
        zc=z-z.mean()
        b=max(0.,float(zc@(y-y.mean())/(zc@zc)))
        a=max(0.,float(np.mean(y-b*z)))
        if a==0:
            b=max(0.,float(z@y/(z@z)))
        err=float(np.sum((a+b*z-y)**2))
        if best is None or err<best[0]:
            best=(err,a,b,c)
    _,a,b,c=best
    return float(1-(a+b*2**(-c))/(a+b)) if a+b else None


def analyze(result,x,arrays):
    y=np.array([result[str(f)]['frame_mae']['value'] if result[str(f)]['frame_mae']['value'] is not None else np.nan
                for f in config()['fractions']])
    x=np.array(x)
    i,j=2,4
    point=1-y[j]/y[i] if y[i]>0 else np.nan
    pre,post=arrays[:,i],arrays[:,j]
    gains=1-np.divide(post,pre,out=np.full_like(pre,np.nan),where=pre>0)
    observed_ci=interval([v for v in gains if np.isfinite(v)])
    prediction=projected_gain(x,y)
    predicted_ci=interval([projected_gain(x,b) for b in arrays])
    verdict='inconclusive'
    if observed_ci and point>.15 and observed_ci[0]>0 and prediction is not None and prediction>=.10:
        verdict='data-limited'
    elif observed_ci and point<.05 and observed_ci[0]<=0<=observed_ci[1]:
        verdict='plateau'
    return dict(change_50_to_100=finite(point),change_ci=observed_ci,doubling_gain=prediction,doubling_ci=predicted_ci,verdict=verdict)


def draw(results):
    metrics=('frame_mae','within_2','coverage','speed_mae','speed_accept_coverage')
    names={'frame_mae':'Frame MAE','within_2':'Within ±2 of proposals','coverage':'Crossing coverage',
           'speed_mae':'Speed MAE (mph)','speed_accept_coverage':'Speed policy coverage'}
    for population,sites in results.items():
        for site,methods in sites.items():
            fig,axes=plt.subplots(2,3,figsize=(12.5,6.8))
            for ax,metric in zip(axes.flat,metrics):
                for meth,doc in methods.items():
                    blocks=[doc['validation'][str(f)] for f in config()['fractions']]
                    x=np.asarray([g['training_videos'] for g in blocks])
                    y=np.asarray([g[metric]['value'] if g[metric]['value'] is not None else np.nan for g in blocks])
                    pts=[g[metric]['ci'] or [np.nan,np.nan] for g in blocks]
                    ax.plot(x,y,marker='o',label=meth)
                    ax.fill_between(x,[p[0] for p in pts],[p[1] for p in pts],alpha=.12)
                ax.set(title=names[metric],xlabel='Training videos')
            axes.flat[-1].axis('off')
            handles,labels=axes.flat[0].get_legend_handles_labels()
            axes.flat[-1].legend(handles,labels,loc='center')
            fig.suptitle(f'Development, exploratory · {site} · {population}')
            fig.tight_layout()
            fig.savefig(HERE/f'curves_{population}_{site.replace(" ","_")}.png',dpi=145)
            plt.close(fig)


def main():
    cfg=config()
    plan=read(HERE/'plan.json')
    allowed,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    ids={r['id'] for r in rows}
    edge=read(HERE/'image_edge_records.json')
    detected={int(k) for k,r in edge.items() if r['clipped_evidence']=='detected_within_2_frames'}
    methods={k:{int(i):p for i,p in v.items()} for k,v in read(ROOT/'b1_predictions.json').items() if k in METHODS}
    thresholds=fixed_thresholds(rows,methods,cfg)
    (HERE/'curve_speed_thresholds.json').write_text(json.dumps(thresholds,indent=2)+'\n')
    log('B2_curve_aggregate',dict(seed=cfg['seed'],unit='development videos',resamples=cfg['bootstrap_draws']),
        [HERE/n for n in ('plan.json','design.json','image_edge_records.json','curve_speed_thresholds.json')])
    jobs={}
    available={'pose_b':0,'convex':0}
    for j,unit in enumerate(plan):
        for n,kind in [('cpu_results','convex'),('pose_results','pose_b')]:
            path=HERE/n/f'{j}.json'
            if path.is_file():
                doc=read(path)
                assert doc['unit']==unit
                jobs[j,kind]=doc
                available[kind]+=1
    if '--partial' not in sys.argv and available!={'pose_b':69,'convex':63}:
        raise SystemExit(f'Incomplete scheduled learning curves: {available}')
    sites=['Overall',*sorted({r['site'] for r in rows})]
    tables={}
    samples=[]
    rng=np.random.default_rng(cfg['seed'])
    draws=cfg['bootstrap_draws']
    for population in ('all_eligible','detected_box'):
        tables[population]={}
        for site in sites:
            use=[r for r in rows if (site=='Overall' or r['site']==site) and (population=='all_eligible' or r['id'] in detected)]
            by_fold={f:[r for r in use if r['fold']==f] for f in range(3)}
            videos={f:sorted({r['video'] for r in group}) for f,group in by_fold.items()}
            draws_by_video={f:rng.integers(len(v),size=(draws,len(v))) if v else np.empty((draws,0),int)
                            for f,v in videos.items()}
            tables[population][site]={}
            for method in METHODS:
                pools={}
                for (j,kind),doc in jobs.items():
                    if (method=='pose_b')!=(kind=='pose_b'):
                        continue
                    u=plan[j]
                    fold=u['fold']
                    d=doc if method=='pose_b' else doc[method]
                    val={int(k):v for k,v in d['val'].items()}
                    train={int(k):v for k,v in d['train'].items()}
                    if not all(k in ids for k in [*val,*train]):
                        raise PermissionError('Curve output outside guarded development rows')
                    assert all(next(r for r in rows if r['id']==k)['fold']==fold for k in val)
                    validation=scoring(by_fold[fold],val,thresholds[method][fold])
                    training=scoring([r for r in use if r['video'] in u['train']],train,None)
                    matrix=np.array([validation[v] for v in videos[fold]]).reshape(-1,9)
                    ts=np.sum(list(training.values()),axis=0) if training else np.zeros(9)
                    pools.setdefault((u['fraction'],fold),[]).append((matrix,ts,
                        len(u['train']),d['unique_labels'] if method=='pose_b' else d['training_marks'],d['training_crops']))
                summaries={}
                trains={}
                seed_results={}
                if method=='pose_b' and all(len(pools.get((1.0,f),[]))==3 for f in range(3)):
                    for rep,seed in enumerate(cfg['pose_seeds_full']):
                        total=sum(pools[1.0,f][rep][0].sum(axis=0) for f in range(3))
                        seed_results[str(seed)]={name:finite(value) for name,value in zip(OUTCOMES,outcomes(total))}

                boot_mae=[]
                xx=[]
                for f in cfg['fractions']:
                    boot=np.zeros((draws,9))
                    totals=np.zeros(9)
                    train_total=np.zeros(9)
                    counts=[]
                    for fold in range(3):
                        units=pools.get((f,fold),[])
                        if not units:
                            continue
                        vv=np.asarray([m for m,*_ in units])
                        totals+=vv.sum(axis=1).mean(axis=0)
                        train_total+=np.mean([t for _,t,*_ in units],axis=0)
                        counts.extend([c for _,_,*c in units])
                        if len(videos[fold]):
                            # Reuse the same video draw across sizes so improvement CIs are paired.
                            choose_runs=rng.integers(len(units),size=draws)
                            boot+=vv[choose_runs[:,None],draws_by_video[fold]].sum(axis=1)
                    p=outcomes(totals)
                    b=outcomes(boot)
                    rec=pack(p,b)
                    axes=np.mean(counts,axis=0) if counts else np.zeros(3)
                    rec.update(training_videos=float(axes[0]),training_marks=float(axes[1]),training_crops=float(axes[2]),
                               proposed_mean=float(totals[1]),eligible_mean=float(totals[0]),rider_pairs_mean=float(totals[5]))
                    summaries[str(f)]=rec
                    trains[str(f)]={n:finite(v) for n,v in zip(OUTCOMES,outcomes(train_total))}
                    boot_mae.append(b[:,0])
                    xx.append(axes[0])
                    fields={key:val for key,val in rec.items() if key not in OUTCOMES}
                    for name in OUTCOMES:
                        outcome=rec[name]
                        bounds=outcome['ci'] or (None,None)
                        fields.update({name:outcome['value'],f'{name}_ci_low':bounds[0],f'{name}_ci_high':bounds[1]})
                    fields.update({f'train_{name}':v for name,v in trains[str(f)].items()})
                    samples.append(dict(population=population,site=site,method=method,fraction=f,**fields))
                tables[population][site][method]=dict(validation=summaries,training=trains,full_pose_seeds=seed_results,
                    inference=analyze(summaries,xx,np.asarray(boot_mae).T))
    (HERE/'learning_curves.json').write_text(json.dumps(dict(results=tables,available=available,
                    detected_population=len(detected),eligible=len(rows)),indent=2,allow_nan=False)+'\n')
    with (HERE/'learning_curves.csv').open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(samples[0]))
        w.writeheader()
        w.writerows(samples)
    draw(tables)
    print('Learning curves:',available,'detected population',len(detected))


if __name__=='__main__':
    main()
