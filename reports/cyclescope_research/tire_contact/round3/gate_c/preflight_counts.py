"""Report Gate C routing and an aggregate-only holdout planning estimate."""
import csv
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT.parent/'round2')]
from dev_guard import load,check,log,sha
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed
from trajectory_b0b import observed
from candidates import edge_and_gap

# Published Round 2 workbook-comparison human sample sizes. No individual
# holdout records or predictions are needed to reproduce these estimates.
HOLDOUT_COUNTS={'Pleasant Hill Path':1,'Rinehart Path':28,'West Orange Path':5}
CATEGORIES=('accepted','edge','support','fitted_only','missing_detection','failed_threshold')


def read(path):
    return json.loads(path.read_text())


def main():
    allow,rows=load()
    marks=defaultdict(list)
    for r in rows:
        if r['line'] is not None and not r['duplicate_line']:
            marks[r['video'],r['track']].append(r)
    riders=read(HERE/'direction_shift_riders.json')
    metric=read(HERE/'candidate_results.json')['direction_shift']
    predictions=read(ROOT/'b1_predictions.json')['direction_shift']
    fitted=set(read(ROOT/'trajectory_shift.json'))
    states={}
    audit=[]
    counts=defaultdict(Counter)
    for rider in riders:
        v,t=rider['video'],rider['track']
        check(v,allow)
        pair=marks[v,t]
        if v not in states:
            state=read(JOBS/v/'state.json')
            m=state['meta']
            states[v]=(gate_speed.config(REPO,state)['lines'],[m['width'],m['height']],{t['id']:t for t in state['tracks']})
        lines,size,tracks=states[v]
        detection=observed(tracks[t])
        threshold=metric['fold_thresholds'][str(rider['fold'])]
        gap=rider['signals'].get('track_gap')
        if gap is not None:
            reason='accepted' if threshold and gap<=threshold['threshold'] else 'failed_threshold'
            detail='Fold-specific track-gap policy'
        elif rider['automatic'] is None:
            reason='missing_detection' if not len(detection[0]) else 'support'
            detail='No verified detector boxes on the rider track' if reason=='missing_detection' else 'Detected boxes exist, but no usable pair of crossing proposals'
        elif any(str(r['id']) in fitted for r in pair):
            reason='fitted_only'
            detail='At least one proposal relied on fitted boxes'
        else:
            support=[edge_and_gap(detection,predictions[str(r['id'])]['frame'],lines[r['previous_geometry_line']],size) for r in pair]
            if not len(detection[0]):
                reason,detail='missing_detection','No verified detector boxes on the rider track'
            elif any(e is None for e,g in support):
                reason,detail='support','No verified detected box within eight frames of a crossing proposal'
            elif any(e<48 for e,g in support):
                reason,detail='edge','Estimated crossing was within 48 px of the image edge'
            else:
                raise ValueError('Unexplained routing')
        site=pair[0]['site']
        counts[site][reason]+=1
        audit.append(dict(site=site,video=v,track=t,fold=rider['fold'],outcome=reason,detail=detail))
    total=sum(counts.values(),Counter())
    assert len(audit)==124 and total['accepted']==18
    assert total['support']+total['missing_detection']==metric['bypass']['no_pair']+metric['bypass']['unverified_detected_support']
    assert total['edge']==metric['bypass']['edge_under_48px'] and total['fitted_only']==metric['bypass']['fitted_only']
    table={s:dict(reference=sum(c.values()),**{k:c[k] for k in CATEGORIES}) for s,c in sorted(counts.items())}
    forecast={s:dict(historical_two_crossing_reference_riders=n,development_acceptance_rate=table[s]['accepted']/table[s]['reference'],
        expected_accepted=n*table[s]['accepted']/table[s]['reference']) for s,n in HOLDOUT_COUNTS.items()}
    out=dict(development=dict(by_site=table,total=dict(reference=124,**{k:total[k] for k in CATEGORIES}),
                policy='Gate C out-of-fold direction shift with fold-specific thresholds, not the full-development refit',
                category_notes='One first applicable reason per rider. Missing detection means no verified detected boxes on the rider track; support means boxes existed but one or both crossing proposals or their nearby detector support were unavailable.'),
        holdout_planning=dict(by_site=forecast,two_crossing_reference_riders=sum(HOLDOUT_COUNTS.values()),
            expected_accepted_site_weighted=sum(s['expected_accepted'] for s in forecast.values()),
            expected_accepted_pooled=sum(HOLDOUT_COUNTS.values())*18/124,
            count_source='Existing Round 2 aggregate human sample sizes in final_results.json, workbook.sites.*.human.n; historical counts, not newly verified.',
            interpretation='Planning extrapolation applying development acceptance rates; no holdout rerun or rider-level inspection.'))
    path=HERE/'preflight_counts.json'
    path.write_text(json.dumps(out,indent=2)+'\n')
    with (HERE/'development_review_routing.csv').open('w',newline='') as s:
        w=csv.DictWriter(s,fieldnames=list(audit[0]))
        w.writeheader()
        w.writerows(sorted(audit,key=lambda r:(r['site'],r['video'],r['track'])))
    design=ROOT/'b2/final_evaluation_design.json'
    frozen=read(design)
    frozen['preflight_counts']=out
    frozen['preflight_counts_sha256']=sha(path)
    design.write_text(json.dumps(frozen,indent=2)+'\n')
    log('C_preflight_counts',dict(seed=20261204,holdout_aggregate_only=True,holdout_started=False),
        [HERE/'direction_shift_riders.json',HERE/'candidate_results.json',path,design])
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
