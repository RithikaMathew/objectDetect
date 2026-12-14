"""Compare the neural experiment with saved development baselines."""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT/'b2')]
from dev_guard import SPLIT_SHA,load,check,log,sha
from evaluate_experiment import speed
from curves_report import projected_gain

os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'matplotlib_cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SEED=20261204
FRACTIONS=(.1,.25,.5,.75,1.)
DRAWS=500


def read(path):
    return json.loads(path.read_text())


def pair_groups(rows):
    grouped=defaultdict(list)
    for r in rows:
        grouped[r['video'],r['track']].append(r)
    return [g for g in grouped.values() if len(g)==2 and g[0]['line']!=g[1]['line']]


def stats(rows,pairs,predictions):
    data=defaultdict(lambda:np.zeros(7))
    for r in rows:
        line=data[r['video']]
        line[0]+=1
        value=predictions.get(r['id'])
        if value is not None:
            error=abs(value['frame']-r['human_frame'])
            line[1]+=1
            line[2]+=error
            line[3]+=error<=2
    for g in pairs:
        human=speed(g,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in g])
        auto=speed(g,[predictions.get(r['id']) for r in g])
        if human is None:
            continue
        line=data[g[0]['video']]
        line[4]+=1
        if auto is not None:
            line[5]+=1
            line[6]+=abs(auto-human)
    return data


def ratios(x):
    a=np.asarray(x)
    return np.divide(a[..., [2,3,1,6]],a[..., [1,1,0,5]],out=np.full_like(a[..., [2,3,1,6]],np.nan),
                     where=a[..., [1,1,0,5]]>0)


def bounds(x):
    x=np.asarray([v for v in x if v is not None and np.isfinite(v)])
    return np.quantile(x,[.025,.975]).tolist() if len(x) else None


def value(a):
    return float(a) if np.isfinite(a) else None


def stats_record(total,bootstrap,seeds=None):
    outcomes=('mae','within2','coverage','speed_mae')
    point=ratios(total)
    boot=ratios(bootstrap)
    result={name:dict(value=value(p),ci=bounds(boot[:,j])) for j,(name,p) in enumerate(zip(outcomes,point))}
    result.update(eligible=int(total[0]),predicted=float(total[1]),riders=int(total[4]),speed_pairs=float(total[5]))
    if seeds is not None:
        for i,name in enumerate(outcomes):
            available=np.array([v for v in seeds[:,i] if np.isfinite(v)])
            result[name]['seed_values']=[value(v) for v in seeds[:,i]]
            if len(available):
                result[name]['seed_range']=[float(min(available)),float(max(available))]
                result[name]['seed_sd']=float(np.std(available,ddof=1)) if len(available)>1 else None
    return result


def compare(rows,pairs,predictions):
    videos=sorted({r['video'] for r in rows})
    matrices=np.array([[stats_by_video.get(v,np.zeros(7)) for v in videos]
                      for stats_by_video in (stats(rows,pairs,p) for p in predictions)]).reshape(len(predictions),len(videos),7)
    rng=np.random.default_rng(SEED)
    sample=rng.integers(len(videos),size=(DRAWS,len(videos))) if videos else np.empty((DRAWS,0),int)
    run=rng.integers(len(matrices),size=DRAWS)
    totals=matrices.sum(axis=1)
    return stats_record(totals.mean(axis=0),matrices[run[:,None],sample].sum(axis=1),
                        ratios(totals) if len(totals)>1 else None)


def learning(rows,pairs,jobs):
    videos={i:sorted({r['video'] for r in rows if r['fold']==i}) for i in range(3)}
    rng=np.random.default_rng(SEED)
    sampled={fold:rng.integers(len(v),size=(DRAWS,len(v))) if v else np.empty((DRAWS,0),int) for fold,v in videos.items()}
    result={}; boot_mae=[]; xs=[]
    for frac in FRACTIONS:
        group=[x for x in jobs if x['unit']['fraction']==frac and x['unit']['size']==96]
        point=np.zeros(7); draws=np.zeros((DRAWS,7)); train_scores=np.zeros(7)
        for fold,v in videos.items():
            selected=[x for x in group if x['unit']['fold']==fold]
            rr=[r for r in rows if r['fold']==fold]
            pp=[p for p in pairs if p[0]['fold']==fold]
            arrays=[]; fitted=[]
            for x in selected:
                val={int(k):z for k,z in x['val'].items()}
                summary=stats(rr,pp,val)
                arrays.append([summary.get(key,np.zeros(7)) for key in v])
                unit=x['unit']
                trained=set(unit['train'])-set(unit['inner_validation'])
                fit=stats([r for r in rows if r['video'] in trained],[p for p in pairs if p[0]['video'] in trained],
                          {int(k):z for k,z in x['train'].items()})
                fitted.append(sum(fit.values(),np.zeros(7)))
            values=np.array(arrays)
            if len(values) and v:
                point+=values.sum(axis=1).mean(axis=0)
                choose=rng.integers(len(values),size=DRAWS)
                draws+=values[choose[:,None],sampled[fold]].sum(axis=1)
                train_scores+=np.mean(fitted,axis=0)
        summary=stats_record(point,draws)
        summary['training']={k:value(a) for k,a in zip(('mae','within2','coverage','speed_mae'),ratios(train_scores))}
        summary['selected_videos_mean']=float(np.mean([len(x['unit']['train']) for x in group]))
        for label in ('training_videos','training_marks','training_crops','best_epoch'):
            summary[label+'_mean']=float(np.mean([x[label] for x in group]))
        summary['runs']=len(group)
        result[str(frac)]=summary
        boot_mae.append(ratios(draws)[:,0])
        xs.append(summary['training_videos_mean'])
    values=np.array([d['mae']['value'] for d in result.values()],dtype=float)
    boots=np.array(boot_mae).T
    observed=value(1-values[-1]/values[2]) if values[2]>0 else None
    change_ci=bounds(1-np.divide(boots[:,-1],boots[:,2],out=np.full(DRAWS,np.nan),where=boots[:,2]>0))
    gain=projected_gain(xs,values)
    gain_ci=bounds([projected_gain(xs,curve) for curve in boots])
    verdict='inconclusive'
    if observed is not None and observed>.15 and change_ci and change_ci[0]>0 and gain is not None and gain>=.1:
        verdict='data-limited'
    elif observed is not None and observed<.05 and change_ci and change_ci[0]<=0<=change_ci[1]:
        verdict='plateau'
    return dict(curve=result,inference=dict(change_50_to_100=observed,change_ci=change_ci,
            doubling_gain=gain,doubling_ci=gain_ci,verdict=verdict))


def format_value(x,percent=False):
    return ('—' if x is None else f'{x:.1%}' if percent else f'{x:.2f}')


def display(d,percent=False):
    fmt=lambda v:format_value(v,percent)
    if d['ci'] is None:
        return fmt(d['value'])
    lo,hi=d['ci']
    return f'{fmt(d["value"])} [{fmt(lo)}, {fmt(hi)}]'


def shape(m):
    n=f'{m["predicted"]:.1f}'.removesuffix('.0')
    p=f'{m["speed_pairs"]:.1f}'.removesuffix('.0')
    return f'{n}/{m["eligible"]}',f'{p}/{m["riders"]}'


def main():
    allow,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    records={r['id']:r for r in rows}
    edge=read(ROOT/'b2/image_edge_records.json')
    baselines=read(ROOT/'b1_predictions.json')
    frozen_hashes={name:sha(HERE/name) for name in (
        'plan.json','design.json','labels.json','development_folds.json','resnet18-f37072fd.pth')}
    ledger=read(HERE/'jobs.json')
    crop_hashes=None
    jobs=[]
    for i,unit in enumerate(read(HERE/'plan.json')):
        path=HERE/'outputs'/f'{i}.json'
        data=read(path)
        assert data['unit']==unit
        for v in unit['train']:
            check(v,allow)
            assert allow[v]['fold']!=unit['fold']
        for k in data['val']:
            assert records[int(k)]['fold']==unit['fold']
        for k in data['train']:
            v=records[int(k)]['video']
            assert v in unit['train'] and v not in unit['inner_validation']
        audit=read(HERE/'run_records'/f'{i}.json')
        assert audit['partition_guard']=='active' and audit['config']==unit
        assert audit['split_sha256']==SPLIT_SHA and audit['git_head']==ledger['git_head']
        assert all(audit['hashes'][name]==digest for name,digest in frozen_hashes.items())
        samples=tuple(audit['hashes'][f'samples_{shard}.json'] for shard in range(3))
        if crop_hashes is None:
            crop_hashes=samples
        assert crop_hashes==samples
        jobs.append(data)
    assert len(jobs)==78
    log('CNN_report',dict(seed=SEED,heldout_used=False,checked_runs=len(jobs),bootstrap_draws=DRAWS),
        [HERE/n for n in ('plan.json','design.json')]+[ROOT/'b1_predictions.json',ROOT/'b2/image_edge_records.json'])
    paired=pair_groups(rows)
    near=lambda r:edge[str(r['id'])]['click_edge']<48
    populations={'All':(rows,paired),
                 'Under 48 px':([r for r in rows if near(r)],[g for g in paired if any(near(r) for r in g)]),
                 '48 px or more':([r for r in rows if not near(r)],[g for g in paired if not any(near(r) for r in g)])}
    methods={name:[{int(k):v for k,v in baselines[name].items()}] for name in ('classifier_a','direction_shift','hybrid')}
    assert all(set(pred)<=records.keys() for runs in methods.values() for pred in runs)
    for size in (96,128):
        combined=[]
        for seed in (20261204,20261205,20261206):
            out={}
            for x in jobs:
                u=x['unit']
                if u['size']==size and u['fraction']==1. and u['seed']==seed:
                    out.update({int(k):v for k,v in x['val'].items()})
            combined.append(out)
        methods[f'ResNet18 {size} px']=combined
    comparison={name:{kind:compare(r,p,pred) for kind,pred in methods.items()}
                for name,(r,p) in populations.items()}
    representatives=[]
    for pred in methods.values():
        representatives.extend(pred)
    same_ids=set.intersection(*(set(p) for p in representatives))
    strict=[r for r in rows if r['id'] in same_ids]
    strict_pairs=[g for g in paired if all(r['id'] in same_ids for r in g)]
    common={k:compare(strict,strict_pairs,p) for k,p in methods.items()}
    curves={k:learning(r,p,jobs) for k,(r,p) in populations.items()}
    detected={r['id'] for r in rows if edge[str(r['id'])]['clipped_evidence']=='detected_within_2_frames'}
    curves['Detected-box subset']=learning([r for r in rows if r['id'] in detected],
        [g for g in paired if all(r['id'] in detected for r in g)],jobs)
    result=dict(comparison=comparison,strict_common=common,learning=curves,fit_count=len(jobs),
                eligible_crossings=len(rows),eligible_video_groups=len({r['video'] for r in rows}),
                cnn_seed_order=read(HERE/'design.json')['seeds'])
    (HERE/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    lines=['# Development-only ResNet18 crossing comparison','',
        'The holdout remained sealed. The earlier resolution check reduced all crops to fixed 12×12 grayscale and Sobel '
        'descriptors. It does not test full-resolution input. This experiment feeds all RGB pixels plus a signed '
        'line-distance channel at the stated resolution.',
        '',
        'The ImageNet-pretrained ResNet18 receives a zero-initialized fourth convolution channel and a new one-logit head. '
        'All layers are fine-tuned with AdamW. Augmentation mirrors all four channels together and varies RGB brightness '
        'and contrast. Inner early stopping uses class-balanced log loss on whole training videos removed from fitting, '
        'with at most 12 epochs and patience 3. The outer video folds, before/after labels, ±2-frame exclusion, '
        'median-filtered crossing extraction and abstention criteria match classifier_a.',
        '',
        'Each CNN comparison pools each seed over all three outer folds. Intervals bootstrap videos and sample a seed '
        'for CNNs. Predicted counts for CNNs are seed averages. As in the earlier resolution check, edge distance is '
        'measured from the human mark to the nearest image border for scoring. '
        'A speed pair is near-edge if either crossing is under 48 px, and otherwise goes in the farther stratum.',
        'This is a timing comparison on the existing rider crops and candidate windows. Predicting crossings from '
        'an untrimmed video would additionally require localizing candidate riders and windows.',
        '',
        '## Full-data comparison',
        '']
    columns=['| Model | Predicted / eligible | Coverage [95% CI] | Frame MAE [95% CI] | Within ±2 frames [95% CI] | Speed pairs / reference | Speed MAE mph [95% CI] |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name,table in [*comparison.items(),(f'Common proposals across all methods and seeds (N={len(strict)})',common)]:
        lines.extend([f'### {name}','',*columns])
        for model,m in table.items():
            n,p=shape(m)
            lines.append(f'| {model} | {n} | {display(m["coverage"],True)} | {display(m["mae"])} | {display(m["within2"],True)} | {p} | {display(m["speed_mae"])} |')
        lines.append('')
    lines.extend(['### Seed variability','','| Population | CNN | Frame MAE range (SD) | Within two frames range | Coverage range | Speed MAE range |',
                  '| --- | --- | ---: | ---: | ---: | ---: |'])
    for name,table in comparison.items():
        for model,m in table.items():
            if not model.startswith('ResNet'):
                continue
            cells=[]
            for field,pct in [('mae',False),('within2',True),('coverage',True),('speed_mae',False)]:
                metric=m[field]
                vals=metric.get('seed_range')
                formatted='–'.join(format_value(v,pct) for v in vals) if vals else '—'
                if field=='mae' and metric.get('seed_sd') is not None:
                    formatted+=f' (SD {metric["seed_sd"]:.2f})'
                cells.append(formatted)
            lines.append(f'| {name} | {model} | '+' | '.join(cells)+' |')
    lines.extend(['','## Learning curve','',
        'The 96 px resolution was fixed for the learning curve before results. The training subsets reuse Gate B2’s '
        '10%, 25%, 50%, 75% and full outer-training video selections, with five subsets below full size and three '
        'seeds at full size. The effective training-video counts exclude the inner early-stopping videos and videos '
        'without labeled input crops. Bootstrap bands resample outer videos and the frozen subsets or seeds.',
        '',
        'The pre-specified rule requires a >15% MAE reduction from 50% to full training, an interval excluding zero, '
        'and ≥10% projected gain from doubling to conclude data-limited. Less than 5% improvement with an interval '
        'including zero is a plateau. Other outcomes are inconclusive. Click repeatability can contribute to a plateau.',
        ''])
    for name,table in curves.items():
        lines.extend([f'### {name}','',
           '| Outer training fraction | Mean fitted videos / marks / crops | Train MAE | Validation MAE [95% CI] | Within ±2 | Predicted / eligible | Speed MAE [95% CI] |',
           '| ---: | --- | ---: | ---: | ---: | ---: | ---: |'])
        for frac,d in table['curve'].items():
            n,_=shape(d)
            lines.append(f'| {float(frac):.0%} | {d["training_videos_mean"]:.1f} / {d["training_marks_mean"]:.1f} / {d["training_crops_mean"]:.0f} | '
                         f'{format_value(d["training"]["mae"])} | {display(d["mae"])} | {display(d["within2"],True)} | {n} | {display(d["speed_mae"])} |')
        f=table['inference']
        changes={'value':f['change_50_to_100'],'ci':f['change_ci']}
        doubling={'value':f['doubling_gain'],'ci':f['doubling_ci']}
        lines.extend(['',f'**{f["verdict"].capitalize()}** under the fixed rule. Full-vs-half MAE improvement was {display(changes,True)}. '
                      f'The fitted non-increasing power curve projects {display(doubling,True)} improvement from doubling effective training videos.',''])
    lines.extend(['[Learning curve figure](learning_curve.png) · [Metrics and bootstrap intervals](results.json) · '
                  '[Slurm allocations](compute_log.txt) · [Frozen run plan](plan.json)',
                  '',
                  'The experiment stops here. No holdout inference or scoring was run.'])
    (HERE/'REPORT.md').write_text('\n'.join(lines)+'\n')
    fig,axes=plt.subplots(2,2,figsize=(10,7.2))
    for ax,field,title in zip(axes.flat,('mae','within2','coverage','speed_mae'),
                             ('Frame MAE','Within ±2 frames','Proposal coverage','Speed MAE (mph)')):
        for name,doc in curves.items():
            vals=list(doc['curve'].values())
            x=[d['training_videos_mean'] for d in vals]
            y=[d[field]['value'] if d[field]['value'] is not None else np.nan for d in vals]
            intervals=[d[field]['ci'] or (np.nan,np.nan) for d in vals]
            ax.plot(x,y,marker='o',label=name)
            ax.fill_between(x,[p[0] for p in intervals],[p[1] for p in intervals],alpha=.12)
        ax.set(title=title,xlabel='Video groups contributing training examples')
        if field=='speed_mae':
            ax.set_yscale('symlog',linthresh=1)
            ax.set_ylabel('Log scale above 1 mph')
    axes[0,0].legend(fontsize=8)
    fig.suptitle('Development ResNet18 · 96 px · video bootstrap bands')
    fig.tight_layout()
    fig.savefig(HERE/'learning_curve.png',dpi=150)
    plt.close(fig)
    print('Development comparison and learning curves written')


if __name__=='__main__':
    main()
