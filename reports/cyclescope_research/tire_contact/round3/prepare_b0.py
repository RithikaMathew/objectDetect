"""Audit missing crops and prepare development-only experiments."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

import numpy as np

from dev_guard import HERE,check,load,log
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
from extract_ground_truth import JOBS,ROOT,gate_speed,box_index,direction,frame_pts,historical_marks,timing,write_csv
from gate_a import metrics,crossing
from prepare_experiment import CFG,box_at,signed


def save(name,data):
    (HERE/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def run():
    allowed,rows=load()
    p=HERE/'crop_samples.json'
    data=json.loads(p.read_text())
    ids={r['id'] for r in rows}
    if not all(s['mark'] in ids for s in data):
        raise PermissionError('Crop outside development allowlist')
    covered={s['mark'] for s in data}
    params_file=HERE.parent/'round2/development_baselines.json'
    params=json.loads(params_file.read_text())['parameters']
    log('prepare_B0',dict(seed=CFG['seed'],strip_half_width_px=40,half_window_frames=24),
        [p,HERE/'physical_marks.json',params_file])
    groups=defaultdict(list)
    for row in rows:
        groups[row['video']].append(row)
    missing,contexts,work,speeds=[],{},[],{}
    base={'box':{},'direction_shift':{}}
    for video,group in groups.items():
        check(video,allowed)
        saved=allowed[video]
        folder=JOBS/video
        state=json.loads((folder/'state.json').read_text())
        meta=state['meta']
        lines=gate_speed.config(ROOT,state)['lines']
        tracks={t['id']:t for t in state['tracks']}
        old=historical_marks(state)
        times,_=timing(meta,folder,True)
        operations={'video':video,'remote':saved['remote_playback'],'local':str(folder/'video.mp4'),
                    'frames':meta['frames'],'fps':meta['fps'],'size':[meta['width'],meta['height']],
                    'site':saved['site'],'fold':saved['fold'],'recover':[],'strips':[]}
        by_track=defaultdict(list)
        for r in group:
            by_track[r['track']].append(r)
        for track,pair in by_track.items():
            pts=[r['human_pts'] for r in pair]
            if len(pair)==2 and len({r['line'] for r in pair})==2 and all(t is not None for t in pts) and pts[0]!=pts[1]:
                speeds[video,track]=pair[0]['distance_ft']*3600/(5280*abs(pts[0]-pts[1]))
        for r in group:
            key=r['id']
            track=tracks[r['track']]
            boxes=box_index(track)
            frames=sorted(boxes)
            frame=r['human_frame']
            hist_key=f'{r["stored_line"]}_crossing'
            old_id=any(tid!=r['track'] and tid in track.get('merged_member_ids',[]) and
                       any(k==hist_key and mark.get('frame')==frame and mark.get('point')==r['point']
                           for k,mark,_ in events.values()) for tid,events in old.items())
            _,box_status=box_at(boxes,frame,operations['size'])
            outcome='covered'
            if key not in covered:
                if old_id:
                    outcome='old_track_id'
                elif not track.get('boxes') and track.get('keys'):
                    outcome='manual_keyframes_only'
                elif box_status=='long_gap':
                    outcome='track_gap'
                elif box_status in ('unsupported','invalid_estimate'):
                    outcome='box_unsupported_near_click'
                elif r['duplicate_line']:
                    outcome='other_duplicate_same_line'
                elif 'anchor' not in r:
                    outcome='other_no_crossing_anchor'
                else:
                    outcome='decode_or_other_crop_failure'
            end=abs(frame-min(frames,key=lambda f:abs(f-frame))) if frames else None
            item=dict(mark=key,video=video,site=r['site'],track=r['track'],fold=r['fold'],reason=outcome,
                      old_track_id=old_id,box_status=box_status,nearest_box_frames=end,
                      saved_boxes=len(track.get('boxes',[])),manual_keys=len(track.get('keys',{})),
                      direction=direction(boxes,None),category=r['category'],
                      rider_speed=speeds.get((video,r['track'])))
            contexts[key]=item
            if outcome!='covered':
                missing.append(item)
                operations['recover'].append(dict(mark=key,frame=frame,point=r['point'],
                                    line=lines[r['previous_geometry_line']] if r['previous_geometry_line'] is not None else None,old_box_status=box_status))
            if r['line'] is None or r['duplicate_line']:
                continue
            line=lines[r['previous_geometry_line']]
            pose=r['predictions'].get('box',{})
            if pose.get('frame') is not None:
                base['box'][key]=pose
            anchor=r.get('anchor')
            polarity=r.get('polarity')
            if len(frames)>=2:
                points=np.array([((boxes[f][0]+boxes[f][2])/2,boxes[f][3]) for f in frames])
                edge=max(1,min(8,len(frames)//3))
                move=np.median(points[-edge:],axis=0)-np.median(points[:edge],axis=0)
                length=np.linalg.norm(move)
                vector=move/length if length else np.zeros(2)
                widths=np.array([boxes[f][2]-boxes[f][0] for f in frames])
                variant=crossing((frames,points,widths,vector,times),line,params[str(r['fold'])]['box_width_fraction'])
                if variant:
                    base['direction_shift'][key]=variant
                if anchor is None:
                    # Candidate timing and direction use track evidence, independent of the click frame.
                    distances=np.array([signed(point,line) for point in points])
                    delta=np.median(distances[-edge:])-np.median(distances[:edge])
                    if abs(delta)>=3 and min(abs(distances))<=80:
                        anchor=frames[int(np.argmin(abs(distances)))]
                        polarity=1 if delta>0 else -1
            if anchor is not None and polarity is not None:
                slots=[(f,frame_pts(f,times)) for f in range(max(0,anchor-24),min(meta['frames'],anchor+25))]
                operations['strips'].append(dict(mark=key,line=line,polarity=polarity,frames=slots))
        work.append(operations)
    records=[r for r in rows if r['line'] is not None and not r['duplicate_line']]
    bias={}
    for name,subset in [('with_crops',[r for r in records if r['id'] in covered]),
                        ('without_crops',[r for r in records if r['id'] not in covered])]:
        ns=[contexts[r['id']] for r in subset]
        ss=[x['rider_speed'] for x in ns if x['rider_speed'] is not None]
        bias[name]=dict(n=len(ns),site=Counter(item['site'] for item in ns),direction=Counter(item['direction'] for item in ns),
                        category=Counter(item['category'] for item in ns),speed_n=len(ss),
                        speed_mean=float(np.mean(ss)) if ss else None,speed_median=float(np.median(ss)) if ss else None,
                        metrics={method:metrics(subset,pred) for method,pred in base.items()})
    write_csv(HERE/'missing_crops.csv',missing)
    save('development_requests.json',work)
    save('development_allowlist.json',{r['video']:r['fold'] for r in work})
    save('selection_bias.json',bias)
    save('baseline_predictions.json',base)


if __name__=='__main__':
    run()
