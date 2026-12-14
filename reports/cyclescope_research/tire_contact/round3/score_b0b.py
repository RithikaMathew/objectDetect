"""Score original and recovered crops on the same video-grouped development folds."""
import csv
import json
import sys

import numpy as np

from dev_guard import HERE,load,log
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
import evaluate_experiment as ev
from gate_a import metrics
from scipy.special import expit

SEED=20261204
REPLICATES=12


def read(name):
    return json.loads((HERE/name).read_text())


def mapped(name,field=None):
    doc=read(name)
    return {int(k):v for k,v in (doc[field] if field else doc).items()}


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def strip_features(images):
    masks=np.broadcast_to(np.linspace(0,255,64,dtype='uint8'),(len(images),64,64))
    return ev.features(images,masks)


def lenses(samples,records):
    masks=[]
    for s in samples:
        r=records[s['mark']]
        x0,y0,x1,y1=s['rect']
        a,b=np.array(r['line_geometry'])
        u=b-a
        x=np.linspace(x0,x1,64,endpoint=False)
        y=np.linspace(y0,y1,64,endpoint=False)
        d=r['polarity']*(u[0]*(y[:,None]-a[1])-u[1]*(x[None,:]-a[0]))/np.linalg.norm(u)
        masks.append(np.clip(128+d*5,0,255).astype('uint8'))
    return masks


def oof(records,samples,x,extra,extra_features,l2):
    videos=np.array([records[s['mark']]['video'] for s in samples])
    folds=np.array([records[s['mark']]['fold'] for s in samples])
    new_folds=np.array([records[s['mark']]['fold'] for s in extra])
    offset=np.array([s['frame']-records[s['mark']]['human_frame'] for s in samples])
    labels=(offset>0).astype(float)
    rng=np.random.default_rng(SEED)
    direct,add={},{}
    bagged=[{} for _ in range(REPLICATES)]
    for fold in range(3):
        fit=(folds!=fold)&(abs(offset)>2)
        check=folds==fold
        target=new_folds==fold
        val=[s for s,ok in zip(samples,check) if ok]
        val_new=[s for s,ok in zip(extra,target) if ok]
        w=ev.fit_classifier(x[fit],labels[fit],l2)
        direct.update(ev.classifier_predictions(val,expit(x[check]@w)))
        if val_new:
            add.update(ev.classifier_predictions(val_new,expit(extra_features[target]@w)))
        groups=[np.flatnonzero(fit&(videos==v)) for v in sorted(set(videos[fit]))]
        for repeat in bagged:
            bootstrap=np.concatenate([groups[i] for i in rng.integers(len(groups),size=len(groups))])
            w=ev.fit_classifier(x[bootstrap],labels[bootstrap],l2)
            repeat.update(ev.classifier_predictions(val,expit(x[check]@w)))
            if val_new:
                repeat.update(ev.classifier_predictions(val_new,expit(extra_features[target]@w)))
    return direct,add,bagged


def variability(rows,runs):
    maes=[]; counts=[]
    for predictions in runs:
        errors=[abs(predictions[r['id']]['frame']-r['human_frame']) for r in rows if r['id'] in predictions]
        if errors:
            maes.append(float(np.mean(errors)))
            counts.append(len(errors))
    return dict(replicates=len(maes),mae_range=[min(maes),max(maes)] if maes else None,
                mae_sd=float(np.std(maes,ddof=1)) if len(maes)>1 else None,
                predictions_range=[min(counts),max(counts)] if counts else None)


def main():
    allowed,rows=load()
    records={r['id']:r for r in rows if r['line'] is not None and not r['duplicate_line']}
    eligible=list(records.values())
    original=read('crop_samples.json')
    features_input=HERE/'original_dev_pixels.npz'
    more_samples,more_images,more_masks,more_strips,more_strip_images,new_pose=[],[],[],[],[],{}
    strips,strip_images=[],[]
    inputs=[features_input,HERE/'crop_samples.json',HERE/'trajectory_shift.json',HERE/'original_pose_oof.json']
    for shard in range(3):
        for root,stem in [(HERE,f'pixels_{shard}'),(HERE/'gpu',f'part_{shard}')]:
            p=root/(stem+'.json')
            npz=root/(stem+'.npz')
            inputs.extend([p,npz])
            d=json.loads(p.read_text())
            if not all(s['mark'] in records and records[s['mark']]['video'] in allowed for s in d['samples']):
                raise PermissionError('Crop outside allowed development records')
            with np.load(npz) as n:
                if root==HERE:
                    if not all(s['mark'] in records for s in d['strip']) or not all(int(k) in records for k in d['pose']):
                        raise PermissionError('Trajectory output outside development records')
                    more_samples.extend(d['samples'])
                    more_images.extend(n['images'])
                    more_masks.extend(n['masks'])
                    more_strips.extend(d['strip'])
                    more_strip_images.extend(n['strip'])
                    new_pose.update({int(k):v for k,v in d['pose'].items()})
                else:
                    strips.extend(d['samples'])
                    strip_images.extend(n['images'])
    if not all(s['mark'] in records for s in original):
        raise PermissionError('Original crop outside development records')
    log('B0b_score',dict(seed=SEED,training_video_resamples=REPLICATES,pose='frozen fold checkpoints'),inputs)
    l2=json.loads((HERE.parent/'round2/frozen_round2_policy.json').read_text())['classifier_l2']
    with np.load(features_input) as n:
        x=ev.features(n['images'],lenses(original,records))
    new_x=ev.features(more_images,more_masks)
    c0,c1,cvar=oof(records,original,x,more_samples,new_x,l2)
    l0,l1,lvar=oof(records,strips,strip_features(strip_images),more_strips,strip_features(more_strip_images),l2)
    support={s['mark'] for s in original}
    shift0={int(k):v for k,v in read('baseline_predictions.json')['direction_shift'].items()}
    base_pose=mapped('original_pose_oof.json','predictions')
    fitted=mapped('trajectory_shift.json')
    # An operational proposal needs original or projected box support even for the line strip.
    supported_after=support|set(fitted)
    before={'direction_shift':shift0,'classifier_a':c0,'pose_b':base_pose,'line_strip':l0}
    after={'direction_shift':shift0|fitted,'classifier_a':c0|c1,'pose_b':base_pose|new_pose,'line_strip':l0|l1}
    before={k:{i:v for i,v in values.items() if i in support} for k,values in before.items()}
    after={k:{i:v for i,v in values.items() if i in supported_after} for k,values in after.items()}
    missing=[r for r in eligible if r['id'] not in support]
    common=[r for r in eligible if all(r['id'] in p for p in after.values())]
    both=[r for r in eligible if all(r['id'] in p for p in before.values()) and all(r['id'] in p for p in after.values())]
    result=dict(before={k:metrics(eligible,v) for k,v in before.items()},after={k:metrics(eligible,v) for k,v in after.items()},
                missing={k:metrics(missing,v) for k,v in after.items()},
                common={k:metrics(common,v) for k,v in after.items()} if common else {},
                paired_common={**{k+'_before':metrics(both,v) for k,v in before.items()},
                               **{k+'_after':metrics(both,v) for k,v in after.items()}} if both else {},
                original_union=len(set().union(*(set(p) for p in before.values()))),
                post_union=len(set().union(*(set(p) for p in after.values()))),
                learned_resampling=dict(classifier_a=variability(eligible,cvar),
                    line_strip=variability(eligible,[{k:v for k,v in p.items() if k in supported_after} for p in lvar])))
    save('trajectory_comparison.json',result)
    save('trajectory_scored_predictions.json',dict(before=before,after=after))
    print('Union coverage',result['original_union'],result['post_union'])


if __name__=='__main__':
    main()
