"""Stage guarded features and a separate blinded repeat-click packet."""
import json,random,sys
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,check,log

SEED=20261204


def main():
    allowed,rows=load()
    records={r['id']:r for r in rows if r['line'] is not None and not r['duplicate_line']}
    manifest=json.loads((ROOT/'development_requests.json').read_text())
    by_video={v['video']:v for v in manifest}
    for v in by_video:
        check(v,allowed)
    repairs=json.loads((ROOT/'trajectory_requests.json').read_text())
    recovered={(q['mark'],s['frame']):(q,s) for v in repairs for q in v['tasks'] for s in q['slots']}
    originals=json.loads((ROOT/'crop_samples.json').read_text())
    extras=sum((json.loads((ROOT/f'pixels_{i}.json').read_text())['samples'] for i in range(3)),[])
    requests=defaultdict(list)
    for stream,samples in [('original',originals),('fitted',extras)]:
        for s in samples:
            r=records[s['mark']]
            lookup=recovered.get((s['mark'],s['frame'])) if stream=='fitted' else None
            coords=lookup[1]['box'] if lookup else s['box']
            line=lookup[0]['line'] if lookup else r['line_geometry']
            normal=lookup[0]['polarity'] if lookup else r['polarity']
            requests[r['video']].append(dict(mark=s['mark'],frame=s['frame'],pts=s['pts'],box=coords,
                                     line=line,polarity=normal,stream=stream,box_origin=s['box_origin']))
    edges=json.loads((ROOT/'b2/image_edge_records.json').read_text())
    candidates=defaultdict(list)
    for k,r in records.items():
        if 'anchor' in r:
            candidates[r['site'],edges[str(k)]['line_edge']<48].append(k)
    rng=random.Random(SEED)
    picked=[]
    for site in sorted({m['site'] for m in records.values()}):
        pool_a=candidates[site,True].copy()
        pool_b=candidates[site,False].copy()
        rng.shuffle(pool_a)
        rng.shuffle(pool_b)
        group=[]
        paired=defaultdict(list)
        for key in pool_a+pool_b:
            r=records[key]
            paired[r['video'],r['track']].append(key)
        pairs=[pp for pp in paired.values() if len(pp)==2]
        rng.shuffle(pairs)
        for pair in pairs[:2]:
            group.extend(pair)
        while len(group)<10:
            pool=pool_a if pool_a and sum(edges[str(k)]['line_edge']<48 for k in group)<4 else pool_b
            if not pool:
                pool=pool_a
            key=pool.pop()
            if key not in group:
                group.append(key)
        picked.extend(group)
    rng.shuffle(picked)
    blind=defaultdict(list)
    key_rows=[]
    for number,k in enumerate(picked,1):
        r=records[k]
        v=by_video[r['video']]
        # Use the geometry anchor with randomized lead-in, never the original click.
        start=max(0,r['anchor']-rng.randint(32,55))
        end=min(v['frames']-1,start+88)
        ident=f'C{number:02d}'
        blind[r['video']].append(dict(case=ident,start=start,end=end,site=r['site'],line=r['physical_line_id'],
            geometry=r['line_geometry'],size=v['size'],fps=v['fps']))
        key_rows.append(dict(case=ident,mark=k,video=r['video'],track=r['track'],line=r['physical_line_id'],
            human_frame=r['human_frame'],human_pts=r['human_pts'],point=r['point'],fps=r['fps'],distance_ft=r['distance_ft']))
    (HERE/'repeat_scoring_key.json').write_text(json.dumps(key_rows,indent=2)+'\n')
    output=[]
    for video in sorted(set(requests)|set(blind)):
        check(video,allowed)
        v=by_video[video]
        output.append(dict(video=video,fold=v['fold'],remote=v['remote'],size=v['size'],frames=v['frames'],
                           crops=requests[video],blind=blind[video]))
    (HERE/'requests.json').write_text(json.dumps(output,indent=2)+'\n')
    (HERE/'design.json').write_text(json.dumps(dict(seed=SEED,variants=[[64,.35],[96,.35],[128,.35],[192,.35],[256,.35],[64,.20],[64,.50]],
         temporal='t-1,t,t+1 at 64px / 0.35',resamples=12,edge_px=48,threshold_target=.9,tolerance_mph=2),indent=2)+'\n')
    log('C_requests',dict(seed=SEED,blind_cases=len(key_rows),no_click_inputs=True),
        [ROOT/n for n in ('development_requests.json','trajectory_requests.json','crop_samples.json','b2/image_edge_records.json')]
        +[HERE/'requests.json',HERE/'design.json'])


if __name__=='__main__':
    main()
