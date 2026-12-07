"""Prepared entry point for the single authorized final evaluation.

Inference obtains the video IDs from the frozen split and predicts both physical
lines for all retained tracks before opening the independent scoring annotations.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parents[0]),str(ROOT/'b2'),str(ROOT.parents[0]/'round2')]
from candidate_model import predict_track,accepted_pair
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed,timing
from evaluate_experiment import speed
from gate_a import metrics


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def boot(rows,stat):
    grouped=defaultdict(list)
    for row in rows:
        grouped[row['video']].append(row)
    videos=list(grouped.values())
    if not videos:
        return None
    rng=np.random.default_rng(20261204)
    values=[stat([row for i in draw for row in videos[i]])
            for draw in rng.integers(len(videos),size=(2000,len(videos)))]
    return np.quantile(values,[.025,.975]).tolist()


def crossing_details(rows,predictions):
    errors=[dict(video=r['video'],error=predictions[r['id']]['frame']-r['human_frame'])
            for r in rows if r['id'] in predictions]
    stats=metrics(rows,predictions)
    if errors:
        for label,fn in [('bias',lambda x:np.mean(x)),('medae',lambda x:np.median(abs(np.array(x)))),
                         ('within_1',lambda x:np.mean(abs(np.array(x))<=1)),
                         ('within_2',lambda x:np.mean(abs(np.array(x))<=2)),
                         ('within_3',lambda x:np.mean(abs(np.array(x))<=3))]:
            stats['frames'][label+'_video_ci']=boot(errors,lambda q:float(fn([s['error'] for s in q])))
    return stats


def speed_summary(pairs,field):
    if not pairs:
        return None
    out={'n':len(pairs)}
    for name,fn in [('mean',np.mean),('median',np.median),('p85',lambda x:np.quantile(x,.85))]:
        out[name]=dict(value=float(fn([p[field] for p in pairs])),
                       video_ci=boot(pairs,lambda rr:float(fn([p[field] for p in rr]))))
    return out


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--annotations',type=Path,required=True,help='Separately authorized held-out scoring labels.')
    parser.add_argument('--run-final-evaluation',action='store_true',required=True)
    parser.add_argument('--playback-directory',type=Path,help='Optional directory containing <video-id>/video.mp4')
    parser.add_argument('--detector-device',default='0')
    args=parser.parse_args()
    design=read(ROOT/'b2/final_evaluation_design.json')
    for file,expected in design['hashes'].items():
        if digest(REPO/file)!=expected:
            raise ValueError(f'Frozen artifact changed: {file}')
    configuration=read(HERE/'frozen_direction_shift.json')
    if design['settings']!=configuration:
        raise ValueError('Inference settings differ from the frozen design')
    supplement=design.get('support_upgrade')
    detector=None
    if supplement:
        sys.path.insert(0,str(ROOT/'support'))
        from frozen_supplement import upgrade
        from ultralytics import RTDETR
        detector=RTDETR(str(REPO/supplement['checkpoint']))
    manifest=ROOT.parent/'split_manifest.json'
    if digest(manifest)!=design['split_sha256']:
        raise ValueError('Frozen split changed')
    selected={r['video_id'] for r in read(manifest)['videos'] if r['split']=='test'}
    playback_by_video={}
    if supplement:
        for video in selected:
            path=JOBS/video/'video.mp4'
            if not path.is_file() and args.playback_directory is not None:
                path=args.playback_directory/video/'video.mp4'
            if not path.is_file():
                raise FileNotFoundError(f'Prepare the original playback clip for {video} before scoring')
            playback_by_video[video]=path
    started=HERE/'final_holdout_started.json'
    with started.open('x') as lock:
        json.dump(dict(model=configuration['model'],frozen_design=design['split_sha256']),lock)
    independent={}
    for video in sorted(selected):
        folder=JOBS/video
        state=read(folder/'state.json')
        cfg=gate_speed.config(REPO,state)
        if not cfg or not cfg.get('lines'):
            continue
        times,_=timing(state['meta'],folder,True)
        active_tracks=[t for t in state['tracks'] if not t.get('deleted') and not t.get('suppressed')]
        cyclists=[t for t in active_tracks if t.get('cls')=='cyclist']
        independent[video]={str(t['id']):predict_track(t,cfg['lines'],state['meta'],times,configuration)
                            for t in cyclists}
        if supplement and cyclists:
            independent[video]=upgrade(cyclists,independent[video],cfg['lines'],state['meta'],times,playback_by_video[video],
                                       detector,args.detector_device,supplement,reference_tracks=active_tracks)
    encode(HERE/'final_independent_predictions.json',independent)
    rows=[r for r in read(args.annotations) if r['line'] is not None and not r['duplicate_line']]
    if not rows or any(r.get('split')!='test' or r['video'] not in selected for r in rows):
        raise PermissionError('Annotations must belong to the held-out videos')
    crossing={}
    groups=defaultdict(list)
    for r in rows:
        physical=r.get('physical_line_id',r['line']+1)
        match=independent.get(r['video'],{}).get(str(r['track']),{}).get(physical)
        groups[r['video'],r['track']].append(r)
        if match is not None:
            crossing[r['id']]=match
    pairs=[]
    review=Counter()
    for (video,track),g in groups.items():
        if len(g)!=2 or g[0]['line']==g[1]['line']:
            continue
        ref=speed(g,[dict(frame=r['human_frame'],pts=r['human_pts']) for r in g])
        if ref is None:
            continue
        proposals=[crossing.get(r['id']) for r in g]
        auto=speed(g,proposals)
        approved=auto is not None and accepted_pair(proposals)
        reasons={p.get('review_reason') if p else 'no_proposal' for p in proposals}
        for reason in reasons-{None}:
            review[reason]+=1
        pairs.append(dict(video=video,track=track,site=g[0]['site'],human=ref,automatic=auto,
                          accepted=approved,correct=approved and abs(auto-ref)<=configuration['speed_tolerance_mph'],
                          abs_speed_error=abs(auto-ref) if auto is not None else None))
    accepted=[r for r in pairs if r['accepted']]
    paired=[r for r in pairs if r['automatic'] is not None]
    def pair_count(data):
        a=[r for r in data if r['accepted']]
        precision=float(np.mean([r['correct'] for r in a])) if a else None
        return dict(eligible=len(data),accepted=len(a),correct=sum(r['correct'] for r in a),
                    coverage=len(a)/len(data) if data else None,precision=precision,
                    precision_ci=boot(a,lambda rr:float(np.mean([r['correct'] for r in rr]))) if a else None)
    out=dict(crossing=crossing_details(rows,crossing),speed_policy=pair_count(pairs),review_reasons=review,
             by_site={s:pair_count([r for r in pairs if r['site']==s]) for s in sorted({r['site'] for r in pairs})},
             by_line={str(i+1):crossing_details([r for r in rows if r['line']==i],crossing) for i in (0,1)},
             verified_detection=crossing_details([r for r in rows if crossing.get(r['id'],{}).get('edge_clearance_px') is not None],crossing),
             edge_under_48=crossing_details([r for r in rows if crossing.get(r['id'],{}).get('review_reason')=='edge_under_48px'],crossing),
             human_full=speed_summary(pairs,'human'),
             paired={k:speed_summary(paired,k) for k in ('human','automatic')},
             accepted={k:speed_summary(accepted,k) for k in ('human','automatic')})
    if accepted:
        out['accepted_speed_agreement']={col:dict(value=float(np.mean([fn(r) for r in accepted])),
              video_ci=boot(accepted,lambda a:float(np.mean([fn(r) for r in a]))))
            for col,fn in [('mae',lambda r:r['abs_speed_error']),('bias',lambda r:r['automatic']-r['human'])]}
    encode(HERE/'final_holdout_results.json',out)


if __name__=='__main__':
    main()
