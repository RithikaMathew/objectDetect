"""Score detector and association variants on guarded development rider pairs."""
import csv,json,sys
from pathlib import Path
from collections import defaultdict,Counter

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT.parent/'round2'),str(ROOT/'gate_c'),str(ROOT/'b2')]
from dev_guard import load,check,log
from evaluate_experiment import speed
from gate_a import crossing
from write_b0b import avg_ci
from b1_triage import decisions,bootstrap_indices,interval


def iou(a,b):
    intersection=max(0.,min(a[2],b[2])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union>0 else 0.


def read(p):
    return json.loads(p.read_text())


def audit():
    groups=defaultdict(list)
    with (HERE/'crossing_audit.csv').open() as f:
        for r in csv.DictReader(f):
            groups[r['video'],r['track']].append(r)
    result={}
    for name,kind in [('support_routed',{'support','fitted_only','missing_detection'}),('accepted',{'accepted'})]:
        scope=[g for g in groups.values() if g[0]['routing'] in kind]
        unsupported=[r for g in scope for r in g if r['detection_within_2']=='False']
        known_edges=[r for r in unsupported if r['projected_clearance_px']]
        close=[r for r in known_edges if float(r['projected_clearance_px'])<48]
        med={}
        for field in ('projected_clearance_px','nearest_detected_width','nearest_detected_height','anchor_box_width','anchor_box_height'):
            values=[float(r[field]) for g in scope for r in g if r[field]]
            med[field]=[float(np.median(values)),len(values)] if values else None
        result[name]=dict(riders=len(scope),crossings=sum(map(len,scope)),riders_with_both_within2=sum(
            all(r['detection_within_2']=='True' for r in g) for g in scope),
            missing_within2=len(unsupported),missing_with_known_clearance=len(known_edges),
            missing_within48=len(close),missing_without_position=len(unsupported)-len(known_edges),
            riders_with_edge_and_missing=len({(r['video'],r['track']) for r in close}),medians=med)
    return result


def estimate(task,extra,pts,size):
    before={int(f):b for f,b in task['observed'].items() if abs(int(f)-task['anchor'])<=42}
    added={int(f):b for f,b in extra.items()}
    # Accept only independently assigned detections with a neighboring assignment
    # or an original observation within two frames. No coasted tracker boxes.
    valid={f:b for f,b in added.items() if any(0<abs(f-g)<=2 for g in added) or any(abs(f-g)<=2 for g in before)}
    merged=valid|before
    fs=sorted(merged)
    if len(fs)<3:
        return None,valid
    b=np.array([merged[f] for f in fs])
    points=np.column_stack([(b[:,0]+b[:,2])/2,b[:,3]])
    width=b[:,2]-b[:,0]
    edge=max(1,min(8,len(fs)//3))
    displacement=np.median(points[-edge:],axis=0)-np.median(points[:edge],axis=0)
    norm=np.linalg.norm(displacement)
    if norm<3:
        return None,valid
    # PTS interpolation is done against the shared decoded frame grid below.
    fit=crossing((fs,points,width,displacement/norm,[]),task['line'],.4)
    if not fit or abs(fit['frame']-task['anchor'])>22:
        return None,valid
    t=fit['frame']
    nearest=min(fs,key=lambda f:abs(f-t))
    if abs(nearest-t)>2:
        return None,valid
    lower=[f for f in fs if f<=t]
    upper=[f for f in fs if f>t]
    gap=(upper[0]-lower[-1]) if lower and upper else abs(nearest-t)
    p0,p1=np.array(task['line']); u=p1-p0
    i=fs.index(nearest)
    p=p0+np.dot(points[i]-p0,u)/np.dot(u,u)*u
    x,y=p
    clock=sorted((int(f),z) for f,z in pts.items() if z is not None)
    if clock and clock[0][0]<=t<=clock[-1][0]:
        fit['pts']=float(np.interp(t,[f for f,z in clock],[z for f,z in clock]))
    fit.update(track_gap=gap,edge=float(min(x,size[0]-x,y,size[1]-y)))
    return fit,valid


def main():
    allowed,raw=load()
    rows={r['id']:r for r in raw if not r['duplicate_line'] and r['line'] is not None}
    paths=[HERE/f'part_{i}.json' for i in range(3)]
    requests=read(HERE/'requests.json')
    jobs={v['video']:v for v in requests}
    results=sum((read(p) for p in paths),[])
    assert {v['video'] for v in results}==set(jobs)
    for v in results:
        check(v['video'],allowed)
    log('support_score',dict(seed=20261204,threshold_target=.9,edge_px=48,tolerance=2),[HERE/'requests.json',*paths])
    original={int(k):v for k,v in read(ROOT/'b1_predictions.json')['direction_shift'].items()}
    fitted=set(map(int,read(ROOT/'trajectory_shift.json')))
    old={int(r['mark']):r['detection_within_2']=='True' for r in csv.DictReader((HERE/'crossing_audit.csv').open())}
    baseline=read(ROOT/'gate_c/direction_shift_riders.json')
    groups=defaultdict(list)
    for r in rows.values():
        groups[r['video'],r['track']].append(r)
    report={}
    for method in results[0]['variants']:
        direct=old.copy()
        pred={}
        newhits=set()
        qa=Counter()
        added_boxes=set()
        suspect=set()
        support_timing=[]
        for v in results:
            request=jobs[v['video']]
            result=v['variants'][method]
            qa.update(result['qa'])
            for task in request['tasks']:
                k=task['mark']
                row=rows[k]
                hit,confirmed=estimate(task,result['boxes'].get(str(k),{}),request['pts'],request['size'])
                new_frames=set(confirmed)-set(map(int,task['observed']))
                for f in new_frames:
                    ident=(v['video'],task['track'],f)
                    added_boxes.add(ident)
                    if any(tid!=task['track'] and iou(confirmed[f],b)>=.5
                           for tid,*b in request['other'].get(str(f),[])):
                        suspect.add(ident)
                gained=not direct[k] and any(abs(f-row['human_frame'])<=2 for f in new_frames)
                direct[k]|=gained
                if hit:
                    pred[k]=hit
                if gained:
                    newhits.add(k)
                    if hit:
                        support_timing.append((v['video'],abs(hit['frame']-row['human_frame'])))
        riders=[]
        both=Counter()
        projected=Counter()
        available_timing=[]
        for b in baseline:
            key=b['video'],b['track']
            pair=groups[key]
            site=pair[0]['site']
            ids=[r['id'] for r in pair]
            if all(direct.get(k,False) for k in ids):
                both[site]+=1
            signals=dict(b['signals'])
            mph=b['automatic'] if signals else None
            state='old_supported' if signals else 'review'
            if all(k in pred for k in ids):
                estimates=[pred[k] for k in ids]
                projected[site]+=1
                if not signals and all(p['edge']>=48 for p in estimates):
                    mph=speed(pair,estimates)
                    if mph is not None:
                        signals={'track_gap':max(p['track_gap'] for p in estimates)}
                        state='new_support'
                        for r,p in zip(pair,estimates):
                            available_timing.append((r['video'],abs(p['frame']-r['human_frame'])))
            riders.append(dict(video=b['video'],track=b['track'],fold=b['fold'],site=site,error=abs(mph-b['human']) if mph is not None else None,
                               signals=signals,state=state))
        policy=decisions(riders,['track_gap'],.9,2)
        by_site=defaultdict(Counter)
        accepted_rows=defaultdict(list)
        for r in riders:
            f=policy['fold_thresholds'][r['fold']]
            accept=bool(f and r['signals'] and r['signals']['track_gap']<=f['threshold'])
            x=by_site[r['site']]
            x['riders']+=1
            x['accepted']+=accept
            x['accepted_correct']+=bool(accept and r['error']<=2)
            x['new_support']+=r['state']=='new_support'
            if accept:
                accepted_rows[r['site']].append((r['video'],r['error']<=2))
        site_results={}
        for site,counts in by_site.items():
            accepted=accepted_rows[site]
            labels=np.array([a[1] for a in accepted])
            site_results[site]=dict(counts,precision=float(labels.mean()) if accepted else None,
                precision_ci=interval([float(labels[ix].mean()) for ix in bootstrap_indices([a[0] for a in accepted])]))

        report[method]=dict(observed_within2_both=dict(both),both_supported_proposals=dict(projected),by_site=site_results,policy=policy,
                            newly_supported_crossings=len(newhits),newly_supported_mae=avg_ci(support_timing),
                            added_boxes=len(added_boxes),added_other_track_overlap=len(suspect),box_qa=qa,rerouted_mae=avg_ci(available_timing))
    original_support=Counter()
    for rider in baseline:
        pair=groups[rider['video'],rider['track']]
        if all(old.get(r['id'],False) for r in pair):
            original_support[pair[0]['site']]+=1
    output=dict(audit=audit(),original_observed_within2_both=dict(original_support),results=report,video_count=len(results),
                media_missing=[v['video'] for v in results if not v['readable']])
    (HERE/'results.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print({k:(sum(v['observed_within2_both'].values()),v['policy']['n'],v['policy']['precision']) for k,v in report.items()})


if __name__=='__main__':
    main()
