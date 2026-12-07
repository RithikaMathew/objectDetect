"""Fit deployment-only regression artifacts using the development partition."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
TIRE=HERE.parent
R3=TIRE/'round3'
sys.path[:0]=[str(HERE.parents[3]),str(TIRE),str(R3),str(TIRE/'round2')]
import b1_models as b1
from dev_guard import load
from evaluate_experiment import features, fit_classifier, speed
from score_b0b import strip_features


def read(path):
    return json.loads(path.read_text())


def labeled(samples,records):
    offsets=np.array([s['frame']-records[s['mark']]['human_frame'] for s in samples])
    return abs(offsets)>2,(offsets>0).astype(float)


def main():
    allow,rows=load()
    records={r['id']:r for r in rows if r['line'] is not None and not r['duplicate_line']}
    original,recovered,_=b1.load_pixels(records)
    samples,images,masks=original
    ok,label=labeled(samples,records)
    l2=read(TIRE/'round2/frozen_round2_policy.json')['classifier_l2']
    classifier=fit_classifier(features(images,masks)[ok],label[ok],l2)
    xx,yy=[],[]
    for i in range(3):
        shard=R3/f'gpu/part_{i}'
        strip=read(shard.with_suffix('.json'))['samples']
        keep,label=labeled(strip,records)
        with np.load(shard.with_suffix('.npz')) as data:
            xx.append(strip_features(data['images'])[keep])
        yy.append(label[keep])
    strip_weights=fit_classifier(np.concatenate(xx),np.concatenate(yy),l2)
    ranked=defaultdict(list)
    for media in (original,recovered):
        for sample,image in zip(media[0],media[1]):
            ranked[sample['mark']].append((sample,image))
    prior={int(k):v for k,v in read(R3/'trajectory_scored_predictions.json')['after']['direction_shift'].items()}
    passages=defaultdict(list)
    for r in rows:
        if r['id'] in records:
            passages[r['video'],r['track']].append(r)
    speeds={key:speed(pair,[prior.get(r['id']) for r in pair]) for key,pair in passages.items()
            if len(pair)==2 and pair[0]['line']!=pair[1]['line']}
    keys=[k for k in sorted(prior) if ranked[k]]
    x=np.array([b1.descriptor(records[k],prior[k],ranked[k],speeds.get((records[k]['video'],records[k]['track']))) for k in keys])
    y=np.array([records[k]['human_frame']-prior[k]['frame'] for k in keys])
    center=x.mean(axis=0)
    scale=np.maximum(x.std(axis=0),.03)
    offset=y.mean()
    matrix=(x-center)/scale
    alpha=10.
    weights=np.linalg.solve(matrix.T@matrix+alpha*np.eye(matrix.shape[1]),matrix.T@(y-offset))
    assert len(weights)==42
    np.savez(HERE/'linear_models.npz',classifier=classifier,strip=strip_weights,
             center=center,scale=scale,offset=offset,weights=weights)
    print(f'Exported development-only models: {len(classifier)} crop, {len(strip_weights)} strip, {len(weights)} ridge coefficients')


if __name__=='__main__':
    main()
