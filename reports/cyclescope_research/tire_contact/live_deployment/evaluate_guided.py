"""Video-grouped development replay of guided recovery. No manual input at inference."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

import recover
from cyclescope.service import atomic_speed, gate_speed, invalid_marks, live_speed, speed_method_results, speed_methods, video_cache
from dev_guard import check, load
from b1_models import load_pixels
from evaluate_experiment import features, fit_classifier
from score_b0b import strip_features
from frozen_supplement import upgrade

HERE=Path(__file__).resolve().parent
R3=HERE.parent/'round3'


def read(p):
    return json.loads(p.read_text())


def train(fold,records):
    def fit(samples,matrix):
        indexes=[i for i,s in enumerate(samples) if s['mark'] in records and records[s['mark']]['fold']!=fold]
        offsets=np.array([samples[i]['frame']-records[samples[i]['mark']]['human_frame'] for i in indexes])
        valid=abs(offsets)>2
        return fit_classifier(matrix[np.asarray(indexes)[valid]],(offsets[valid]>0).astype(float),penalty)
    penalty=read(HERE.parent/'round2/frozen_round2_policy.json')['classifier_l2']
    (samples,images,masks),_,_=load_pixels(records)
    logistic=fit(samples,features(images,masks))
    samples=[];matrices=[]
    for shard in range(3):
        prefix=R3/'gpu'/f'part_{shard}'
        samples.extend(read(prefix.with_suffix('.json'))['samples'])
        with np.load(prefix.with_suffix('.npz')) as data:
            matrices.append(strip_features(data['images']))
    return {'classifier':logistic,'strip':fit(samples,np.concatenate(matrices))}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fold',type=int,choices=range(3))
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    allow,raw=load()
    records={r['id']:r for r in raw if r['line'] is not None and not r['duplicate_line']}
    pairs={(row['video'],row['track']):row for row in speed_method_results.development_pairs()
           if allow[row['video']]['fold']==args.fold and not invalid_marks.reference_exposure(row['video'],{'id':row['track']})}
    groups=defaultdict(list)
    for r in records.values():
        if (r['video'],r['track']) in pairs:
            groups[r['video']].append(r)
    weights=train(args.fold,records)
    pose=recover.original.YOLO(str(HERE.parent/'pose_runs'/f'fold_{args.fold}'/'weights/best.pt'))
    design=read(recover.original.DESIGN)
    supplement=design['support_upgrade']
    detector=recover.original.RTDETR(str(recover.original.ROOT/supplement['checkpoint']))
    scope=read(HERE.parent/'speed_review_checkpoint/development_website_predictions.json')['videos']
    track_results=read(HERE/'track_based_development.json')['videos']
    recorded=atomic_speed.recorded()
    output=[]
    for vid,refs in groups.items():
        check(vid,allow)
        folder=speed_methods.ROOT/'cyclescope/data/jobs'/vid
        state=read(folder/'state.json')
        meta=state['meta']
        gate=gate_speed.config(speed_methods.ROOT,state)
        tracks={t['id']:t for t in state['tracks']}
        try:
            media=video_cache.ensure(folder,state)
        except (OSError,ValueError,RuntimeError) as exc:
            for tid in sorted({r['track'] for r in refs}):
                output.append(dict(video=vid,track=tid,error=str(exc)))
            continue
        for tid in sorted({r['track'] for r in refs}):
            if tid not in tracks:
                output.append(dict(video=vid,track=tid,error='Saved track unavailable'))
                continue
            saved=scope.get(vid,{}).get(str(tid),{})
            methods={**recorded.get((vid,str(tid)),{}),
                'original_box':saved.get('original_box',{}),'direction_shift':saved.get('frozen',{}),
                'track_based':track_results.get(vid,{}).get(str(tid),{}).get('crossings',{})}
            times=speed_methods.playback_pts(meta,folder)
            peers=[t for t in state['tracks'] if not t.get('deleted') and not t.get('suppressed')]
            upgraded,recovered_boxes=upgrade([tracks[tid]],{str(tid):methods['direction_shift']},
                gate['lines'],meta,times,media,detector,'cpu',supplement,reference_tracks=peers,
                return_boxes=True)
            recovery_methods={**methods,'direction_shift':dict(methods['direction_shift'])}
            recovered_direction={str(line):hit for line,hit in upgraded.get(str(tid),{}).items()
                                 if str(line) not in recovery_methods['direction_shift']}
            recovery_methods['direction_shift'].update(recovered_direction)
            task=dict(id=vid,track=tracks[tid],gate=gate,video=str(media),meta=meta,site=refs[0]['site'],
                      times=times,methods=recovery_methods,targets=['logistic','line_strip','pose'],
                      recovered_boxes=recovered_boxes.get(str(tid),{}))
            recovered=recover.recover(task,weights=weights,pose_model=pose)
            if recovered_direction:
                recovered.setdefault('direction_shift',{}).update(recovered_direction)
            output.append(dict(video=vid,track=tid,recovered=recovered,
                marks={str(r['line']+1):r['human_frame'] for r in refs if r['track']==tid},
                reference=pairs[vid,tid]['reference'],original=pairs[vid,tid]['methods'],
                distance=gate.get('distance_feet'),fps=meta['fps'],site=refs[0]['site'],before=methods))
            args.output.write_text(json.dumps(output))
        print(args.fold,vid,len(output),flush=True)
    args.output.write_text(json.dumps(output))


if __name__=='__main__':
    main()
