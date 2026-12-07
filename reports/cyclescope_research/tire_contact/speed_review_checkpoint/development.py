"""Replay saved development proposals; build separate website evidence."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
TIRE=HERE.parent
R3=TIRE/'round3'
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT),str(TIRE),str(R3),str(R3/'support'),str(R3/'gate_c'),str(TIRE/'round2')]
from cyclescope.service import gate_speed
from dev_guard import load
from evaluate_experiment import frame_summary,speed_rows
from extract_ground_truth import box_index
from score import estimate


def read(path):
    return json.loads(path.read_text())


def keyed(predictions):
    return {int(k):p for k,p in predictions.items()}


def box_contact(track, line, frame, shift=0):
    boxes=box_index(track)
    frames=sorted(boxes)
    if not frames or not frames[0]<=frame<=frames[-1] or line is None:
        return None
    b=np.asarray([boxes[f] for f in frames])
    points=np.column_stack(((b[:,0]+b[:,2])/2,b[:,3]))
    point=np.array([np.interp(frame,frames,p) for p in points.T])
    if shift:
        n=max(1,min(8,len(frames)//3))
        d=np.median(points[-n:],axis=0)-np.median(points[:n],axis=0)
        length=np.linalg.norm(d)
        if length:
            point+=d/length*np.interp(frame,frames,b[:,2]-b[:,0])*shift
    a,z=np.asarray(line); axis=z-a
    return (a+axis*np.dot(point-a,axis)/np.dot(axis,axis)).tolist()


def main():
    allowed,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    by_id={r['id']:r for r in rows}
    missing={int(r['mark']) for r in csv.DictReader((R3/'missing_crops.csv').open())}&by_id.keys()
    assert len(rows)==251 and len(missing)==59
    orphan=[r for r in rows if r['id'] in missing]
    baseline=read(R3/'baseline_predictions.json')
    b1=read(R3/'b1_predictions.json')
    fit=keyed(read(R3/'trajectory_shift.json'))
    requests={q['video']:q for q in read(R3/'support/requests.json')}
    routes={(r['video'],int(r['track'])):r for r in csv.DictReader((R3/'support/fixed_policy_riders.csv').open())}
    redetection=defaultdict(dict)
    for part in range(3):
        for video in read(R3/f'support/part_{part}.json'):
            vid=video['video']
            assert vid in allowed
            req=requests[vid]
            for name,variant in video['variants'].items():
                for t in req['tasks']:
                    pred,extra=estimate(t,variant['boxes'].get(str(t['mark']),{}),req['pts'],req['size'])
                    if pred is not None:
                        boxes={**{int(f):b for f,b in t['observed'].items()},**extra}
                        pred['point']=box_contact({'boxes':[[f,*b] for f,b in boxes.items()]},t['line'],pred['frame'],.4)
                        redetection[name][t['mark']]=pred
    original=keyed(baseline['box'])
    direction=keyed(b1['direction_shift'])
    strip=keyed(b1['line_strip'])
    lower=redetection['lower_confidence']
    methods={'Original box':original,'Original direction shift':keyed(baseline['direction_shift']),
             'Detected-box trajectory':fit,'Line-strip classifier (box-free pixels)':strip,
             **{f'Redetection: {name}':v for name,v in redetection.items()},
             'Recovery union (lower-confidence, trajectory, line strip)':strip|fit|lower}
    result=[]
    reference_riders=len(speed_rows(rows,{}))
    for name,proposals in methods.items():
        stats=frame_summary(orphan,proposals)
        # Riders stay in this denominator when at least one crossing lacked an original crop.
        targets={(r['video'],r['track']) for r in orphan}
        fallback={k:v for k,v in direction.items() if k not in missing}
        pairs=[p for p in speed_rows(rows,fallback|proposals) if (p['video'],p['track']) in targets]
        found=[p for p in pairs if p['automatic'] is not None]
        result.append(dict(method=name,predicted_missing=stats['n'],eligible_missing=59,
            frame_mae=stats.get('mae'),within_2=stats.get('within_2'),
            proposal_speed_pairs_with_direction_shift_fallback=len(found),reference_pairs=len(pairs),
            speed_mae_mph=float(np.mean([abs(p['automatic']-p['human']) for p in found])) if found else None))
    with (HERE/'missing_crop_recovery.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=result[0]);writer.writeheader();writer.writerows(result)
    found_ids=set().union(*(p.keys() for p in methods.values()))
    with (HERE/'missing_crop_cases.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(('mark','video','track','site','methods_with_proposal','official_outcome'))
        for r in orphan:
            k=r['id']
            writer.writerow((k,r['video'],r['track'],r['site'],'; '.join(name for name,p in methods.items() if k in p),
                'proposal exists; review reliability' if k in found_ids else 'no proposal; human review'))
    cfg=R3/'b2/final_evaluation_design.json'
    design_hash=hashlib.sha256(cfg.read_bytes()).hexdigest()
    sources={
        'original_box':hashlib.sha256((R3/'baseline_predictions.json').read_bytes()).hexdigest(),
        'frozen':design_hash,
    }
    states={}
    by_video=defaultdict(dict)
    for r in rows:
        vid,tid,k=r['video'],r['track'],r['id']
        if vid not in states:
            state=read(ROOT/'cyclescope/data/jobs'/vid/'state.json')
            states[vid]=state,{t['id']:t for t in state['tracks']}
        state,tracks=states[vid]
        track=tracks.get(tid)
        gate=gate_speed.config(ROOT,state)
        route=routes.get((vid,tid),{})
        rider=by_video[vid].setdefault(str(tid),dict(original_box={},frozen={},accepted=route.get('accepted')=='True',
            reason='Track gap exceeds the development fold threshold' if route.get('policy_edge')=='True' else
            'Insufficient edge clearance' if route.get('policy_estimated_support')=='True' else
            'Missing verified detector support at one or both crossings'))
        for method,proposal in [
            ('original_box',original.get(k)),
            ('frozen',lower.get(k) if route.get('source')=='redetection' else direction.get(k) if k not in fit else None)]:
            if proposal is None or track is None:
                continue
            line=r.get('line_geometry')
            if line is None and gate:
                from candidate_model import physical_lines
                line=gate['lines'][physical_lines(gate['lines'])[r['line']]]
            frame=proposal['frame']
            point=proposal.get('point') or box_contact(track,line,frame,.4 if method=='frozen' else 0)
            if point is None:
                continue
            rider[method][str(r['line']+1)]={**proposal,'point':point}
    (HERE/'development_website_predictions.json').write_text(json.dumps(dict(hashes=sources,videos=by_video),allow_nan=False,separators=(',',':'))+'\n')
    print('Development eligible',len(rows),'missing',len(missing),'reference riders',reference_riders,
          'missing with no proposal',len(missing-found_ids))
    for row in result:
        print(row)


if __name__=='__main__':
    main()
