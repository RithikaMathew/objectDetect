"""Prepared scoring entry point. Invoke only after separate go-ahead and frozen inference."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT.parent),str(ROOT.parent/'round2')]
from evaluate_experiment import speed,describe
from gate_a import metrics


def read(path):
    return json.loads(path.read_text())


def check_digest(path,expected):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError(f'Artifact fingerprint mismatch: {path.name}')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frozen-run',required=True,type=Path,
                        help='Development-frozen artifact and policy manifest')
    parser.add_argument('--annotations',required=True,type=Path,help='Approved sealed evaluation labels')
    parser.add_argument('--predictions',required=True,type=Path,help='Outputs of the frozen inference without annotations')
    args=parser.parse_args()
    design=read(HERE/'final_evaluation_design.json')
    run=read(args.frozen_run)
    if not run.get('methods') or not run.get('inference_artifacts') or not run.get('policies'):
        raise ValueError('A complete development-frozen manifest is required')
    for item in run['inference_artifacts']:
        check_digest(Path(item['path']),item['sha256'])
    split=ROOT.parent/'split_manifest.json'
    check_digest(split,design['split_sha256'])
    allowed={r['video_id'] for r in read(split)['videos'] if r['split']=='test'}
    # Creation of this marker is exclusive, so the scorer can only be started once.
    with (HERE/'final_holdout_started.json').open('x') as stream:
        json.dump(dict(frozen_run=str(args.frozen_run),design_sha256=design['split_sha256']),stream)
    rows=[r for r in read(args.annotations) if r['line'] is not None and not r['duplicate_line']]
    if not rows or any(r['video'] not in allowed for r in rows):
        raise PermissionError('Scoring requested a non-holdout video')
    ids={r['id'] for r in rows}
    results={}
    models=read(args.predictions)
    if sorted(models)!=sorted(run['methods']):
        raise ValueError('Predicted methods do not match the freeze')
    for name,proposals in models.items():
        predicted={int(k):v for k,v in proposals.items()}
        if not set(predicted)<=ids:
            raise PermissionError('Predicted record outside scoring population')
        summaries={'all':metrics(rows,predicted)}
        subsets=[r for r in rows if r.get('detected_box_at_crossing')]
        if subsets:
            summaries['detected_box']=metrics(subsets,predicted)
        policy=run['policies'].get(name)
        if policy:
            groups=defaultdict(list)
            for r in rows:
                groups[r['video'],r['track']].append(r)
            accepted=[]
            eligible=0
            for group in groups.values():
                if len(group)!=2 or group[0]['line']==group[1]['line']:
                    continue
                human=speed(group,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in group])
                if human is None:
                    continue
                eligible+=1
                auto=[predicted.get(r['id']) for r in group]
                mph=speed(group,auto)
                if mph is None:
                    continue
                values=[x.get(policy['score_field']) for x in auto]
                if not all(v is not None for v in values):
                    continue
                if policy['accept_when']=='at_most':
                    keep=max(values)<=policy['threshold']
                elif policy['accept_when']=='at_least':
                    keep=min(values)>=policy['threshold']
                else:
                    raise ValueError('Frozen policy must specify score direction')
                if keep:
                    accepted.append(mph-human)
            successes=sum(abs(e)<=policy['tolerance_mph'] for e in accepted)
            summaries['speed_policy']=dict(n_eligible=eligible,n_accepted=len(accepted),n_correct=successes,
                                           speed_error=describe(accepted,(1,1.5,2)))
        results[name]=summaries
    (HERE/'final_holdout_results.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
