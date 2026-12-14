"""Freeze development decisions, then perform the one final holdout evaluation."""
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import expit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import evaluate_experiment as ev
from extract_ground_truth import JOBS, frame_pts, timing
from gate_a import crossing, metrics, box_index
from prepare_experiment import CFG

ev.OUT=HERE


def read(name):
    return json.loads((HERE/name).read_text())


def save(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


@lru_cache(maxsize=None)
def state_clock(video):
    folder=JOBS/video
    state=json.loads((folder/'state.json').read_text())
    tracks={t['id']:t for t in state['tracks']}
    return tracks,timing(state['meta'],folder,True)[0]


def baseline(r,params):
    tracks,times=state_clock(r['video'])
    boxes=box_index(tracks[r['track']])
    frames=sorted(boxes)
    result={k:dict(v) for k,v in r['predictions'].items() if v['frame'] is not None}
    if 'box' in result:
        box=result['box']
        for name,shift in [('global_shift',params['global_frames']),('site_shift',params['site_frames'][r['site']])]:
            t=box['frame']-shift
            if t>=0:
                result[name]=dict(box,frame=t,pts=frame_pts(t,times))
    if len(frames)>=2 and 'physical_line_geometry' in r:
        points=np.array([((boxes[f][0]+boxes[f][2])/2,boxes[f][3]) for f in frames])
        edge=max(1,min(8,len(frames)//3))
        vector=np.median(points[-edge:],axis=0)-np.median(points[:edge],axis=0)
        length=np.linalg.norm(vector)
        direction=vector/length if length else np.zeros(2)
        widths=np.array([boxes[f][2]-boxes[f][0] for f in frames])
        shifted=crossing((frames,points,widths,direction,times),r['physical_line_geometry'],params['box_width_fraction'])
        if shifted:
            result['direction_shift']=shifted
    return result


def baselines(rows,params):
    names=('box','smooth9','global_shift','site_shift','direction_shift')
    out={name:{} for name in names}
    for r in rows:
        variants=baseline(r,params[str(r['fold'])] if r['split']=='development' else params)
        for name in names:
            if name in variants:
                out[name][r['id']]=variants[name]
    return out


def classify(samples,x,selected,train,labels,l2):
    fitted=ev.fit_classifier(x[train],labels[train],l2)
    predictions=ev.classifier_predictions([s for s,k in zip(samples,selected) if k],expit(x[selected]@fitted))
    return predictions


def score_inputs(rows,proposals):
    # Existing features include keypoint/probability confidence, support bracket and
    # temporal residual. Compare each proposal with track geometry for direction/order.
    values={k:dict(v) for k,v in proposals.items() if ev.usable(v)}
    ev.adjust_scores(rows,values)
    for row in rows:
        p=values.get(row['id'])
        if p is None:
            continue
        anchor=row.get('anchor')
        if anchor is None:
            p['score']=0.
            continue
        p['score']/=1+abs(anchor-p['frame'])/24
    return values


def crossing_table(rows,predictions,threshold,tolerance):
    counts=Counter()
    errors=[]
    for row in rows:
        p=predictions.get(row['id'])
        if not ev.usable(p):
            counts['unpredicted']+=1
            continue
        error=p['frame']-row['human_frame']
        accept=threshold is not None and p['score']>=threshold
        if accept:
            errors.append(error)
        counts[('accepted_' if accept else 'rejected_')+('correct' if abs(error)<=tolerance else 'wrong')]+=1
    return table(counts,len(rows),errors,tolerance)


def rider_table(rows,predictions,threshold):
    pairs=ev.speed_rows(rows,predictions,threshold)
    counts=Counter()
    errors=[]
    for pair in pairs:
        if pair['automatic'] is None:
            counts['unpredicted']+=1
            continue
        error=pair['automatic']-pair['human']
        accept=pair['marks_skipped']==2
        if accept:
            errors.append(error)
        counts[('accepted_' if accept else 'rejected_')+('correct' if abs(error)<=1 else 'wrong')]+=1
    return table(counts,len(pairs),errors,1)


def table(counts,n,errors,tolerance):
    keys=('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong','unpredicted')
    n_accepted=counts['accepted_correct']+counts['accepted_wrong']
    return dict(**{k:counts[k] for k in keys},coverage=n_accepted/n if n else None,eligible=n,
                n_accepted=n_accepted,precision=counts['accepted_correct']/n_accepted if n_accepted else None,
                error=ev.describe(errors,(tolerance,)))


def calibrate(rows,predictions):
    thresholds=sorted({p['score'] for p in predictions.values() if p['score']>0})
    definitions={'within_2_frames':lambda t:crossing_table(rows,predictions,t,2),
                 'within_3_frames':lambda t:crossing_table(rows,predictions,t,3),
                 'within_1_mph':lambda t:rider_table(rows,predictions,t)}
    result={}
    for criterion,compute in definitions.items():
        risk=[dict(threshold=t,**compute(t)) for t in thresholds]
        eligible=[r for r in risk if r['n_accepted']>=CFG['minimum_accepted_dev_crossings']]
        targets={}
        for target in (.70,.80,.90,.95,.99):
            qualifying=[r for r in eligible if r['precision']>=target]
            targets[str(target)]=max(qualifying,key=lambda r:r['coverage']) if qualifying else None
        result[criterion]=dict(targets=targets,risk=risk)
    return result


def compare(rows,models):
    if not rows:
        return {name:None for name in models}
    return {name:metrics(rows,p) for name,p in models.items()}


def run(final=False):
    records=read('physical_marks.json')
    eligible=[r for r in records if r['line'] is not None and not r['duplicate_line']]
    dev=[r for r in eligible if r['split']=='development']
    fold_params=read('development_baselines.json')
    samples=read('crop_samples.json')
    pose_data=read('pose_development.json')
    with np.load(HERE/'crops.npz') as archive:
        dev_idx=[i for i,s in enumerate(samples) if records[s['mark']]['split']=='development']
        dev_pixels=archive['images'][dev_idx]
        features=ev.features(dev_pixels,archive['masks'][dev_idx])
    dev_samples=[samples[i] for i in dev_idx]
    folds=np.array([records[s['mark']]['fold'] for s in dev_samples])
    diff=np.array([s['frame']-records[s['mark']]['human_frame'] for s in dev_samples])
    labels=(diff>0).astype(float)
    trainable=np.abs(diff)>CFG['label_exclusion_frames']
    box=baselines(dev,fold_params['parameters'])
    cv={}
    for l2 in CFG['classifier_l2']:
        pred={}
        for fold in range(CFG['folds']):
            pred.update(classify(dev_samples,features,folds==fold,(folds!=fold)&trainable,labels,l2))
        cv[l2]=pred
    pixel_ids={s['mark'] for s in dev_samples}
    pixel_dev=[r for r in dev if r['id'] in pixel_ids]
    l2=min(cv,key=lambda n:ev.objective(pixel_dev,cv[n]))
    box.update(classifier_a=cv[l2],pose_b={int(k):v for k,v in pose_data['predictions'].items()})
    dev_models={name:score_inputs(dev,p) for name,p in box.items()}
    loss={name:ev.objective(dev,p) for name,p in dev_models.items()}
    winner=min(loss,key=loss.get)
    calibration=calibrate(dev,dev_models[winner])
    development_common=[r for r in dev if all(ev.usable(p.get(r['id'])) for p in dev_models.values())]
    freeze=dict(scope='Exploratory development only',seed=CFG['seed'],model=winner,classifier_l2=l2,
                loss=loss,pixel_subset_loss={n:ev.objective(pixel_dev,p) for n,p in dev_models.items()},
                all=compare(dev,dev_models),pixel_subset=compare(pixel_dev,dev_models),
                intersection=compare(development_common,dev_models),development_marks=len(dev),
                pixel_marks=len(pixel_dev),common_marks=len(development_common),calibration=calibration,
                classifier_training_frames=int(trainable.sum()),split_manifest_sha256=hashlib.sha256(
                    (HERE.parent/'split_manifest.json').read_bytes()).hexdigest())
    save('development_results.json',freeze)
    print('Development selection',winner,loss,flush=True)
    if not final:
        return
    save('frozen_round2_policy.json',dict(freeze,frozen_at=datetime.now(timezone.utc).isoformat()))
    lock=HERE/'final_evaluation_started.json'
    with lock.open('x') as stream:
        json.dump(dict(prior_pilot_evaluations=1,round2_final_evaluations=1),stream)
    test=[r for r in eligible if r['split']=='test']
    test_idx=[i for i,s in enumerate(samples) if records[s['mark']]['split']=='test']
    held_samples=[samples[i] for i in test_idx]
    with np.load(HERE/'crops.npz') as archive:
        pixels=archive['images'][test_idx]
        test_features=ev.features(pixels,archive['masks'][test_idx])
    w=ev.fit_classifier(features[trainable],labels[trainable],l2)
    np.save(HERE/'classifier_a_final.npy',w)
    models=baselines(test,fold_params['frozen_development_fit'])
    models['classifier_a']=ev.classifier_predictions(held_samples,expit(test_features@w))
    from train_pose import infer
    from ultralytics import YOLO
    models['pose_b'],pose_diagnostics,_=infer(YOLO(str(HERE/'pose_final.pt')),held_samples,pixels,
                                              {r['id']:r for r in test},'cpu')
    models={name:score_inputs(test,p) for name,p in models.items()}
    common=[r for r in test if all(ev.usable(p.get(r['id'])) for p in models.values())]
    pixel_ids={s['mark'] for s in held_samples}
    test_pixels=[r for r in test if r['id'] in pixel_ids]
    triage={}
    for criterion,info in calibration.items():
        compute=(lambda t:rider_table(test,models[winner],t)) if criterion=='within_1_mph' else (
            lambda t:crossing_table(test,models[winner],t,2 if criterion=='within_2_frames' else 3))
        triage[criterion]={key:compute(t['threshold'] if t else None) for key,t in info['targets'].items()}
    chosen=calibration['within_2_frames']['targets']['0.95']
    threshold=chosen['threshold'] if chosen else None
    pairs=ev.speed_rows(test,models[winner],threshold)
    hybrid=[p for p in pairs if p['marks_skipped'] and p['hybrid'] is not None]
    if not hybrid:
        for p in pairs:
            p['hybrid']=None
    risk=[]
    for entry in calibration['within_2_frames']['risk']:
        stat=crossing_table(test,models[winner],entry['threshold'],2)
        risk.append(dict(stat,accepted_within_2=stat['precision'],threshold=entry['threshold'],
                         rider_policy=rider_table(test,models[winner],entry['threshold'])))
    result=dict(scope='Final fixed holdout evaluation',total_holdout_evaluations=2,final_evaluations_this_round=1,
                holdout_marks=len(test),pixel_marks=len(test_pixels),common_marks=len(common),
                all=compare(test,models),pixel_subset=compare(test_pixels,models),intersection=compare(common,models),
                by_site={site:compare([r for r in test if r['site']==site],models) for site in sorted({r['site'] for r in test})},
                by_line={str(i+1):compare([r for r in test if r['line']==i],models) for i in range(2)},
                pose_diagnostics=pose_diagnostics,model=winner,triage=triage,
                hybrid=dict(status='applicable' if hybrid else 'not applicable',riders_with_accepted_mark=len(hybrid),
                    error=ev.describe([p['hybrid']-p['human'] for p in hybrid],(1,2)),
                    video_bootstrap_bias_95_ci=ev.video_ci(hybrid,'hybrid')),
                risk_coverage=risk,workbook=ev.group_audit(pairs))
    ev.make_figures(test,models,pairs,risk)
    with (HERE/'final_crossings.csv').open('w',newline='') as stream:
        fields=['video','site','track','line','crossing_order','method','human_frame','predicted_frame','score']
        writer=csv.DictWriter(stream,fields)
        writer.writeheader()
        for name,p in models.items():
            for r in test:
                proposal=p.get(r['id'],{})
                writer.writerow(dict(video=r['video'],site=r['site'],track=r['track'],line=r['physical_line_id'],
                    crossing_order=r['crossing_order'],method=name,human_frame=r['human_frame'],
                    predicted_frame=proposal.get('frame'),score=proposal.get('score')))
    if pairs:
        with (HERE/'final_rider_pairs.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,list(pairs[0]))
            writer.writeheader()
            writer.writerows(pairs)
    save('final_results.json',result)


if __name__=='__main__':
    if '--final' in sys.argv and (HERE/'final_evaluation_started.json').exists():
        raise SystemExit('The final holdout run already started. Preserve the recorded result.')
    run(final='--final' in sys.argv)
