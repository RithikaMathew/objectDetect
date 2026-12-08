"""Development comparison of saved, independent rider reference pairs."""
from collections import defaultdict
from pathlib import Path
import csv
import io

import numpy as np
from scipy.stats import binomtest

from . import invalid_marks, speed_methods

DIR = speed_methods.RESEARCH/'speed_method_comparison'
POLICIES = ('frozen','hybrid','routed','ensemble')
DISPLAY = ('manual','original_box',*POLICIES)


def development_pairs():
    return speed_methods.read(DIR/'development_results.json').get('riders',[])


def development_crossings():
    return speed_methods.read(DIR/'development_results.json').get('crossing_rows',[])


def frame_error(rows,method):
    groups=defaultdict(list)
    for row in rows:
        expected=row['reference']
        frame=expected if method=='manual' else row['methods'].get(method)
        if frame is not None:
            groups[row['video']].append(abs(frame-expected))
    if not groups:
        return dict(value=None,ci=None,predicted=0,eligible=len(rows),within_2=None,within_2_ci=None)
    totals=np.asarray([(sum(errors),len(errors),sum(e<=2 for e in errors)) for errors in groups.values()])
    error,n,correct=totals.sum(axis=0)
    rng=np.random.default_rng(20261205)
    draw=totals[rng.integers(len(groups),size=(500,len(groups)))].sum(axis=1)
    return dict(value=float(error/n),ci=np.quantile(draw[:,0]/draw[:,1],[.025,.975]).tolist(),
                predicted=int(n),eligible=len(rows),within_2=float(correct/n),
                within_2_ci=np.quantile(draw[:,2]/draw[:,1],[.025,.975]).tolist())


def metric_totals(rows, method):
    out = np.zeros(11)
    for r in rows:
        h=r['reference']
        out[:2]+=(1,h)
        candidate=r['methods'].get(method,{})
        estimate=h if method=='manual' else candidate.get('mph')
        if estimate is None:
            continue
        error=estimate-h
        out[2:8]+=(1,estimate,error,abs(error),abs(error)<=1,abs(error)<=2)
        if candidate.get('accepted'):
            out[8:]+=(1,abs(error)<=2,h)
    return out


def divide(x,y):
    return np.divide(x,y,out=np.full_like(np.asarray(x),np.nan,dtype=float),where=np.asarray(y)>0)


def values(arr):
    n,ref,p,est,bias,absolute,one,two,accepted,correct,_=np.moveaxis(arr,-1,0)
    return {
        'coverage':divide(p,n),
        'mean_speed':divide(est,p),
        'manual_mean':divide(ref,n),
        'difference_from_manual_mean':divide(est,p)-divide(ref,n),
        'bias':divide(bias,p),
        'mae':divide(absolute,p),
        'within_1':divide(one,p),
        'within_2':divide(two,p),
        'within_2_all':divide(two,n),
        'acceptance':divide(accepted,n),
        'precision':divide(correct,accepted),
    }


def summaries(rows, methods, draws=500, seed=20261205):
    videos=defaultdict(list)
    for r in rows:
        videos[r['video']].append(r)
    rng=np.random.default_rng(seed)
    sample=rng.integers(len(videos),size=(draws,len(videos))) if videos else None
    output={}
    for method in methods:
        matrix=np.array([metric_totals(group,method) for group in videos.values()]).reshape(len(videos),11)
        total=matrix.sum(axis=0)
        boot=values(matrix[sample].sum(axis=1)) if sample is not None else {}
        stats={}
        for name,value in values(total).items():
            samples=boot.get(name,np.array([]))
            samples=samples[np.isfinite(samples)]
            stats[name]={'value':float(value) if np.isfinite(value) else None,
                         'ci':np.quantile(samples,[.025,.975]).tolist() if len(samples) else None}
        accepted,correct=int(total[8]),int(total[9])
        if accepted:
            ci=binomtest(correct,accepted).proportion_ci(method='exact')
            exact=[ci.low,ci.high]
        else:
            exact=None
        if method=='manual':
            for field in ('acceptance','precision'):
                stats[field]={'value':None,'ci':None}
        output[method]=dict(metrics=stats,eligible=int(total[0]),predicted=int(total[2]),
            without_speed=int(total[0]-total[2]),needs_review=int(total[0]-accepted) if method!='manual' else None,
            accepted=accepted,correct=correct,precision_exact_ci=exact)
    return output


def collect(allowed=None, video=None):
    design=speed_methods.read(DIR/'design.json')
    rows=[r for r in development_pairs()
          if (allowed is None or (r['video'],r['track']) in allowed)
          and (not video or r['video']==video)
          and not invalid_marks.reference_exposure(r['video'],{'id':r['track']})]
    common=[r for r in rows if all(r['methods'][name]['mph'] is not None for name in POLICIES)]
    display=DISPLAY
    ranked=summaries(rows,display)
    paired=summaries(common,('manual',*POLICIES))
    crossings=[r for r in development_crossings()
               if (allowed is None or (r['video'],r['track']) in allowed)
               and (not video or r['video']==video)]
    for name,summary in ranked.items():
        summary['metrics']['frame_mae']=frame_error(crossings,name)
    common_keys={(r['video'],r['track']) for r in common}
    common_crossings=[r for r in crossings if (r['video'],r['track']) in common_keys]
    for name,summary in paired.items():
        summary['metrics']['frame_mae']=frame_error(common_crossings,name)
    threshold=design.get('development_precision_target',.9)
    qualifies=[name for name in POLICIES if (ranked[name]['metrics']['precision']['value'] or 0)>=threshold]
    qualifies.sort(key=lambda name:(-ranked[name]['accepted'],
        paired[name]['metrics']['mae']['value'] if paired[name]['metrics']['mae']['value'] is not None else float('inf'),
        POLICIES.index(name)))
    for rank,name in enumerate(qualifies,1):
        ranked[name]['rank']=rank
    names={key:name for key,name,*_ in speed_methods.REGISTRY}
    memberships=[{(r['video'],r['track']) for r in rows if r['methods'][name]['mph'] is not None} for name in POLICIES]
    scatter={name:[dict(manual=r['reference'],predicted=r['methods'][name]['mph'], video=r['video'],track=r['track'])
                   for r in rows
                   if r['methods'].get(name,{}).get('mph') is not None] for name in display if name!='manual'}
    return dict(scatter=scatter,reference_riders=len(rows),reference_crossings=len(crossings),videos=len({r['video'] for r in [*rows,*crossings]}),
                common_riders=len(common),primary=ranked,common=paired,names=names,
                method_order=list(display),common_order=['manual',*POLICIES],
                target=threshold,different_riders=any(m!=memberships[0] for m in memberships[1:]),
                clocks=sorted({r['clock'] for r in rows}),provenance='development (out-of-fold)')


def collect_atomic(allowed=None, video=None):
    from . import atomic_speed
    from .speed_registry import ATOMIC, HISTORICAL, REGISTRY

    track_data_path=speed_methods.RESEARCH/'live_deployment/track_based_development.json'
    from . import live_speed
    benchmark=speed_methods.read(track_data_path)
    track_benchmark=benchmark.get('videos',{}) if benchmark.get('source_sha256')==speed_methods.digest(Path(live_speed.__file__)) else {}
    def track_result(row):
        return track_benchmark.get(row['video'],{}).get(str(row['track']),{})

    def eligible(row):
        vid,tid=row['video'],row['track']
        return (speed_methods.partition(vid)=='development'
            and (allowed is None or (vid,tid) in allowed) and (not video or video==vid)
            and not invalid_marks.reference_exposure(vid,{'id':tid}))

    rows=[]
    recorded=atomic_speed.recorded()
    for row in development_pairs():
        if not eligible(row):
            continue
        original=row['methods']
        mapped={name:original.get(key,{}) for name,key in HISTORICAL.items()}
        mapped['track_based']=track_result(row)
        # Hybrid is identical to Ridge only when both saved crossing sources are residuals.
        if len(recorded.get((row['video'],str(row['track'])),{}).get('ridge',{}))==2:
            mapped['ridge']=original.get('hybrid',{})
        rows.append({**row,'methods':mapped})

    crosses=[]
    for row in development_crossings():
        if not eligible(row):
            continue
        raw=row['methods']
        mapped={name:raw[key] for name,key in HISTORICAL.items() if key in raw}
        crosses.append({**row,'methods':mapped})
    regular=crosses
    special=[]
    # Report the same crossing denominator. The saved marks have one
    # reference per physical line except rows explicitly excluded above.
    for mark in speed_methods.read(atomic_speed.R3/'physical_marks.json'):
        if mark['line'] is None or mark['duplicate_line'] or not eligible(mark):
            continue
        hit=recorded.get((mark['video'],str(mark['track'])),{}).get('ridge',{}).get(str(mark['line']+1))
        track_hit=track_result(mark).get('crossings',{}).get(str(mark['line']+1))
        methods={}
        if hit:
            methods['ridge']=hit['frame']
        if track_hit:
            methods['track_based']=track_hit['frame']
        special.append(dict(video=mark['video'],reference=mark['human_frame'],methods=methods))
    order=('manual',*ATOMIC)
    primary=summaries(rows,order)
    for name,summary in primary.items():
        timing=special if name in ('ridge','track_based') else regular
        summary['metrics']['frame_mae']=frame_error(timing,name)
        n=summary['predicted']
        within=summary['metrics']['within_2']['value']
        summary['within_tolerance']=round(n*within) if n and within is not None else 0
        summary['benchmark_available']=name!='track_based' or bool(track_benchmark)
        for key, successes in (('coverage', n), ('within_2_all', summary['within_tolerance'])):
            metric = summary['metrics'][key]
            ci = metric['ci']
            if summary['benchmark_available'] and ci and ci[0] == ci[1]:
                exact = binomtest(successes, summary['eligible']).proportion_ci(method='exact')
                metric['exact_ci'] = [exact.low, exact.high]
    ranked=sorted((name for name in ATOMIC if primary[name]['predicted']),
                  key=lambda name:(-primary[name]['within_tolerance'],primary[name]['metrics']['mae']['value']))
    for rank,name in enumerate(ranked,1):
        primary[name]['rank']=rank
    if track_benchmark:
        primary['track_based']['box_groups']={source:summaries(
            [r for r in rows if r['methods']['track_based'].get('box_source')==source],('track_based',))['track_based']
            for source in ('original','corrected')}
    common_rows=[r for r in rows if all(r['methods'].get(key,{}).get('mph') is not None for key in ATOMIC)]
    common=summaries(common_rows,ATOMIC)
    for name,m in common.items():
        m['metrics']['frame_mae']=dict(predicted=0,eligible=0,value=None,ci=None)

    scatter={name:[dict(manual=r['reference'],predicted=r['methods'][name]['mph'],video=r['video'],track=r['track'])
                   for r in rows if r['methods'].get(name,{}).get('mph') is not None] for name in ATOMIC}
    return dict(reference_riders=len(rows),reference_crossings=len(regular),primary=primary,common=common,common_riders=len(common_rows),
                method_order=list(order),names={key:REGISTRY[key]['name'] for key in order},scatter=scatter,
                clocks=sorted({r['clock'] for r in rows}),provenance='saved development validation')


def export_csv(result):
    output=io.StringIO()
    metrics=('coverage','mean_speed','manual_mean','difference_from_manual_mean','bias','mae','within_1','within_2','within_2_all','acceptance','precision','frame_mae')
    totals=('eligible','predicted','without_speed','needs_review','accepted','correct','rank')
    fields=['scope','method','provenance','clocks','within_tolerance','within_tolerance_all_eligible',*totals,'precision_exact_low','precision_exact_high','crossings_predicted','crossings_eligible','crossing_within_2','crossing_within_2_ci_low','crossing_within_2_ci_high']
    for name in metrics:
        fields.extend((name,f'{name}_video_ci_low',f'{name}_video_ci_high'))
    writer=csv.DictWriter(output,fieldnames=fields)
    writer.writeheader()
    for scope in ('primary','common'):
        for name,summary in result[scope].items():
            row=dict(scope=scope,method=result['names'].get(name,name),provenance=result['provenance'],
                     clocks='; '.join(result['clocks']),**{k:summary.get(k) for k in totals})
            if summary.get('benchmark_available') and name!='manual':
                row['within_tolerance']=summary['within_tolerance']
                row['within_tolerance_all_eligible']=summary['within_tolerance']/summary['eligible'] if summary['eligible'] else None
            row['precision_exact_low'],row['precision_exact_high']=summary['precision_exact_ci'] or (None,None)
            frame=summary['metrics']['frame_mae']
            lower,upper=frame.get('within_2_ci') or (None,None)
            row.update(crossings_predicted=frame['predicted'],crossings_eligible=frame['eligible'],
                       crossing_within_2=frame.get('within_2'),crossing_within_2_ci_low=lower,crossing_within_2_ci_high=upper)
            for metric,info in summary['metrics'].items():
                row[metric]=info['value']
                row[f'{metric}_video_ci_low'],row[f'{metric}_video_ci_high']=info['ci'] or (None,None)
            writer.writerow(row)
    return output.getvalue()
