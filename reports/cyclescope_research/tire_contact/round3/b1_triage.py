"""Evaluate development-only uncertainty signals and acceptance policies."""
from collections import Counter,defaultdict
import json
import os
import sys

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import expit
from scipy.stats import rankdata,spearmanr

from dev_guard import HERE,load,check,log
os.environ.setdefault('MPLCONFIGDIR',str(HERE/'matplotlib_cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
from extract_ground_truth import JOBS
from evaluate_experiment import speed_rows
from trajectory_b0b import observed,support

SEED=20261204
TARGETS=(.70,.80,.90,.95,.99)
N_BOOT=500


def read(name):
    return json.loads((HERE/name).read_text())


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def signal_row(r,models,logits,tta,track_info):
    k=r['id']
    hybrid=models['hybrid'][k]
    estimate=hybrid['frame']
    others=[m[k]['frame'] for m in models.values() if k in m]
    med=np.median(others)
    signals={}
    if len(others)>=2:
        signals.update(max_gap=float(np.ptp(others)),std=float(np.std(others)),
                       median_outside_fraction=float(np.mean(abs(np.array(others)-med)>2)))
    base=models['classifier_a'].get(k)
    if base and k in tta:
        signals['tta_spread']=abs(base['frame']-tta[k]['frame'])
    if base and k in logits:
        seq=np.asarray(logits[k])
        near=abs(seq[:,0]-base['frame'])<=12
        if near.sum()>=4:
            f=seq[near,0]
            probs=expit(seq[near,1])
            left=f[probs<=.10]
            right=f[probs>=.90]
            if len(left) and len(right) and right[0]>=left[-1]:
                signals['transition_width']=float(right[0]-left[-1])
            # Wider local class margins imply more confidence. Reverse for a risk score.
            signals['classifier_margin']=float(1-np.mean(abs(probs-.5))*2)
    brackets=[m[k]['bracket'] for m in models.values() if k in m and m[k].get('bracket') is not None]
    if brackets:
        signals['bracket_width']=max(brackets)
    if len(track_info):
        _,g=support(track_info,estimate)
        signals['track_gap']=g
    if hybrid.get('interval_width') is not None:
        signals['trajectory_interval']=hybrid['interval_width']
        signals['trajectory_residual']=hybrid['residual']
    return dict(id=k,video=r['video'],fold=r['fold'],error=abs(estimate-r['human_frame']),signals=signals,
                method_count=len(others),methods_near_median=int(np.sum(abs(np.array(others)-med)<=2)))


def risk_curve(scores,wrong,denom):
    order=np.argsort(scores,kind='stable')
    ranked=scores[order]
    errors=wrong[order]
    ends=np.r_[np.flatnonzero(np.diff(ranked)!=0),len(scores)-1]
    n=ends+1
    risk=np.cumsum(errors)[ends]/n
    c=n/denom
    # Integrate the stepwise selective risk and normalize to maximum available coverage.
    return c,risk,float(np.dot(np.diff(np.r_[0,c]),risk)/c[-1])


def auc(scores,wrong):
    hits=int(wrong.sum())
    negatives=len(wrong)-hits
    if not hits or not negatives:
        return None
    return float((rankdata(scores)[wrong].sum()-hits*(hits+1)/2)/(hits*negatives))


def spearman(scores,errors):
    if np.ptp(scores)==0 or np.ptp(errors)==0:
        return None
    return float(spearmanr(scores,errors).statistic)


def bootstrap_indices(videos):
    ids=defaultdict(list)
    for i,v in enumerate(videos):
        ids[v].append(i)
    clusters=list(ids.values())
    if not clusters:
        return
    rng=np.random.default_rng(SEED)
    for draw in rng.integers(len(clusters),size=(N_BOOT,len(clusters))):
        yield np.concatenate([clusters[i] for i in draw])


def interval(values):
    valid=[v for v in values if v is not None]
    return np.quantile(valid,[.025,.975]).tolist() if valid else None


def evaluate_signal(items,key,total):
    shared=[r for r in items if key in r['signals']]
    s=np.array([r['signals'][key] for r in shared])
    e=np.array([r['error'] for r in shared])
    wrong=e>2.
    c,risk,area=risk_curve(s,wrong,total)
    replicates=[]
    for idx in bootstrap_indices([r['video'] for r in shared]):
        replicates.append((auc(s[idx],wrong[idx]),spearman(s[idx],e[idx]),risk_curve(s[idx],wrong[idx],len(idx))[2]))
    ci=[interval(column) for column in zip(*replicates)]
    return dict(n=len(shared),auroc=auc(s,wrong),spearman=spearman(s,e),aurc=area,
                auroc_ci=ci[0],spearman_ci=ci[1],aurc_ci=ci[2],
                coverage=c.tolist(),risk=risk.tolist())


def choose(items,signals,target,limit):
    best=None
    for key in signals:
        subset=sorted((r for r in items if r['error'] is not None and key in r['signals']),
                      key=lambda r:r['signals'][key])
        correct=0
        for i,row in enumerate(subset):
            n=i+1
            correct+=row['error']<=limit
            if n<10 or (n<len(subset) and subset[n]['signals'][key]==row['signals'][key]):
                continue
            if correct/n>=target and (best is None or n>best['n'] or (n==best['n'] and correct/n>best['precision'])):
                best=dict(signal=key,threshold=row['signals'][key],n=n,precision=correct/n)
    return best


def decisions(items,signals,target,limit):
    outcomes=[]
    fits={}
    for fold in range(3):
        fit=choose([r for r in items if r['fold']!=fold],signals,target,limit)
        fits[fold]=fit
        for r in items:
            if r['fold']!=fold:
                continue
            e=r['error']
            score=r['signals'].get(fit['signal']) if fit else None
            accept=score is not None and score<=fit['threshold']
            if e is None:
                outcome='no_proposal'
            else:
                outcome=('accepted_' if accept else 'rejected_')+('correct' if e<=limit else 'wrong')
            outcomes.append((r['video'],outcome))
    counts=Counter(v for _,v in outcomes)
    n=counts['accepted_correct']+counts['accepted_wrong']
    ratios=[]
    codes=np.array([v for _,v in outcomes])
    for idx in bootstrap_indices([v for v,_ in outcomes]):
        kept=np.char.startswith(codes[idx],'accepted')
        ratios.append((float(np.mean(kept)),float(np.mean(codes[idx][kept]=='accepted_correct')) if kept.any() else None))
    return dict(counts=counts,n=n,eligible=len(items),precision=counts['accepted_correct']/n if n else None,
                coverage=n/len(items),coverage_ci=interval([a for a,b in ratios]),precision_ci=interval([b for a,b in ratios]),
                fold_thresholds=fits,pooled_development_best=choose(items,signals,target,limit))


def calibrate(records,logits):
    values=[]
    for k,seq in logits.items():
        r=records[k]
        values.extend((z,int(f>=r['human_frame']),r['fold'],r['video']) for f,z in seq if abs(f-r['human_frame'])>2)
    z=np.array([r[0] for r in values]); y=np.array([r[1] for r in values]); f=np.array([r[2] for r in values])
    after=np.zeros(len(z))
    temperatures={}
    for fold in range(3):
        train=f!=fold
        def loss(log_t):
            scaled=z[train]/np.exp(log_t)
            return np.mean(np.logaddexp(0,scaled)-y[train]*scaled)
        t=float(np.exp(minimize_scalar(loss,bounds=(-3,3),method='bounded').x))
        temperatures[fold]=t
        after[f==fold]=expit(z[f==fold]/t)
    base=expit(z)
    def bins(p,actual):
        grid=np.minimum(9,(p*10).astype(int))
        sizes=np.bincount(grid,minlength=10)
        probs=np.bincount(grid,weights=p,minlength=10)
        outcomes=np.bincount(grid,weights=actual,minlength=10)
        entries=[dict(n=int(sizes[i]),mean_probability=probs[i]/sizes[i],observed=outcomes[i]/sizes[i]) for i in range(10) if sizes[i]]
        ece=float(np.sum(abs(probs-outcomes))/len(actual))
        return entries,ece
    report={'temperatures':temperatures,'n_frames':len(z)}
    resamples=list(bootstrap_indices([r[3] for r in values]))
    for name,p in [('before',base),('after',after)]:
        entries,ece=bins(p,y)
        report[name]=dict(bins=entries,ece=ece,ece_ci=interval([bins(p[i],y[i])[1] for i in resamples]))
    return report


def main():
    allow,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    records={r['id']:r for r in rows}
    models={n:{int(k):p for k,p in data.items()} for n,data in read('b1_predictions.json').items()}
    p=read('b1_probability.json')
    logits={int(k):v for k,v in p['logits_by_mark'].items()}
    tta={int(k):v for k,v in p['tta'].items()}
    if not all(k in records for values in [*models.values(),logits,tta] for k in values):
        raise PermissionError('Inputs contain records outside development')
    log('B1_triage_calibration',dict(seed=SEED,video_bootstrap=N_BOOT,targets=TARGETS,min_accepts=10),
        [HERE/n for n in ('b1_predictions.json','b1_probability.json','physical_marks.json')])
    by_video={}
    tracker={}
    evaluated=[]
    for r in rows:
        k=r['id']
        if k not in models['hybrid']:
            evaluated.append(dict(id=k,video=r['video'],fold=r['fold'],error=None,signals={}))
            continue
        video=r['video']
        check(video,allow)
        if video not in by_video:
            state=json.loads((JOBS/video/'state.json').read_text())
            by_video[video]={t['id']:t for t in state['tracks']}
        key=(video,r['track'])
        if key not in tracker:
            tracker[key]=observed(by_video[video][r['track']])[0]
        evaluated.append(signal_row(r,models,logits,tta,tracker[key]))
    eligible_items=[r for r in evaluated if r['error'] is not None]
    signals=sorted({k for r in eligible_items for k in r['signals']})
    by_id={r['id']:r for r in evaluated}
    riders=defaultdict(list)
    for r in rows:
        riders[r['video'],r['track']].append(r)
    rider_items=[]
    for x in speed_rows(rows,models['hybrid']):
        a,b=[by_id[m['id']] for m in riders[x['video'],x['track']]]
        shared={k:max(s,b['signals'][k]) for k,s in a['signals'].items() if k in b['signals']}
        rider_items.append(dict(video=x['video'],fold=a['fold'],signals=shared,
                                error=abs(x['automatic']-x['human']) if x['automatic'] is not None else None))
    results={k:evaluate_signal(eligible_items,k,len(rows)) for k in signals}
    policies={}
    for name,population,limit in [('within_2_frames',evaluated,2),('within_3_frames',evaluated,3),('within_1_mph',rider_items,1)]:
        policies[name]={str(t):decisions(population,signals,t,limit) for t in TARGETS}
    e=np.sort(np.array([r['error'] for r in eligible_items]))
    count=len(e)
    correct=int(np.sum(e<=2))
    oracle={str(t):dict(n=min(count,int(np.floor(correct/t))),coverage=min(count,int(np.floor(correct/t)))/len(rows)) for t in TARGETS}
    oracle_ci={}
    # Include videos whose marks never receive a proposal in the denominator.
    events=np.array([r['error'] is not None for r in evaluated])
    successes=np.array([r['error'] is not None and r['error']<=2 for r in evaluated])
    for t in TARGETS:
        oracle_ci[str(t)]=interval([min(int(events[i].sum()),int(np.floor(successes[i].sum()/t)))/len(i)
                                   for i in bootstrap_indices([r['video'] for r in evaluated])])
    calibration=calibrate(records,logits)
    result=dict(signals=results,policies=policies,calibration=calibration,hybrid_eligible=len(rows),hybrid_proposals=count,
                exact_correct=correct,oracle=oracle,oracle_ci=oracle_ci)
    save('b1_signals_per_mark.json',evaluated)
    save('b1_triage.json',result)
    fig,ax=plt.subplots(figsize=(8.4,5.2))
    ax.plot(np.arange(1,count+1)/len(rows),np.cumsum(e>2)/np.arange(1,count+1),color='black',lw=2.5,label='Oracle')
    for name,v in results.items():
        ax.plot(v['coverage'],v['risk'],label=name.replace('_',' '),marker='.',markersize=2,alpha=.65)
    ax.axhline(.05,color='gray',ls=':',label='5% error')
    ax.set(xlabel='Share of all eligible marks accepted',ylabel='Share outside ±2 frames among accepted',
           title='Development, exploratory · selective risk',ylim=(0,1),xlim=(0,1))
    ax.legend(ncol=2,fontsize=8)
    fig.tight_layout()
    fig.savefig(HERE/'b1_oracle_risk.png',dpi=160)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(5.5,5))
    ax.plot([0,1],[0,1],color='gray',ls=':')
    for name in ('before','after'):
        v=calibration[name]
        ax.plot([b['mean_probability'] for b in v['bins']],[b['observed'] for b in v['bins']],
                marker='o',label=f'{name} scaling · ECE {v["ece"]:.3f}')
    ax.set(xlabel='Mean predicted after-crossing probability',ylabel='Observed after-crossing frequency',
           title='Development, exploratory · probability calibration',xlim=(0,1),ylim=(0,1))
    ax.legend()
    fig.tight_layout()
    fig.savefig(HERE/'b1_probability_calibration.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':
    main()
