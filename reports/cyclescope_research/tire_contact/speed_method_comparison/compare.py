"""Compare fixed combination rules using saved out-of-fold development predictions."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TIRE = HERE.parent
R3 = TIRE/'round3'
sys.path[:0] = [str(ROOT),str(TIRE),str(R3),str(R3/'gate_c')]
from cyclescope.service import gate_speed
from dev_guard import load
from evaluate_experiment import frame_summary
from extract_ground_truth import frame_pts, timing
from trajectory_b0b import observed, support
from candidate_model import physical_lines


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numeric(predictions):
    return {int(k):v for k,v in predictions.items() if v.get('frame') is not None}


def project(point, line):
    a,b=np.array(line)
    d=b-a
    return a+d*((point-a)@d)/(d@d)


def clock_pair(points, distance, fps, basis):
    if len(points)!=2:
        return None
    elapsed=abs(points[1]['pts']-points[0]['pts']) if basis=='playback PTS' else abs(points[1]['frame']-points[0]['frame'])/fps
    return distance*3600/(5280*elapsed) if elapsed>1/fps else None


def check_support(trace, frame, line, size, rules):
    fs,xy=trace
    if len(fs)==0:
        return 'Missing verified detector boxes',None
    ix=int(np.argmin(abs(fs-frame)))
    point=project(xy[ix,:2],line)
    clearance=min(*point,*(np.asarray(size)-point))
    side,gap=support(fs,frame)
    if abs(fs[ix]-frame)>rules['max_nearby_detection_distance_frames']:
        reason='No verified detector box within two frames of the estimate'
    elif clearance<rules['min_edge_clearance_px']:
        reason='Estimated crossing is near the image edge'
    elif side!='both' or gap>rules['max_track_gap_frames']:
        reason='Insufficient bracketing detector support or track gap too large'
    else:
        reason=None
    return reason,point.tolist()


def main():
    plan=read(HERE/'design.json')
    allow,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    by_id={r['id']:r for r in rows}
    assert len(rows)==251
    saved=read(R3/'b1_predictions.json')
    base={k:numeric(saved[k]) for k in ('direction_shift','classifier_a','pose_b','line_strip','hybrid')}
    cnn={}
    cnn_files=[]
    for path in sorted((R3/'cnn/outputs').glob('*.json')):
        record=read(path)
        unit=record['unit']
        if (unit['size'],unit['fraction'],unit['seed'])!=(128,1.0,plan['cnn_seed']):
            continue
        val=numeric(record['val'])
        assert not cnn.keys() & val.keys()
        assert all(by_id[k]['fold']==unit['fold'] and by_id[k]['video'] not in unit['train'] for k in val)
        cnn.update(val)
        cnn_files.append(path)
    assert len(cnn_files)==3
    base['resnet18_128']=cnn
    assert all(k in by_id for proposals in base.values() for k in proposals)
    baseline_path=TIRE/'speed_review_checkpoint/development_website_predictions.json'
    previous=read(baseline_path)['videos']
    fitted_direction=set(numeric(read(R3/'trajectory_shift.json')))
    hashes={'design':sha(HERE/'design.json'),'hybrid':sha(R3/'b1_predictions.json'),
            'base':sha(baseline_path),'cnn':{p.name:sha(p) for p in cnn_files}}
    model_names=['original_box','frozen','hybrid','routed','ensemble','median_no_strip','mean_with_strip','mean_no_strip',
                 'direction_shift','resnet18_128','classifier_a','pose_b','line_strip']
    website_ids={'hybrid','routed','ensemble'}
    timing_proposals=defaultdict(dict)
    website=defaultdict(dict)
    contexts={}
    riders=defaultdict(list)
    acceptance=defaultdict(dict)
    rules=plan['acceptance']
    for row in rows:
        k,vid,tid,slot=(row[key] for key in ('id','video','track','line'))
        assert vid in allow
        pair=(vid,tid)
        riders[pair].append(row)
        if vid not in contexts:
            folder=ROOT/'cyclescope/data/jobs'/vid
            state=read(folder/'state.json')
            meta=state['meta']
            gate=gate_speed.config(ROOT,state)
            times,_=timing(meta,folder,False)
            contexts[vid]=(meta,gate,times,{t['id']:t for t in state['tracks']})
        meta,gate,times,tracks=contexts[vid]
        track=tracks[tid]
        trace=observed(track)
        geometry=row.get('line_geometry') or gate['lines'][physical_lines(gate['lines'])[slot]]
        size=[meta['width'],meta['height']]
        predictions={name:items[k] for name,items in base.items() if k in items}
        prior=previous.get(vid,{}).get(str(tid),{})
        physical=str(slot+1)
        for method in ('original_box','frozen'):
            if physical in prior.get(method,{}):
                timing_proposals[method][k]=prior[method][physical]
        reason, point=(None,None)
        if 'direction_shift' in predictions and k not in fitted_direction:
            direction=predictions['direction_shift']
            reason,point=check_support(trace,direction['frame'],geometry,size,rules)
            if reason is None:
                predictions['routed']={**direction,'branch':'direction_shift'}
        if 'routed' not in predictions:
            for name in ('hybrid','resnet18_128','classifier_a','line_strip','direction_shift'):
                if name in predictions:
                    predictions['routed']={**predictions[name],'branch':name}
                    break
        peers=[predictions[n]['frame'] for n in plan['ensemble_members'] if n in predictions]
        checks=[]
        for name,aggregate,with_strip in [('ensemble',np.median,True),('median_no_strip',np.median,False),
                ('mean_with_strip',np.mean,True),('mean_no_strip',np.mean,False)]:
            votes=[predictions[n]['frame'] for n in plan['ensemble_members'] if n in predictions and (with_strip or n!='line_strip')]
            if len(votes)>=plan['ensemble_minimum_votes']:
                predictions[name]={'frame':float(aggregate(votes))}
                checks.append((name,votes))
        vote_sets=dict(checks)
        website_rider=website[vid].setdefault(str(tid),{})
        for name,p in predictions.items():
            frame=p['frame']
            pts=p.get('pts')
            if pts is None:
                pts=frame_pts(frame,times)
            reason,point=check_support(trace,frame,geometry,size,rules)
            votes=vote_sets.get(name,peers)
            if name in {'hybrid','routed','ensemble','median_no_strip','mean_with_strip','mean_no_strip'}:
                if name=='routed' and p.get('branch')=='direction_shift' and k in fitted_direction:
                    reason='Low-confidence fitted trajectory estimate'
                if not reason and (len(votes)<rules['min_peer_votes'] or max(votes)-min(votes)>rules['max_peer_spread_frames']):
                    reason='Constituent estimates lack agreement'
                acceptance[name][k]=reason is None
            hit={**p,'pts':pts,'point':point,'review_reason':reason}
            timing_proposals[name][k]=hit
            if name in website_ids:
                website_rider.setdefault(name,{})[physical]=hit
    scores=[]
    pairs=[]
    for (vid,tid),marks in riders.items():
        if len(marks)!=2 or marks[0]['line']==marks[1]['line']:
            continue
        fps,distance=marks[0]['fps'],marks[0]['distance_ft']
        reference=[{'frame':r['human_frame'],'pts':r['human_pts']} for r in marks]
        proposals={n:[timing_proposals[n].get(r['id']) for r in marks] for n in model_names}
        complete={n:h for n,h in proposals.items() if all(h)}
        clock='playback PTS' if all(x.get('pts') is not None for h in [reference,*complete.values()] for x in h) else 'saved FPS'
        ref=clock_pair(reference,distance,fps,clock)
        if ref is None:
            continue
        speed_map={}
        for name in model_names:
            mph=clock_pair(complete.get(name,[]),distance,fps,clock)
            accepted=(previous.get(vid,{}).get(str(tid),{}).get('accepted',False) if name=='frozen'
                      else all(acceptance[name].get(r['id'],False) for r in marks))
            speed_map[name]={'mph':mph,'accepted':bool(mph is not None and accepted)}
        pairs.append(dict(video=vid,track=tid,site=marks[0]['site'],reference=ref,clock=clock,methods=speed_map))
    assert len(pairs)==124
    common=set.intersection(*(set(timing_proposals[k]) for k in model_names))
    for name in model_names:
        predictions=timing_proposals[name]
        for scope,subset in [('all',rows),('common',[r for r in rows if r['id'] in common])]:
            score=frame_summary(subset,predictions)
            scores.append(dict(method=name,scope=scope,predicted=score['n'],eligible=len(subset),
                               mae=score.get('mae'),within_2=score.get('within_2')))
    crossing_rows=[dict(video=r['video'],track=r['track'], reference=r['human_frame'],
                        methods={n:timing_proposals[n][r['id']]['frame'] for n in model_names
                                 if r['id'] in timing_proposals[n]}) for r in rows]
    (HERE/'development_results.json').write_text(json.dumps(dict(hashes=hashes,crossings=scores,riders=pairs,
                      crossing_rows=crossing_rows),indent=2,allow_nan=False)+'\n')
    (HERE/'website_predictions.json').write_text(json.dumps(dict(hashes=hashes,videos=website),separators=(',',':'),allow_nan=False)+'\n')
    print('Development crossings:',len(rows),'common:',len(common),'reference riders:',len(pairs))


if __name__=='__main__':
    main()
