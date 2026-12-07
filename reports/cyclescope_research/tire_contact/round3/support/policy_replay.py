"""Replay fixed development thresholds and compare crossing-support definitions."""
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT.parent/'round2'),str(ROOT/'gate_c')]
from dev_guard import load,check,log,sha
from score import estimate
from candidates import edge_and_gap
from evaluate_experiment import speed
from write_b0b import avg_ci


def read(path):
    return json.loads(path.read_text())


def nearest(frames,t):
    return min((abs(int(f)-t) for f in frames),default=float('inf'))


def geometry(boxes):
    f=np.array(sorted(map(int,boxes)))
    b=np.array([boxes[str(x)] for x in f]).reshape(-1,4)
    return f,np.c_[(b[:,0]+b[:,2])/2,b[:,3],b[:,2]-b[:,0],b[:,3]-b[:,1]]


def summary(rows):
    return avg_ci([(r['video'],r['error']) for r in rows])


def main():
    allowed,raw=load()
    groups=defaultdict(list)
    for r in raw:
        if r['line'] is not None and not r['duplicate_line']:
            groups[r['video'],r['track']].append(r)
    inputs=[HERE/f'part_{i}.json' for i in range(3)]
    requests=read(HERE/'requests.json')
    req={v['video']:v for v in requests}
    base=read(ROOT/'gate_c/direction_shift_riders.json')
    original=read(ROOT/'b1_predictions.json')['direction_shift']
    fitted=set(read(ROOT/'trajectory_shift.json'))
    result=read(HERE/'results.json')['results']['lower_confidence']
    limits=result['policy']['fold_thresholds']
    for v in requests:
        check(v['video'],allowed)
        assert v['fold']==allowed[v['video']]['fold']
    log('support_fixed_policy_replay',dict(seed=20261204,no_tuning=True,fold_thresholds=limits),
        [*inputs,HERE/'requests.json',HERE/'results.json',ROOT/'gate_c/direction_shift_riders.json',
         ROOT/'b1_predictions.json'])
    tasks={}
    marks={r['id']:r for r in raw}
    ref_new=[]
    estimate_new=[]
    for v in sum((read(x) for x in inputs),[]):
        check(v['video'],allowed)
        q=req[v['video']]
        boxes=v['variants']['lower_confidence']['boxes']
        for task in q['tasks']:
            k=task['mark']
            row=marks[k]
            old=task['observed']
            candidate,confirmed=estimate(task,boxes.get(str(k),{}),q['pts'],q['size'])
            added=set(confirmed)-set(map(int,old))
            tasks[k]=dict(task=task,extra=confirmed,candidate=candidate,added=added)
            if candidate is None:
                continue
            h=row['human_frame']
            t=candidate['frame']
            item=dict(video=v['video'],site=q['site'],track=row['track'],mark=k,frame=t,
                      error=abs(t-h),source='redetection')
            if nearest(old,h)>2 and nearest(added,h)<=2:
                ref_new.append(item)
            if nearest(old,t)>2 and nearest(added,t)<=2:
                estimate_new.append(item)
    funnel=defaultdict(Counter)
    accepted_frames=[]
    rider_rows=[]
    fields=('reference','verified_both','strict_estimated_within2','strict_edge','strict_track_gap','strict_accepted',
            'policy_estimated_support','policy_edge','policy_track_gap','accepted','accepted_preserved_outside2')
    for item in base:
        pair=groups[item['video'],item['track']]
        site=pair[0]['site']
        counts=funnel[site]
        ids=[r['id'] for r in pair]
        lookup=[tasks.get(k) for k in ids]
        old=[original.get(str(k)) for k in ids]
        expanded=[x['candidate'] if x else None for x in lookup]
        old_geometry=[]
        for k,p,x in zip(ids,old,lookup):
            if p and x and str(k) not in fitted:
                _,boxes=geometry(x['task']['observed'])
                f=np.array(sorted(map(int,x['task']['observed'])))
                edge,gap=edge_and_gap((f,boxes),p['frame'],x['task']['line'],req[item['video']]['size'])
                at=nearest(f,p['frame'])
                old_geometry.append((edge,gap,at))
            else:
                old_geometry.append((None,None,float('inf')))
        old_support=all(edge is not None for edge,gap,dist in old_geometry)
        old_edge=old_support and all(edge>=48 for edge,gap,dist in old_geometry)
        expanded_support=all(p is not None for p in expanded)
        expanded_edge=expanded_support and all(p['edge']>=48 for p in expanded)
        verified=all(x and (any(abs(int(f)-x['task']['anchor'])<=42 for f in x['task']['observed']) or x['extra']) for x in lookup)
        # Keep the original eligible branch. The supplement is only a fallback.
        used=item['signals'] or (expanded_edge and speed(pair,expanded) is not None)
        if item['signals']:
            source='original'
            predictions=old
            distances=[d for _,_,d in old_geometry]
            gap=item['signals']['track_gap']
        elif used:
            source='redetection'
            predictions=expanded
            distances=[nearest(set(map(int,x['task']['observed']))|set(x['extra']),p['frame']) for x,p in zip(lookup,expanded)]
            gap=max(p['track_gap'] for p in expanded)
        else:
            source=None
            predictions=None
            distances=None
            gap=None
        # Pick the already-selected branch when there is one. For riders routed
        # before timing acceptance, count eligible paths up to the edge gate.
        est_support=bool((used and max(distances)<=2) or
                         (not used and ((old_support and all(d<=2 for _,_,d in old_geometry)) or expanded_support)))
        elig_edge=bool(used and max(distances)<=2)
        threshold=limits[str(item['fold'])]
        accepted=bool(used and threshold and gap<=threshold['threshold'])
        row=dict(site=site,video=item['video'],track=item['track'],source=source,reference=True,
                 verified_both=bool(verified),strict_estimated_within2=est_support,strict_edge=elig_edge,
                 strict_track_gap=elig_edge and accepted,strict_accepted=elig_edge and accepted,
                 policy_estimated_support=bool(old_support or expanded_support or item['signals']),policy_edge=bool(used),
                 policy_track_gap=accepted,accepted=accepted,
                 accepted_preserved_outside2=accepted and max(distances)>2)
        counts.update({k:int(row[k]) for k in fields})
        rider_rows.append(row)
        if accepted:
            for r,p,d,x in zip(pair,predictions,distances,lookup):
                evidence=set(map(int,x['task']['observed']))
                if source=='redetection':
                    evidence.update(x['extra'])
                accepted_frames.append(dict(video=r['video'],site=site,track=r['track'],mark=r['id'],source=source,
                    frame=p['frame'],error=abs(p['frame']-r['human_frame']),estimated_distance=d,
                    reference_distance=nearest(evidence,r['human_frame'])))
    totals=sum(funnel.values(),Counter())
    assert totals['reference']==124 and totals['accepted']==result['policy']['n']
    assert all(v['strict_estimated_within2']<=v['verified_both'] for v in funnel.values())
    cross={str(r['mark']):r for r in estimate_new}
    original_compare={str(r['mark']):r for r in ref_new}
    same=set(cross)&set(original_compare)
    estimate_accept=[r for r in accepted_frames if r['estimated_distance']<=2]
    output=dict(funnel={s:dict(v) for s,v in sorted(funnel.items())},totals=dict(totals),
        thresholds={k:v['threshold'] if v else None for k,v in limits.items()},
        timing=dict(accepted=summary(accepted_frames),accepted_estimated_within2=summary(estimate_accept),
                    accepted_reference_within2=summary([r for r in accepted_frames if r['reference_distance']<=2]),
                    accepted_original=summary([r for r in accepted_frames if r['source']=='original']),
                    accepted_redetection=summary([r for r in accepted_frames if r['source']=='redetection']),
                    newly_supported_reference_frame=summary(ref_new),newly_supported_estimated_frame=summary(estimate_new),
                    newly_supported_common=summary([cross[k] for k in same]),
                    newly_supported_estimate_only=summary([r for k,r in cross.items() if k not in same])),
        notes='Verified support means matched original or confirmed supplemental detections in the line-local window. The original candidate retains its eight-frame detection rule; the redetection supplement requires support within two frames of its own estimate.')
    for name,items in [('fixed_policy_riders.csv',rider_rows),('accepted_crossing_errors.csv',accepted_frames),
                       ('estimated_supported_new_crossings.csv',estimate_new)]:
        with (HERE/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)
    (HERE/'policy_replay.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output,indent=2))


if __name__=='__main__':
    main()
