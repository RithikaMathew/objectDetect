"""Report the authorized frozen predictions without rerunning model inference."""
import csv
import json
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
from scipy.stats import binomtest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT.parent),str(ROOT/'gate_c')]
from final_evaluator import crossing_details,speed_summary,boot,accepted_pair
from evaluate_experiment import speed
from dev_guard import load,check,sha
from score import estimate


def read(path):
    return json.loads(path.read_text())


def numbers(value):
    return f'{value:.2f}' if value is not None else '—'


def percent(value):
    return f'{value:.1%}' if value is not None else '—'


def bound(x,iv,kind=numbers):
    return f'{kind(x)} [{kind(iv[0])}, {kind(iv[1])}]' if x is not None and iv else kind(x)


def exact(correct,n):
    if not n:
        return None
    result=binomtest(correct,n).proportion_ci(confidence_level=.95,method='exact')
    return [result.low,result.high]


def join(rows,proposals,acceptance):
    groups=defaultdict(list)
    crosses={}
    for r in rows:
        hit=proposals(r)
        if hit:
            crosses[r['id']]=hit
        groups[r['video'],r['track']].append(r)
    pairs=[]; accepted_rows=[]
    for (video,track),g in groups.items():
        if len(g)!=2 or g[0]['line']==g[1]['line']:
            continue
        human=speed(g,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in g])
        if human is None:
            continue
        p=[crosses.get(r['id']) for r in g]
        automatic=speed(g,p)
        allowed=automatic is not None and acceptance(video,track,p)
        if allowed:
            accepted_rows.extend(g)
        pairs.append(dict(video=video,track=track,site=g[0]['site'],human=human,automatic=automatic,
                          accepted=allowed,error=automatic-human if automatic is not None else None,
                          sources=sorted({q.get('source','original') for q in p if q})))
    return crosses,pairs,accepted_rows


def development_comparison():
    # Use saved out-of-fold detector outputs only. This reconstructed comparison
    # is descriptive and does not select or change the frozen candidate.
    allowed,raw=load()
    records={r['id']:r for r in raw if r['line'] is not None and not r['duplicate_line']}
    groups=defaultdict(list)
    for r in records.values():
        groups[r['video'],r['track']].append(r)
    requests={q['video']:q for q in read(HERE/'requests.json')}
    original=read(ROOT/'b1_predictions.json')['direction_shift']
    fitted=set(read(ROOT/'trajectory_shift.json'))
    raw_parts=sum((read(HERE/f'part_{i}.json') for i in range(3)),[])
    supplement={}
    for v in raw_parts:
        check(v['video'],allowed)
        req=requests[v['video']]
        boxes=v['variants']['lower_confidence']['boxes']
        for t in req['tasks']:
            k=t['mark']
            fit,_=estimate(t,boxes.get(str(k),{}),req['pts'],req['size'])
            if fit is not None and fit['edge']>=48:
                supplement[k]=fit
    routes={(r['video'],int(r['track'])):r for r in csv.DictReader((HERE/'fixed_policy_riders.csv').open())}
    set_final={}
    for key,group in groups.items():
        route=routes.get(key)
        if route and route['source']=='redetection':
            for r in group:
                set_final[r['id']]=supplement[r['id']]
        else:
            for r in group:
                if str(r['id']) in original and str(r['id']) not in fitted:
                    set_final[r['id']]=original[str(r['id'])]
    rows=list(records.values())
    proposals,pairs,accepted=join(rows,lambda r:set_final.get(r['id']),
        lambda video,track,p:routes[video,track]['accepted']=='True')
    assert len(pairs)==124 and len(accepted)==54
    valid=[r for r in pairs if r['automatic'] is not None]
    return dict(crossing=crossing_details(rows,proposals),accepted_crossing=crossing_details(accepted,proposals),
        paired={field:speed_summary(valid,field) for field in ('automatic','human')},
        accepted=27,reference=124,correct=27,n_paired=len(valid))


def timing_row(label,doc):
    f=doc['frames']
    cells=[bound(f.get('mae'),doc.get('frame_mae_ci')),
           bound(f.get('medae'),f.get('medae_video_ci')),bound(f.get('bias'),f.get('bias_video_ci'))]
    cells.extend(bound(f.get(f'within_{i}'),f.get(f'within_{i}_video_ci'),percent) for i in (1,2,3))
    return f'| {label} | {f["n"]}/{f["eligible"]} | '+' | '.join(cells)+' |'


def speed_row(label,doc):
    if doc is None:
        return f'| {label} | 0 | — | — | — |'
    return f'| {label} | {doc["n"]} | '+' | '.join(bound(doc[k]['value'],doc[k]['video_ci']) for k in ('mean','median','p85'))+' |'


def main():
    gate=ROOT/'gate_c'
    run=read(HERE/'authorized_holdout_job.json')
    design=read(ROOT/'b2/final_evaluation_design.json')
    assert run['design_sha256']==sha(ROOT/'b2/final_evaluation_design.json')
    assert (gate/'final_holdout_started.json').exists()
    out=read(gate/'final_holdout_results.json')
    independent=read(gate/'final_independent_predictions.json')
    rows=[r for r in read(ROOT.parent/'round2/physical_marks.json') if r['split']=='test' and r['line'] is not None and not r['duplicate_line']]
    choices,pairs,accepted_crossings=join(rows,
        lambda r:independent.get(r['video'],{}).get(str(r['track']),{}).get(str(r.get('physical_line_id',r['line']+1))),
        lambda v,t,p:accepted_pair(p))
    selected=[r for r in pairs if r['accepted']]
    correct=sum(abs(r['error'])<=2 for r in selected)
    paired=[r for r in pairs if r['automatic'] is not None]
    assert len(choices)==out['crossing']['frames']['n']
    assert len(pairs)==out['speed_policy']['eligible']
    assert len(selected)==out['speed_policy']['accepted'] and correct==out['speed_policy']['correct']
    accepted_stats=crossing_details(accepted_crossings,choices)
    dev=development_comparison()
    evidence=dict(run=run,overall=out,holdout_accepted_timing=accepted_stats,accepted_riders=selected,
                  accepted_exact_precision_ci=exact(correct,len(selected)),development_exploratory=dev,
                  times_holdout_scored=3)
    (HERE/'authorized_final_report_data.json').write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n')
    lines=['## Authorized final holdout evaluation','',
      f'**Final held-out result.** Slurm job {run["job"]} ran the frozen **direction shift plus RT-DETR v3 low-confidence redetection supplement**. '
      'The detector confidence was 0.05, the edge clearance gate was 48 px, and the final track-gap cutoff was 28 frames. '
      'The holdout has now been scored **three times total**: the first pilot, Round 2, and this single authorized final evaluation of the frozen candidate. '
      'The initial cluster launch failed during import before creating a run marker or reading the scoring annotations. '
      'A compatibility launcher loaded the same frozen functions without editing their source.',
      '',
      '### 1. Crossing and rider coverage, with review routes','',
      '| Population | Eligible | With proposal | Accepted |','| --- | ---: | ---: | ---: |',
      f'| Crossings | {len(rows)} | {len(choices)} | {len(accepted_crossings)} |',
      f'| Reference riders | {len(pairs)} | {len(paired)} | {len(selected)} |','',
      '| Rider review reason | Riders |','| --- | ---: |']
    for k,n in out['review_reasons'].items():
        lines.append(f'| {k.replace("_"," ")} | {n} |')
    lines.extend(['','Review reasons can overlap for a rider whose crossings triggered different rules.',
      '', '### 2. Crossing timing error','',
      '| Population | Predicted / eligible | MAE, frames | Median absolute error, frames | Signed bias, frames | Within ±1 frame | Within ±2 frames | Within ±3 frames |',
      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
      timing_row('All eligible',out['crossing']),timing_row('Accepted rider crossings',accepted_stats),
      '', 'Intervals are 95% video bootstraps. Positive bias means the estimate was later than the manual mark.',
      '', '### 3. Rider acceptance within ±2 mph','',
      '| Site | Reference riders | Accepted | Coverage | Correct | Wrong | Precision [95% exact binomial CI] |',
      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |'])
    for s in ['Overall',*sorted({r['site'] for r in pairs})]:
        group=[r for r in pairs if s=='Overall' or r['site']==s]
        accepted=[r for r in group if r['accepted']]
        c=sum(abs(r['error'])<=2 for r in accepted)
        lines.append(f'| {s} | {len(group)} | {len(accepted)} | {percent(len(accepted)/len(group))} | {c} | '
                     f'{len(accepted)-c} | {bound(c/len(accepted) if accepted else None,exact(c,len(accepted)),percent)} |')
    lines.extend(['','| Site | Video | Track | Automatic mph | Manual mph | Signed error mph | Within ±2 mph |',
                  '| --- | --- | ---: | ---: | ---: | ---: | --- |'])
    for r in sorted(selected,key=lambda p:(p['site'],p['video'],p['track'])):
        lines.append(f'| {r["site"]} | {r["video"]} | {r["track"]} | {numbers(r["automatic"])} | '
                     f'{numbers(r["human"])} | {numbers(r["error"])} | {"Yes" if abs(r["error"])<=2 else "No"} |')
    if not selected:
        lines.append('| — | — | — | — | — | — | — |')
    lines.extend(['','Precision uses two-sided Clopper–Pearson intervals. All other reported intervals are video bootstraps.',
      '', '### 4. Accepted rider speed distribution and agreement','',
      '| Source | Riders | Mean mph | Median mph | 85th percentile mph |',
      '| --- | ---: | ---: | ---: | ---: |'])
    lines.extend(speed_row(f'Accepted {k}',out['accepted'][k]) for k in ('automatic','human'))
    agreement=out.get('accepted_speed_agreement',{})
    lines.extend(['','| Agreement on accepted riders | mph [95% video CI] |','| --- | ---: |'])
    for k in ('mae','bias'):
        val=agreement.get(k,{})
        lines.append(f'| {k} | {bound(val.get("value"),val.get("video_ci"))} |')
    lines.extend(['', '### 5. Fully manual cohort and paired automatic speed distributions','',
        '| Source | Riders | Mean mph [95% video CI] | Median mph [95% video CI] | 85th percentile mph [95% video CI] |',
        '| --- | ---: | ---: | ---: | ---: |',
        speed_row('Fully manual cohort',out['human_full']),
        speed_row('Paired automatic',out['paired']['automatic']),
        speed_row('Paired manual',out['paired']['human']),
        '', '### 6. Site, physical line and support subgroups','',
        '| Site | Crossings with proposals / eligible | Riders with proposals / reference | Accepted riders |',
        '| --- | ---: | ---: | ---: |'])
    for site in sorted({r['site'] for r in pairs}):
        m=[r for r in rows if r['site']==site]
        p=[r for r in pairs if r['site']==site]
        lines.append(f'| {site} | {sum(r["id"] in choices for r in m)}/{len(m)} | '
                     f'{sum(r["automatic"] is not None for r in p)}/{len(p)} | {sum(r["accepted"] for r in p)} |')
    lines.extend(['','| Breakdown | Crossings with proposals / eligible | Frame MAE [95% video CI] |',
                  '| --- | ---: | ---: |'])
    for label,o in [*((f'Physical line {k}',v) for k,v in out['by_line'].items()),
                    ('Verified detector support',out['verified_detection']),('Edge under 48 px',out['edge_under_48'])]:
        f=o['frames']
        lines.append(f'| {label} | {f["n"]}/{f["eligible"]} | {bound(f.get("mae"),o["frame_mae_ci"])} |')
    lines.extend(['', 'The two support rows are descriptive subsets. Edge-near crossings can also have verified detector support.',
       '', '### Development comparison','',
       '**Exploratory, post-hoc.** Development values reconstruct the same quantities from the saved out-of-fold outputs. '
       'Development used the pre-frozen fold-specific cutoffs of 9, 28 and 28 frames. The final evaluation used the frozen 28-frame cutoff.',
       '',
       '| Quantity | Development | Final holdout |','| --- | ---: | ---: |'])
    lines.append(f'| Accepted / reference | {dev["accepted"]}/{dev["reference"]} | {len(selected)}/{len(pairs)} |')
    lines.append(f'| Correct / accepted within ±2 mph | {dev["correct"]}/{dev["accepted"]} | {correct}/{len(selected)} |')
    for label,a,b in [('All timing',dev['crossing'],out['crossing']),('Accepted timing',dev['accepted_crossing'],accepted_stats)]:
        f,g=a['frames'],b['frames']
        for metric,key,kind in [('MAE','mae',numbers),('median absolute error','medae',numbers),('bias','bias',numbers),
                                ('within ±1 frame','within_1',percent),('within ±2 frames','within_2',percent),
                                ('within ±3 frames','within_3',percent)]:
            lines.append(f'| {label} {metric} | {kind(f.get(key))} | {kind(g.get(key))} |')
    lines.append(f'| Riders with paired estimates | {dev["n_paired"]} | {len(paired)} |')
    for source in ('automatic','human'):
        for name in ('mean','median'):
            da=dev['paired'][source]; ho=out['paired'][source]
            lines.append(f'| Paired {source} {name}, mph | {numbers(da[name]["value"] if da else None)} | '
                         f'{numbers(ho[name]["value"] if ho else None)} |')
    lines.extend(['','[Frozen design](b2/final_evaluation_design.json) · [Frozen evaluator output](gate_c/final_holdout_results.json) · '
                  '[Reporting data and exact intervals](support/authorized_final_report_data.json)'])
    textfile=ROOT/'ROUND3.md'
    previous=textfile.read_text().split('\n## Authorized final holdout evaluation',1)[0].rstrip()
    textfile.write_text(previous+'\n\n'+'\n'.join(lines)+'\n')
    print('Held-out reference riders',len(pairs),'accepted',len(selected),'correct',correct,'exact CI',exact(correct,len(selected)))


if __name__=='__main__':
    main()
