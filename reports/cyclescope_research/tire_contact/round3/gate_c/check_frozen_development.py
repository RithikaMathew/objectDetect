"""Exercise the frozen model using development clips and scoring labels only after inference."""
import sys,json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT/'b2')]
from dev_guard import load,check,log
from candidate_model import predict_track,accepted_pair
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed,timing
from evaluate_experiment import speed
from collections import defaultdict

def main():
    allow,raw=load()
    path=HERE/'frozen_direction_shift.json'
    config=json.loads(path.read_text())
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    requests=defaultdict(set)
    for r in rows:
        check(r['video'],allow)
        requests[r['video']].add(r['track'])
    proposals={}
    for v,ids in requests.items():
        check(v,allow)
        folder=JOBS/v
        state=json.loads((folder/'state.json').read_text())
        lines=gate_speed.config(REPO,state)['lines']
        ts,_=timing(state['meta'],folder,True)
        for track in state['tracks']:
            if track['id'] in ids:
                proposals[v,track['id']]=predict_track(track,lines,state['meta'],ts,config)
    by_track=defaultdict(list)
    for r in rows:
        by_track[r['video'],r['track']].append(r)
    eligible=0
    accepted=[]
    for key,pair in by_track.items():
        if len(pair)!=2 or pair[0]['line']==pair[1]['line']:
            continue
        reference=speed(pair,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in pair])
        if reference is None:
            continue
        eligible+=1
        estimates=[proposals[key].get(r['physical_line_id']) for r in pair]
        if accepted_pair(estimates):
            mph=speed(pair,estimates)
            if mph is not None:
                accepted.append((key,mph,reference))
    result=dict(scope='Development refit smoke test, not cross-validation',eligible_riders=eligible,accepted=len(accepted),
                within_tolerance=sum(abs(mph-reference)<=config['speed_tolerance_mph'] for _,mph,reference in accepted))
    (HERE/'frozen_development_smoke.json').write_text(json.dumps(result,indent=2)+'\n')
    log('C_frozen_model_development_smoke',dict(seed=20261204,holdout_started=False),[path,HERE/'candidate_model.py'])
    print(result)

if __name__=='__main__':
    main()
