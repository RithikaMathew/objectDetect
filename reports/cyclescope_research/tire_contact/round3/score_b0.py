"""Compare a box-free line-strip classifier to development geometric baselines."""
import csv
import json
from collections import Counter
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from dev_guard import HERE,load,log

sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
import evaluate_experiment as ev
from gate_a import metrics


SEEDS=(20261204,20261205,20261206)


def train(x,y,l2,seed):
    weight=np.where(y==1,.5/y.sum(),.5/(len(y)-y.sum()))
    def loss(w):
        z=x@w
        gradient=x.T@(weight*(expit(z)-y))
        gradient[:-1]+=l2*w[:-1]
        return np.dot(weight,np.logaddexp(0,z)-y*z)+.5*l2*np.dot(w[:-1],w[:-1]),gradient
    initial=np.random.default_rng(seed).normal(0,.01,x.shape[1])
    fit=minimize(loss,initial,jac=True,method='L-BFGS-B',options={'maxiter':150})
    return fit.x


def read(path):
    return json.loads(path.read_text())


def save(name,data):
    (HERE/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def main():
    allowed,marks=load()
    records={r['id']:r for r in marks}
    eligible=[r for r in marks if r['line'] is not None and not r['duplicate_line']]
    eligible_ids={r['id'] for r in eligible}
    missing={int(r['mark']) for r in csv.DictReader((HERE/'missing_crops.csv').open())}
    gpu=HERE/'gpu'
    inputs=[HERE/'physical_marks.json',HERE/'baseline_predictions.json']
    samples,images,detector,media=[],[],[],[]
    for shard in range(3):
        manifest=gpu/f'part_{shard}.json'
        pixels=gpu/f'part_{shard}.npz'
        inputs.extend([manifest,pixels])
        data=read(manifest)
        if any(records[s['mark']]['video'] not in allowed or s['mark'] not in eligible_ids for s in data['samples']):
            raise PermissionError('Crop outside development allowlist')
        if any(records[s['mark']]['video'] not in allowed or s['mark'] not in missing for s in data['rescue']):
            raise PermissionError('Recovery request outside development allowlist')
        if any(s['video'] not in allowed for s in data['media']):
            raise PermissionError('Media outside development allowlist')
        media.extend(data['media'])
        detector.extend(data['rescue'])
        with np.load(pixels) as content:
            images.extend(content['images'])
        samples.extend(data['samples'])
    frozen=HERE.parent/'round2/frozen_round2_policy.json'
    l2=read(frozen)['classifier_l2']
    log('B0_strip_models',dict(seeds=SEEDS,folds=3,l2=l2,ignore_frames=2),[frozen,*inputs])
    assert len(images)==len(samples)
    assert len({(s['mark'],s['frame']) for s in samples})==len(samples)
    masks=np.broadcast_to(np.linspace(0,255,64,dtype='uint8'),(len(images),64,64))
    x=ev.features(images,masks)
    f=np.array([records[s['mark']]['fold'] for s in samples])
    delta=np.array([s['frame']-records[s['mark']]['human_frame'] for s in samples])
    labels=(delta>0).astype(float)
    base={name:{int(k):v for k,v in values.items()} for name,values in read(inputs[1]).items()}
    results={}
    for seed in SEEDS:
        prediction={}
        for fold in range(3):
            trainable=(f!=fold)&(abs(delta)>2)
            validate=f==fold
            w=train(x[trainable],labels[trainable],l2,seed)
            prediction.update(ev.classifier_predictions([s for s,yes in zip(samples,validate) if yes],expit(x[validate]@w)))
        models={**base,'line_strip':prediction}
        common=[r for r in eligible if all(ev.usable(p.get(r['id'])) for p in models.values())]
        results[str(seed)]={'common_marks':len(common),'all':{k:metrics(eligible,v) for k,v in models.items()},
             'common':{k:metrics(common,v) for k,v in models.items()} if common else {},
             'missing_box_crop_subset':metrics([r for r in eligible if r['id'] in missing],prediction)}
    recovered={s['mark'] for s in samples}
    statuses=Counter(s['status'] for s in detector)
    save('detector_recovery.json',detector)
    save('strip_results.json',dict(eligible=len(eligible),strip_windows=len(recovered),strip_samples=len(samples),
              missing_windows=len(recovered&missing),seeds=SEEDS,results=results,detector=statuses,
              media_failures=[s['video'] for s in media if not s['playback_verified']]))
    print('Crop windows',len(recovered),'missing-window rescues',len(recovered&missing),statuses)


if __name__=='__main__':
    main()
