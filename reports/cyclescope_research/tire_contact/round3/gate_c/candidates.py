"""Compare the two prespecified speed-review candidates on guarded video folds."""
import json,sys
from collections import defaultdict,Counter
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT/'b2')]
from dev_guard import load,check,log
from additions import combine,boot
from b1_triage import choose,decisions
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed
from evaluate_experiment import speed
from trajectory_b0b import observed,support

SEED=20261204
EDGE=48
TARGET=.9
TOLERANCE=2


def read(path):
    return json.loads(path.read_text())


def save(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def edge_and_gap(track,time,line,size):
    """Line projection and gap from detections around the predicted time only."""
    frames,boxes=track
    if not len(frames):
        return None,None
    i=int(np.argmin(abs(frames-time)))
    if abs(frames[i]-time)>8:
        return None,None
    ax,bx=np.asarray(line)
    u=bx-ax
    p=boxes[i,:2]
    at=ax+u*(np.dot(p-ax,u)/np.dot(u,u))
    x,y=at
    w,h=size
    return float(min(x,w-x,y,h-y)),support(frames,time)[1]


def moments(pairs,name):
    if not pairs:
        return None
    funcs=dict(mean=np.mean,median=np.median,p85=lambda q:np.quantile(q,.85))
    return {k:dict(value=float(fn([a[name] for a in pairs])),
                   ci=boot(pairs,lambda g:float(fn([a[name] for a in g])))) for k,fn in funcs.items()}


def policy_rows(items,score):
    provisional=decisions(items,[score],TARGET,TOLERANCE)
    thresholds=provisional['fold_thresholds']
    accepted=[]
    for item in items:
        fit=thresholds[item['fold']]
        if fit and score in item['signals'] and item['signals'][score]<=fit['threshold'] and item['error'] is not None:
            accepted.append(item)
    provisional['reference_riders']=len(items)
    provisional['accepted_summary']={k:moments(accepted,k) for k in ('automatic','human','bias')}
    comparable=[p for p in items if p['error'] is not None]
    provisional['all_automatic_summary']={k:moments(comparable,k) for k in ('automatic','human','bias')}
    provisional['eligible_for_triage']=sum(score in item['signals'] for item in items)
    return provisional


def main():
    allow,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    records={r['id']:r for r in rows}
    saved=read(ROOT/'b1_predictions.json')
    predictions={name:{int(k):v for k,v in saved[name].items()} for name in ('direction_shift','hybrid')}
    features={r['id']:r['signals'] for r in read(ROOT/'b1_signals_per_mark.json')}
    fitted={int(k) for k in read(ROOT/'trajectory_shift.json')}
    for collection in [features,*predictions.values()]:
        if not all(k in records for k in collection):
            raise PermissionError('Data outside development allowlist')
    log('C_candidate_comparison',dict(seed=SEED,edge_limit=EDGE,tolerance=TOLERANCE,target=TARGET,fitted='manual'),
        [ROOT/n for n in ('b1_predictions.json','b1_signals_per_mark.json','trajectory_shift.json')])
    videos={}
    observed_tracks={}
    groups=defaultdict(list)
    for r in rows:
        groups[r['video'],r['track']].append(r)
    output={}
    full_human=[]
    for name,model in predictions.items():
        items=[]
        bypass=Counter()
        for (video,track_id),marks in groups.items():
            if len(marks)!=2 or marks[0]['line']==marks[1]['line']:
                continue
            human=speed(marks,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in marks])
            if human is None:
                continue
            full_human.append(human) if name=='direction_shift' else None
            proposed=[model.get(r['id']) for r in marks]
            mph=speed(marks,proposed)
            case=dict(video=video,track=track_id,fold=marks[0]['fold'],human=human,automatic=mph,
                      bias=mph-human if mph is not None else None,error=abs(mph-human) if mph is not None else None,
                      signals={})
            items.append(case)
            if mph is None:
                bypass['no_pair']+=1
                continue
            if any(r['id'] in fitted for r in marks):
                bypass['fitted_only']+=1
                continue
            check(video,allow)
            if video not in videos:
                state=read(JOBS/video/'state.json')
                m=state['meta']
                videos[video]=(gate_speed.config(REPO,state)['lines'],[m['width'],m['height']],
                               {t['id']:t for t in state['tracks']})
            lines,size,tracks=videos[video]
            key=(video,track_id)
            if key not in observed_tracks:
                observed_tracks[key]=observed(tracks[track_id])
            support_data=[edge_and_gap(observed_tracks[key],p['frame'],lines[r['previous_geometry_line']],size)
                          for r,p in zip(marks,proposed)]
            if any(e is None for e,g in support_data):
                bypass['unverified_detected_support']+=1
                continue
            if any(e<EDGE for e,g in support_data):
                bypass['edge_under_48px']+=1
                continue
            if name=='direction_shift':
                case['signals']={'track_gap':max(g for e,g in support_data)}
            else:
                signals=[dict(features[r['id']],edge_projection=e,track_gap=g,fitted_support=0)
                         for r,(e,g) in zip(marks,support_data)]
                case['signals']={k:max(x,signals[1][k]) for k,x in signals[0].items() if k in signals[1]}
        if name=='hybrid':
            items,alphas=combine(items,TOLERANCE)
            output['hybrid_regularization']=alphas
        score='track_gap' if name=='direction_shift' else 'combined'
        outcome=policy_rows(items,score)
        outcome['bypass']=dict(bypass)
        outcome['score']=score
        output[name]=outcome
        save(f'{name}_riders.json',items)
    output['tolerance']=TOLERANCE
    output['target']=TARGET
    output['edge_px']=EDGE
    save('candidate_results.json',output)
    print({name:(output[name]['n'],output[name]['precision'],output[name]['bypass']) for name in predictions})


if __name__=='__main__':
    main()
