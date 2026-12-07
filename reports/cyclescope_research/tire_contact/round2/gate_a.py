"""Prepare frozen crop requests and run development-only geometric baselines."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import random
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from evaluate_experiment import frame_summary, objective, speed_rows, describe
from extract_ground_truth import JOBS, ROOT, box_index, frame_pts, timing, gate_speed
from prepare_experiment import CFG, box_at, signed, supported_crossing


def read(name):
    return json.loads((HERE.parent/name).read_text())


def save(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def metrics(rows, scores):
    pairs=speed_rows(rows,scores)
    error=[p['automatic']-p['human'] for p in pairs if p['automatic'] is not None]
    videos=sorted({r['video'] for r in rows})
    offsets=defaultdict(list)
    speeds=defaultdict(list)
    for r in rows:
        hit=scores.get(r['id'])
        if hit and hit['frame'] is not None:
            offsets[r['video']].append(hit['frame']-r['human_frame'])
    for p in pairs:
        if p['automatic'] is not None:
            speeds[p['video']].append(p['automatic']-p['human'])
    rng=np.random.default_rng(CFG['seed'])
    draws=[]
    for boot in rng.integers(len(videos),size=(CFG['bootstrap_iterations'],len(videos))):
        errors=[e for index in boot for e in offsets[videos[index]]]
        velocity=[e for index in boot for e in speeds[videos[index]]]
        draws.append((np.mean(np.abs(errors)) if errors else np.nan,np.mean(np.abs(velocity)) if velocity else np.nan))
    def interval(i):
        values=np.asarray(draws)[:,i]
        return np.nanquantile(values,[.025,.975]).tolist() if np.isfinite(values).any() else None
    return dict(frames=frame_summary(rows,scores),speed=describe(error,(1,2)),
                frame_mae_ci=interval(0),speed_mae_ci=interval(1))


def crossing(trace, line, fraction=0):
    frames, points, extent, direction, times=trace
    x,y=np.asarray(points).T
    a,b=np.asarray(line)
    u=b-a
    zero=(u[0]*(y-a[1])-u[1]*(x-a[0]))/np.linalg.norm(u)
    window=max(1,min(8,len(zero)//3))
    change=np.median(zero[-window:])-np.median(zero[:window])
    if abs(change)<3:
        return None
    delta=(u[0]*direction[1]-u[1]*direction[0])/np.linalg.norm(u)
    frame,gap=supported_crossing(frames,zero+delta*extent*fraction,1 if change>0 else -1)
    if frame is None:
        return None
    return dict(frame=frame,pts=frame_pts(frame,times),score=1/gap)


def run():
    rows=read('experiment_marks.json')
    split={r['video_id']:r for r in read('split_manifest.json')['videos']}
    rng=random.Random(CFG['seed'])
    changed=[r for r in rows if r['line']!=r['stored_line']]
    stable=[r for r in rows if r['line']==r['stored_line']]
    controls=rng.sample(stable,20)
    alignment=[]
    for site in sorted({r['site'] for r in rows}):
        eligible=[r for r in rows if r['site']==site and r['split']=='development']
        alignment.extend(rng.sample(eligible, 6 if len(alignment)==0 else 7))
    audited={r['id'] for r in changed+controls+alignment}
    save('audit_selection.json',dict(changed=[r['id'] for r in changed],
                                     controls=[r['id'] for r in controls],alignment=[r['id'] for r in alignment]))
    videos=defaultdict(list)
    for row in rows:
        assert (row['split'],row['fold'])==(split[row['video']]['split'],split[row['video']]['fold'])
        videos[row['video']].append(row)
    manifests={'local':[],'remote':[]}
    traces, lines, clusters={}, {}, []
    for video,group in videos.items():
        saved=split[video]
        folder=JOBS/video
        state=json.loads((folder/'state.json').read_text())
        meta=state['meta']
        geometry=gate_speed.config(ROOT,state)['lines']
        tracks={t['id']:t for t in state['tracks']}
        timestamps,_=timing(meta,folder,True)
        local=folder/'video.mp4'
        source='local' if local.is_file() else 'remote'
        item=dict(video=video,site=saved['site'],split=saved['split'],source=source,
                  path=str(local) if source=='local' else saved['remote_playback'],
                  archive_recording=saved['archive_recording'],marks=len(group),frames=meta['frames'],
                  size=[meta['width'],meta['height']],lines=geometry,crops=[],audit=[])
        manifests[source].append(item)
        for r in group:
            k=r['id']
            if k in audited:
                item['audit'].append({key:r[key] for key in ('id','point','human_frame','human_pts')})
            boxes=box_index(tracks[r['track']])
            frames=sorted(boxes)
            positions=np.array([((boxes[f][0]+boxes[f][2])/2,boxes[f][3]) for f in frames])
            if len(frames)>=2:
                edge=max(1,min(8,len(frames)//3))
                vector=np.median(positions[-edge:],axis=0)-np.median(positions[:edge],axis=0)
                magnitude=np.linalg.norm(vector)
                direction=vector/magnitude if magnitude else np.zeros(2)
                extent=np.array([boxes[f][2]-boxes[f][0] for f in frames])
                if r['split']=='development':
                    traces[k]=(frames,positions,extent,direction,timestamps)
                    lines[k]=geometry
                mid=[np.mean(line,axis=0) for line in geometry]
                orient=float(np.dot(vector,mid[1]-mid[0]))
                travel='towards line 2' if orient>0 else 'towards line 1' if orient<0 else 'indeterminate'
            else:
                travel='indeterminate'
            clusters.append({key:r[key] for key in ('id','video','site','split','stored_line','line')} | {'travel':travel})
            if 'anchor' not in r:
                continue
            low=max(0,r['anchor']-CFG['crop_context_frames'])
            high=min(meta['frames'],r['anchor']+CFG['crop_context_frames']+1)
            for frame in range(low,high):
                box,origin=box_at(boxes,frame,item['size'],frames)
                if box is not None:
                    item['crops'].append(dict(mark=k,frame=frame,box=box,box_origin=origin,
                                              line=r['line_geometry'],polarity=r['polarity'],pts=frame_pts(frame,timestamps)))
    for source,items in manifests.items():
        save(f'{source}_requests.json',items)
    save('line_clusters.json',clusters)

    dev=[r for r in rows if r['split']=='development' and r['line'] is not None]
    comparable=[r for r in dev if not r['duplicate_line']]
    def compute(r, field, fraction=0):
        k=r['id']
        return crossing(traces[k],lines[k][r[field]],fraction) if k in traces else None

    stored={r['id']:compute(r,'stored_line') for r in comparable}
    base={r['id']:compute(r,'line') for r in comparable}
    common=[r for r in comparable if stored[r['id']] and base[r['id']]]
    same_rows=[dict(r,line=r['stored_line']) for r in comparable]
    report=dict(stored=metrics(same_rows,stored),assigned=metrics(comparable,base),
                common_stored=metrics([dict(r,line=r['stored_line']) for r in common],stored),
                common_assigned=metrics(common,base),parameters={})
    methods={'global_shift':{},'site_shift':{},'direction_shift':{}}
    def fit_offset(group):
        errors=[base[r['id']]['frame']-r['human_frame'] for r in group if base[r['id']]]
        return float(np.mean(errors)) if errors else 0.
    def fit_fraction(group):
        # A small fixed grid controls compute and specifies the search in advance.
        fractions=np.arange(-.25,.76,.05)
        return float(min(fractions,key=lambda f: objective(group,{r['id']:compute(r,'line',f) for r in group})))
    for fold in range(CFG['folds']):
        training=[r for r in comparable if r['fold']!=fold]
        validation=[r for r in comparable if r['fold']==fold]
        offset=fit_offset(training)
        per_site={r['site']:fit_offset([x for x in training if x['site']==r['site']]) for r in training}
        fraction=fit_fraction(training)
        report['parameters'][fold]=dict(global_frames=offset,site_frames=per_site,box_width_fraction=fraction)
        for r in validation:
            k=r['id']
            methods['direction_shift'][k]=compute(r,'line',fraction)
            if base[k]:
                for name,shift in [('global_shift',offset),('site_shift',per_site.get(r['site'],offset))]:
                    frame=base[k]['frame']-shift
                    if frame>=0:
                        methods[name][k]=dict(frame=frame,pts=frame_pts(frame,traces[k][4]),score=base[k]['score'])
    for method,pred in methods.items():
        report[method]=metrics(comparable,pred)
    report['frozen_development_fit']=dict(global_frames=fit_offset(comparable),
         site_frames={site:fit_offset([r for r in comparable if r['site']==site]) for site in {r['site'] for r in comparable}},
         box_width_fraction=fit_fraction(comparable))
    save('development_baselines.json',report)


if __name__=='__main__':
    run()
