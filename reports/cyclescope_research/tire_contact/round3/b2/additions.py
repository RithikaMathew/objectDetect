"""Development-only speed policies, geometry, and annotation diagnostics."""
from collections import Counter,defaultdict
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log,check
from b1_triage import auc,risk_curve,bootstrap_indices,interval,decisions
from evaluate_experiment import speed_rows,fit_classifier
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed
from trajectory_b0b import observed
from prepare_experiment import signed

os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'matplotlib_cache'))
import matplotlib.pyplot as plt

SEED=20261204
KEYS=('classifier_margin','max_gap','std','median_outside_fraction','track_gap',
      'trajectory_interval','trajectory_residual','bracket_width','transition_width','tta_spread','fitted_support',
      'gap_length','edge_projection','past_support','future_support')
ALPHAS=(.01,.1,1.)


def read(path):
    return json.loads(path.read_text())


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def quantiles(values):
    return [float(x) for x in np.quantile(values,[.25,.5,.75])] if values else None


def boot(data,fn):
    return interval([fn([data[i] for i in ids]) for ids in bootstrap_indices([x['video'] for x in data])])


def summarize(values, col):
    points=[x for x in values if x[col] is not None]
    return dict(n=len(points),mean=float(np.mean([x[col] for x in points])),
                median=float(np.median([x[col] for x in points])),
                mean_ci=boot(points,lambda a:float(np.mean([x[col] for x in a]))),
                median_ci=boot(points,lambda a:float(np.median([x[col] for x in a]))))


def combine(items,limit):
    usable=[r for r in items if r['error'] is not None and r['signals']]
    x=np.array([[r['signals'].get(k,np.nan) for k in KEYS] for r in usable])
    y=np.array([r['error']>limit for r in usable]).astype(float)
    folds=np.array([r['fold'] for r in usable])
    scores=np.full(len(items),np.nan)
    where={id(r):i for i,r in enumerate(items)}
    selected={}
    def fit(train,val,alpha):
        a=x[train]
        finite=np.isfinite(a)
        totals=np.where(finite,a,0).sum(axis=0)
        center=totals/np.maximum(1,finite.sum(axis=0))
        sd=np.maximum(.01,np.sqrt(np.where(finite,(a-center)**2,0).sum(axis=0)/np.maximum(1,finite.sum(axis=0))))
        def transform(vals):
            yes=np.isfinite(vals)
            scaled=np.clip(np.where(yes,(vals-center)/sd,0),-5,5)
            return np.column_stack([scaled,yes,np.ones(len(vals))])
        if len(set(y[train]))<2:
            return np.full(int(val.sum()),float(y[train].mean()))
        return expit(transform(x[val])@fit_classifier(transform(a),y[train],alpha))
    for outer in range(3):
        other=sorted(set(folds)-{outer})
        def loss(alpha):
            values=[]
            for inner in other:
                training=(folds!=outer)&(folds!=inner)
                validation=folds==inner
                out=np.clip(fit(training,validation,alpha),1e-7,1-1e-7)
                target=y[validation]
                values.extend(-target*np.log(out)-(1-target)*np.log1p(-out))
            return np.mean(values)
        alpha=min(ALPHAS,key=loss)
        selected[outer]=alpha
        val=folds==outer
        for idx,p in zip(np.flatnonzero(val),fit(folds!=outer,val,alpha)):
            scores[where[id(usable[idx])]]=p
    return [dict(r,signals=dict(r['signals'],**({'combined':float(s)} if np.isfinite(s) else {})))
            for r,s in zip(items,scores)],selected


def ranking(items,limit):
    columns=sorted({k for r in items for k in r['signals']})
    output={}
    for name in columns:
        group=[r for r in items if r['error'] is not None and name in r['signals']]
        if not group:
            continue
        values=np.array([r['signals'][name] for r in group])
        wrong=np.array([r['error']>limit for r in group])
        c,risk,area=risk_curve(values,wrong,len(items))
        repetitions=[(auc(values[idx],wrong[idx]),risk_curve(values[idx],wrong[idx],len(idx))[2])
                     for idx in bootstrap_indices([r['video'] for r in group])]
        output[name]=dict(auroc=auc(values,wrong),aurc=area,n=len(group),coverage=c.tolist(),risk=risk.tolist(),
                          auroc_ci=interval([a for a,b in repetitions]),aurc_ci=interval([b for a,b in repetitions]))
    return output


def edge_geometry(records,allow,proposal):
    result={}
    revisions=[]
    state={}
    for k,r in records.items():
        video=r['video']
        check(video,allow)
        if video not in state:
            src=json.loads((JOBS/video/'state.json').read_text())
            events=defaultdict(list)
            for a in sorted(src.get('speed_contact_audit',[]),key=lambda a:a.get('saved','')):
                for key in set(a.get('before',{}) or {})|set(a.get('after',{}) or {}):
                    if not key.endswith('_crossing'):
                        continue
                    b=(a.get('before') or {}).get(key)
                    c=(a.get('after') or {}).get(key)
                    if not b or not c or not b.get('point') or not c.get('point'):
                        continue
                    d=abs(int(c['frame'])-int(b['frame']))
                    xy=float(np.linalg.norm(np.asarray(b['point'])-np.asarray(c['point'])))
                    if d or xy:
                        events[a['track_id'],key].append((d,xy,b['frame'],c['frame'],b['point'],c['point']))
            state[video]=src,{t['id']:t for t in src['tracks']},events,gate_speed.config(REPO,src)['lines']
        src,tracks,events,lines=state[video]
        meta=src['meta']
        w,h=meta['width'],meta['height']
        line=np.asarray(lines[r['previous_geometry_line']])
        t=tracks[r['track']]
        frames,boxes=observed(t)
        def clearance(coords):
            x,y=coords
            return max(0.,float(min(x,y,w-x,h-y)))
        x,y=r['point']
        clip=None
        source='unknown'
        predicted_edge=min(clearance(q) for q in line)
        physical_dir='unknown'
        if len(frames):
            if len(frames)>1:
                drift=np.median(boxes[-min(6,len(boxes)):,:2],axis=0)-np.median(boxes[:min(6,len(boxes)),:2],axis=0)
                physical_dir='image_right' if drift[0]>2 else 'image_left' if drift[0]<-2 else 'unknown'
            def box_clear(box):
                cx,y1,bw,bh=box
                return float(max(0,min(cx-bw/2,w-cx-bw/2,y1-bh,h-y1)))
            q=int(np.argmin(abs(frames-r['human_frame'])))
            if abs(frames[q]-r['human_frame'])<=2:
                clip=box_clear(boxes[q])<=1
                source='detected_within_2_frames'
            if k in proposal:
                i=int(np.argmin(abs(frames-proposal[k]['frame'])))
                predicted_edge=box_clear(boxes[i])
        for f,dist,before,after,a,b in events[r['track'],f'{r["stored_line"]}_crossing']:
            def clear_assignment(point):
                ds=[abs(signed(point,z)) for z in lines]
                best=int(np.argmin(ds))
                return best if min(ds)<=28 and abs(ds[0]-ds[1])>=6 else None
            assignments=[clear_assignment(pt) for pt in (a,b)]
            same=all(label==r['previous_geometry_line'] for label in assignments)
            revisions.append(dict(video=video,track=r['track'],mark=k,frame_difference=f,pixel_difference=dist,
                                  before=before,after=after,same_physical_line=same))
        result[k]=dict(video=video,site=r['site'],line=r['physical_line_id'],direction=physical_dir,
                       line_edge=min(clearance(q) for q in line),click_edge=clearance((x,y)),clipped=clip,
                       clipped_evidence=source,edge_projection=predicted_edge)
    return result,revisions


def group_review(pairs,ranked):
    ready=[p for p in pairs if p['automatic'] is not None]
    errors=np.array([p['automatic']-p['human'] for p in ready])
    n=len(errors)
    sizes=list(range(10,101,10))
    rng=np.random.default_rng(SEED)
    results=[]
    ranking=np.argsort([-ranked.get((p['video'],p['track']),-np.inf) for p in ready],kind='stable')
    videos=np.array([p['video'] for p in ready])
    def error_interval(selected):
        e=errors[selected]
        dupe,cluster=np.unique(videos[selected],return_inverse=True)
        sums=np.bincount(cluster,weights=e)
        counts=np.bincount(cluster)
        if len(dupe)<2:
            return None
        sample=rng.integers(len(dupe),size=(200,len(dupe)))
        changes=(sums[sample].sum(axis=1)/counts[sample].sum(axis=1)-e.mean())
        scale=np.sqrt((n-len(e))/(n-1))
        return np.quantile(changes,[.025,.975])*scale
    for k in sizes:
        if k>n:
            results.append(dict(k=k,status='insufficient paired automatic riders'))
            continue
        data=[]
        for rep in range(1200):
            selected=rng.choice(n,k,replace=False)
            error=float(errors.mean()-errors[selected].mean())
            bounds=error_interval(selected)
            data.append((abs(error),float(bounds[1]-bounds[0]) if bounds is not None else None,
                         bool(bounds[0]<=error<=bounds[1]) if bounds is not None else None))
        widths=[b for a,b,c in data if b is not None]
        covered=[c for a,b,c in data if c is not None]
        selected=ranking[:k]
        error=float(errors.mean()-errors[selected].mean())
        bounds=error_interval(selected)
        results.append(dict(k=k,status='ok',random_mae=float(np.mean([a for a,b,c in data])),
            random_interval_width=float(np.mean(widths)) if widths else None,
            random_coverage=float(np.mean(covered)) if covered else None,
            ranked_abs_error=abs(error),ranked_nominal_width=float(bounds[1]-bounds[0]) if bounds is not None else None,
            ranked_nominal_covers=bool(bounds[0]<=error<=bounds[1]) if bounds is not None else None))
    return results


def main():
    allow,raw=load()
    records={r['id']:r for r in raw if r['line'] is not None and not r['duplicate_line']}
    rows=list(records.values())
    proposal={int(k):v for k,v in read(ROOT/'b1_predictions.json')['hybrid'].items()}
    fit={int(k):v for k,v in read(ROOT/'trajectory_shift.json').items()}
    frame=read(ROOT/'b1_signals_per_mark.json')
    if not all(r['id'] in records and r['video'] in allow for r in frame) or not all(k in records for k in proposal):
        raise PermissionError('Input outside development')
    log('B2_addenda',dict(seed=SEED,alphas=ALPHAS,inner='video folds',bootstrap='videos',
                         review_simulations=1200,edge_bins=[24,48,96]),
        [ROOT/n for n in ('b1_predictions.json','trajectory_shift.json','b1_signals_per_mark.json','missing_crops.csv')])
    edge,revisions=edge_geometry(records,allow,proposal)
    missing={int(r['mark']) for r in csv.DictReader((ROOT/'missing_crops.csv').open())}
    for r in frame:
        k=r['id']
        r['signals'].update({} if r['error'] is None else
              dict(edge_projection=edge[k]['edge_projection'],fitted_support=int(k in fit),
                   past_support=int(fit.get(k,{}).get('mode')=='past'),future_support=int(fit.get(k,{}).get('mode')=='future')))
        if k in fit:
            r['signals']['gap_length']=fit[k]['gap']
    frame,alphaf=combine(frame,2)
    lookup={r['id']:r for r in frame}
    passages=defaultdict(list)
    for r in rows:
        passages[r['video'],r['track']].append(r['id'])
    pairs=[dict(r,bias=r['automatic']-r['human'] if r['automatic'] is not None else None)
           for r in speed_rows(rows,proposal)]
    paired=[r for r in pairs if r['automatic'] is not None]
    speeds=[]
    for r in paired:
        a,b=[lookup[k] for k in passages[r['video'],r['track']]]
        signals={k:max(v,b['signals'][k]) for k,v in a['signals'].items() if k!='combined' and k in b['signals']}
        speeds.append(dict(video=r['video'],track=r['track'],fold=a['fold'],error=abs(r['bias']),signals=signals))
    speeds,alphas=combine(speeds,1)
    rank={'frame':ranking(frame,2),'speed':ranking(speeds,1)}
    comparisons={}
    for name,items,limit in [('frame',frame,2),('speed',speeds,1)]:
        best=max((k for k,v in rank[name].items() if k!='combined' and v['auroc'] is not None),key=lambda k:rank[name][k]['auroc'])
        comparisons[name]={k:{str(t):decisions(items,[k],t,limit) for t in (.7,.8,.9,.95)} for k in (best,'combined')}
        correct=sum(r['error'] is not None and r['error']<=limit for r in items)
        proposed=sum(r['error'] is not None for r in items)
        comparisons[name]['oracle']={str(t):min(proposed,int(correct/t))/len(items) for t in (.7,.8,.9,.95)}
    policies={str(tolerance):{str(target):decisions(speeds,['combined'],target,tolerance) for target in (.7,.8,.9,.95)}
              for tolerance in (1.,1.5,2.)}
    best_rank={(r['video'],r['track']):r['signals']['combined'] for r in speeds if 'combined' in r['signals']}
    group=dict(human_all=summarize(pairs,'human'),human_paired=summarize(paired,'human'),
               automatic=summarize(paired,'automatic'),bias=summarize(paired,'bias'))
    def slope(sample):
        x=np.array([r['human'] for r in sample])
        y=np.array([r['bias'] for r in sample])
        return float(np.sum((x-x.mean())*(y-y.mean()))/np.sum((x-x.mean())**2))
    group['bias_slope']=dict(value=slope(paired),ci=boot(paired,slope))
    strata=defaultdict(list)
    for k,meta in edge.items():
        r=records[k]
        gap=fit.get(k,{}).get('gap')
        meta.update(mark=k,missing=int(k in missing),abs_error=lookup[k]['error'],gap=gap)
        strata[meta['site'],meta['line'],meta['direction']].append(meta)
    edge_stats=[]
    for (site,line,direction),values in sorted(strata.items()):
        observed=[r for r in values if r['clipped'] is not None]
        edge_stats.append(dict(site=site,line=line,direction=direction,n=len(values),
                 line_edge=values[0]['line_edge'],clipped=sum(r['clipped'] for r in observed),
                 clipping_observed=len(observed),missing=sum(r['missing'] for r in values),
                 missing_ci=boot(values,lambda rr:float(np.mean([r['missing'] for r in rr])))))
    by_edge=[]
    for lo,hi in [(0,24),(24,48),(48,96),(96,float('inf'))]:
        cut=[r for r in edge.values() if lo<=r['click_edge']<hi]
        available=[r for r in cut if r['abs_error'] is not None]
        by_edge.append(dict(lo=lo,hi=hi if np.isfinite(hi) else None,n=len(cut),missing=sum(r['missing'] for r in cut),
             proposals=len(available),frame_mae=summarize(available,'abs_error') if available else None,
             missing_ci=boot(cut,lambda rr:float(np.mean([r['missing'] for r in rr]))) if cut else None))
    queues=[]
    for lo,hi in [(0,8),(8,16),(16,24),(24,float('inf'))]:
        group_q=[r for r in edge.values() if r['gap'] is not None and lo<=r['gap']<hi]
        available=[r for r in group_q if r['abs_error'] is not None]
        queues.append(dict(lo=lo,hi=hi if np.isfinite(hi) else None,n=len(group_q),proposals=len(available),
                           error=summarize(available,'abs_error') if available else None))
    same=[r for r in revisions if r['same_physical_line']]
    noise=dict(n=len(same),excluded_line_swaps=len(revisions)-len(same),videos=len({r['video'] for r in same}),
               frame_quantiles=quantiles([r['frame_difference'] for r in same]),
               pixel_quantiles=quantiles([r['pixel_difference'] for r in same]),
               frame_mean=summarize(same,'frame_difference') if same else None)
    correction=group_review(pairs,best_rank)
    save('additions.json',dict(rank=rank,comparisons=comparisons,policies=policies,group_level=group,
         correction=correction,edge=edge_stats,edge_bins=by_edge,queue=queues,click_noise=noise,
         nested_alpha=dict(frame=alphaf,speed=alphas)))
    queue_fields=('video','track','physical_line','site','support','gap_frames','review_reason')
    with (HERE/'fitted_support_review_queue.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=queue_fields)
        writer.writeheader()
        for k,x in sorted(fit.items(),key=lambda item:(item[1]['mode'],item[1]['gap']),reverse=True):
            r=records[k]
            writer.writerow(dict(video=r['video'],track=r['track'],physical_line=r['physical_line_id'],
                site=r['site'],support=x['mode'],gap_frames=x['gap'],review_reason='fitted box support only'))
    save('image_edge_records.json',edge)
    save('click_revision_pairs.json',revisions)
    save('combined_uncertainty.json',dict(frame=frame,speed=speeds))
    fig,ax=plt.subplots(figsize=(7,4.4))
    ax.scatter([r['human'] for r in paired],[r['bias'] for r in paired],s=14,alpha=.65)
    ax.axhline(0,color='gray',ls=':')
    ax.set(xlabel='Human speed (mph)',ylabel='Automatic minus human speed (mph)',
           title='Development, exploratory · hybrid speed bias')
    fig.tight_layout()
    fig.savefig(HERE/'speed_bias.png',dpi=160)
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    usable=[x for x in correction if x['status']=='ok']
    for ax,pairs,ylab in [(axes[0],('random_mae','ranked_abs_error'),'Mean estimate absolute error (mph)'),
                          (axes[1],('random_interval_width','ranked_nominal_width'),'Nominal interval width (mph)')]:
        for key,label in zip(pairs,('Random review','Uncertainty-ranked review')):
            ax.plot([r['k'] for r in usable],[r[key] for r in usable],marker='o',label=label)
        ax.set(xlabel='Riders reviewed',ylabel=ylab)
    axes[0].legend()
    fig.suptitle('Development, exploratory · paired-rider mean error correction')
    fig.tight_layout()
    fig.savefig(HERE/'review_correction.png',dpi=160)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4.5))
    for ax,name,pop,limit in zip(axes,('frame','speed'),(frame,speeds),(2,1)):
        best=next(k for k in comparisons[name] if k not in ('combined','oracle'))
        errors=np.sort([r['error'] for r in pop if r['error'] is not None])
        counts=np.arange(1,len(errors)+1)
        ax.plot(counts/len(pop),np.cumsum(errors>limit)/counts,color='black',label='Oracle')
        for key,label in [(best,'Best single: '+best.replace('_',' ')),('combined','Combined score')]:
            d=rank[name][key]
            ax.plot(d['coverage'],d['risk'],marker='.',markersize=3,label=label)
        ax.axhline(.1,color='gray',ls=':')
        ax.set(xlim=(0,1),ylim=(0,1),xlabel='Population accepted',ylabel='Error among accepted',
               title='Within ±2 frames' if name=='frame' else 'Within ±1 mph, paired riders')
        ax.legend(fontsize=8)
    fig.suptitle('Development, exploratory · combined uncertainty versus oracle')
    fig.tight_layout()
    fig.savefig(HERE/'combined_risk.png',dpi=160)
    plt.close(fig)
    plt.close(fig)
    print('Paired riders',len(paired),'review revisions',len(revisions),'fitted queue',len(fit))


if __name__=='__main__':
    main()
