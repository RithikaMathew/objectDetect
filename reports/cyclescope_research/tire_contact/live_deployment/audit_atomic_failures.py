"""Replay three candidate changes on the guarded development partition."""
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import isotonic_regression
from scipy.ndimage import median_filter
from scipy.special import expit

HERE=Path(__file__).resolve().parent
R3=HERE.parent/'round3'
sys.path[:0]=[str(HERE.parents[3]),str(HERE.parent),str(R3),str(R3/'support')]
from cyclescope.service import invalid_marks, speed_method_results as summary, speed_methods
from dev_guard import load,check
from b1_models import descriptor, load_pixels, ridge
from evaluate_experiment import classifier_predictions, fit_classifier
from score_b0b import strip_features
from score import estimate
from prepare_experiment import supported_crossing


def read(path):
    return json.loads(path.read_text())


def probabilities(samples, scores):
    groups=defaultdict(list)
    for row,p in zip(samples,scores):
        groups[row['mark']].append((row['frame'],float(p)))
    return groups


def strip_candidate(trace):
    trace=sorted(dict(trace).items())
    if len(trace)<9:
        return None,'short window'
    frames,p=map(np.array,zip(*trace))
    p=median_filter(p,size=3,mode='nearest')
    if np.median(p[:4])>=.5 or np.median(p[-4:])<=.5:
        return None,'endpoints do not straddle 0.5'
    fitted=isotonic_regression(p).x
    frame,_=supported_crossing(frames,fitted-.5,1,gap_limit=3)
    if frame is None:
        return None,'ambiguous or missing-frame transition'
    return float(frame),'proposal'


@lru_cache(maxsize=None)
def clock(video):
    folder=speed_methods.ROOT/'cyclescope/data/jobs'/video
    state=read(folder/'state.json')
    return speed_methods.playback_pts(state['meta'],folder)


def evaluate(records,pairs,proposals):
    grouped=defaultdict(list)
    for k,r in records.items():grouped[r['video'],r['track']].append(k)
    frame=[abs(f-records[k]['human_frame']) for k,f in proposals.items()]
    speeds=[]
    for key,r in pairs.items():
        marks=grouped[key]
        if len(marks)!=2 or any(k not in proposals for k in marks):continue
        a,b=(proposals[k] for k in marks)
        mark=records[marks[0]]
        pts=clock(key[0]) if r['clock']=='playback PTS' else []
        if pts and 0<=min(a,b) and max(a,b)<len(pts)-1:
            def timestamp(f):
                i=int(f)
                return pts[i]+(f-i)*(pts[i+1]-pts[i])
            duration=abs(timestamp(a)-timestamp(b))
        else:
            duration=abs(a-b)/mark['fps']
        if duration<=1/mark['fps']:continue
        mph=mark['distance_ft']*3600/(5280*duration)
        speeds.append(abs(mph-r['reference']))
    return dict(crossings=len(frame),crossing_mae=float(np.mean(frame)) if frame else None,
        crossing_within2=sum(e<=2 for e in frame),pairs=len(speeds),speed_mae=float(np.mean(speeds)) if speeds else None,
        speed_within2=sum(e<=2 for e in speeds))


def run():
    allowed,raw=load()
    all_records={r['id']:r for r in raw if r['line'] is not None and not r['duplicate_line']}
    records={k:r for k,r in all_records.items() if not invalid_marks.reference_exposure(r['video'],{'id':r['track']})}
    for r in records.values():check(r['video'],allowed)
    pairs={(r['video'],r['track']):r for r in summary.development_pairs()
           if not invalid_marks.reference_exposure(r['video'],{'id':r['track']})}
    records_by_rider=defaultdict(dict)
    for k,r in records.items():records_by_rider[r['video'],r['track']][r['line']+1]=k
    published=summary.collect_atomic()
    valid=read(HERE.parent/'speed_review_checkpoint/development_website_predictions.json')['videos']
    frozen={}; original={}
    for (video,tid),rows in records_by_rider.items():
        entry=valid.get(video,{}).get(str(tid),{})
        for dest,name in [(frozen,'frozen'),(original,'original_box')]:
            for line,k in rows.items():
                if hit:=entry.get(name,{}).get(str(line)):dest[k]=hit
    supported={}; cues=defaultdict(lambda:defaultdict(dict)); support_misses=Counter()
    requests={row['video']:row for row in read(R3/'support/requests.json')}
    for file in sorted((R3/'support').glob('part_*.json')):
        for result in read(file):
            video=result['video'];check(video,allowed)
            if not result.get('readable'):continue
            req=requests[video]
            added=result['variants']['lower_confidence']['boxes']
            for task in req['tasks']:
                k=int(task['mark'])
                if k not in records:continue
                proposal,confirmed=estimate(task,added.get(str(k),{}),req['pts'],req['size'])
                if proposal and k in frozen and abs(proposal['frame']-frozen[k]['frame'])<1e-7:
                    frozen[k]={**frozen[k],'source':'low_confidence_redetection'}
                if k in original:continue
                if not confirmed:
                    support_misses['no confirmed supplemental boxes']+=1;continue
                merged={**confirmed,**{int(f):b for f,b in task['observed'].items()}}
                candidates=[]
                a,b=np.asarray(task['line'])
                line=b-a
                def side(box):
                    return line[0]*(box[3]-a[1])-line[1]*((box[0]+box[2])/2-a[0])
                for f in sorted(merged):
                    if f+1 not in merged or (f not in confirmed and f+1 not in confirmed):continue
                    prev,nxt=side(merged[f]),side(merged[f+1])
                    if prev*nxt<0 and abs(f-task['anchor'])<=18:
                        u=prev/(prev-nxt)
                        x=(merged[f][0]+merged[f][2])/2
                        y=merged[f][3]
                        next_x=(merged[f+1][0]+merged[f+1][2])/2
                        next_y=merged[f+1][3]
                        candidates.append(dict(frame=float(f+u),point=[float(x+u*(next_x-x)),float(y+u*(next_y-y))],
                            line_geometry=task['line'],bracket=[f,f+1]))
                if len(candidates)==1:
                    cue=candidates[0]
                    supported[k]=cue['frame']
                    r=records[k]
                    cues[video][str(r['track'])][str(r['line']+1)]=cue
                else:support_misses['no unique adjacent box crossing']+=1
    # Refit a ridge to the actual frozen priors on other video folds.
    original_crops,recovered,_=load_pixels(all_records)
    ranked=defaultdict(list)
    for samples,images,_ in (original_crops,recovered):
        for row,im in zip(samples,images):ranked[row['mark']].append((row,im))
    keys=[k for k in sorted(frozen) if ranked[k]]
    x=np.array([np.r_[descriptor(records[k],frozen[k],ranked[k],None),
                         frozen[k].get('source')=='low_confidence_redetection'] for k in keys])
    y=np.array([records[k]['human_frame']-frozen[k]['frame'] for k in keys])
    folds=np.array([records[k]['fold'] for k in keys])
    corrected={}
    for fold in np.unique(folds):
        val=np.flatnonzero(folds==fold);train=np.flatnonzero(folds!=fold)
        assert {records[keys[i]]['video'] for i in val}.isdisjoint(records[keys[i]]['video'] for i in train)
        for i,delta in zip(val,ridge(x,y,train,10)(x[val])):
            corrected[keys[i]]=float(frozen[keys[i]]['frame']+delta)
    # Score the same 64-pixel strip crops, folds and labels. Only change the
    # abstention policy for traces the original transition rule could not use.
    train_rows=[];train_x=[];test_rows=[];test_x=[]
    for shard in range(3):
        for dest,rows,features in [(R3/'gpu'/f'part_{shard}',train_rows,train_x),(R3/f'pixels_{shard}',test_rows,test_x)]:
            source=read(dest.with_suffix('.json'))
            old=dest.parent.name=='gpu'
            selected=source['samples' if old else 'strip']
            with np.load(dest.with_suffix('.npz')) as data:
                f=strip_features(data['images' if old else 'strip'])
            for row,v in zip(selected,f):
                if row['mark'] in records:
                    rows.append(row);features.append(v)
    x_old=np.array(train_x);x_test=np.array(test_x)
    offsets=np.array([row['frame']-records[row['mark']]['human_frame'] for row in train_rows])
    l2=read(HERE.parent/'round2/frozen_round2_policy.json')['classifier_l2']
    baseline={}; added={};strip_misses=Counter()
    for fold in range(3):
        validation=np.array([records[row['mark']]['fold']==fold for row in train_rows])
        train=(~validation)&(abs(offsets)>2)
        w=fit_classifier(x_old[train],(offsets[train]>0).astype(float),l2)
        target=np.array([records[row['mark']]['fold']==fold for row in test_rows])
        for rows,x,mask in [(train_rows,x_old,validation),(test_rows,x_test,target)]:
            selected=[row for row,take in zip(rows,mask) if take]
            p=expit(x[mask]@w)
            current=classifier_predictions(selected,p)
            baseline.update({k:v['frame'] for k,v in current.items()})
            for k,trace in probabilities(selected,p).items():
                if k not in current:
                    result,reason=strip_candidate(trace)
                    strip_misses[reason]+=1
                    if result is not None:added[k]=result
    # Include only already scored archive crop support for the strict variant.
    scored=read(R3/'b1_predictions.json')['line_strip']
    strict={int(k):v['frame'] for k,v in scored.items() if int(k) in records}
    # Compare the replay on existing windows; old published metrics remain intact.
    added={k:v for k,v in added.items() if k not in baseline}
    geometry={k:v['frame'] for k,v in original.items()}
    redetected={k:f for k,f in corrected.items() if frozen[k].get('source')=='low_confidence_redetection'}
    old_ridge={int(k):v['frame'] for k,v in read(R3/'b1_predictions.json')['hybrid'].items()
               if int(k) in records and v.get('hybrid_source')=='residual'}
    output=dict(ridge_archived=evaluate(records,pairs,old_ridge),
        ridge_archive_plus_redetected=evaluate(records,pairs,redetected|old_ridge),
        ridge_redetected_prior=evaluate(records,pairs,{k:frozen[k]['frame'] for k in redetected}),
        ridge_redetected_refit=evaluate(records,pairs,redetected),
        review_box_candidates=cues,eligible_crossings=len(records),eligible_pairs=len(pairs),archived={
        name:published['primary'][name] for name in ('original_box','ridge','line_strip')},
        box_baseline=evaluate(records,pairs,geometry),box_candidate=evaluate(records,pairs,geometry|supported),
        box_added=evaluate(records,pairs,supported),box_reasons=dict(support_misses),
        ridge_prior=evaluate(records,pairs,{k:frozen[k]['frame'] for k in corrected}),
        ridge_refit=evaluate(records,pairs,corrected),ridge_redetection=sum(
            frozen[k].get('source')=='low_confidence_redetection' for k in corrected),
        strip_published=evaluate(records,pairs,strict),strip_replay=evaluate(records,pairs,baseline),
        strip_candidate=evaluate(records,pairs,baseline|added),strip_reasons=dict(strip_misses))
    output['by_site']={site:{
        name:evaluate({k:v for k,v in records.items() if v['site']==site},
                      {k:v for k,v in pairs.items() if v['site']==site},
                      {k:v for k,v in predictions.items() if records[k]['site']==site})
        for name,predictions in [('box_baseline',geometry),('box_candidate',geometry|supported),
            ('ridge_prior',{k:frozen[k]['frame'] for k in corrected}),('ridge_refit',corrected),
            ('strip_baseline',baseline),('strip_candidate',baseline|added)]}
        for site in sorted({v['site'] for v in records.values()})}
    (HERE/'atomic_failure_audit.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in output.items() if k not in ('archived','by_site','review_box_candidates')},indent=2))


if __name__=='__main__':
    run()
