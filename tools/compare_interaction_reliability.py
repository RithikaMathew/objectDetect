"""Offline comparison; writes new report artifacts only, never job/cache data."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
import numpy as np
from cyclescope.service import pixel_interactions as p, interaction_experiments as x


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Choose a new report directory')
    root=Path(__file__).resolve().parents[1]
    previous=json.loads((root/'reports/interaction_review/20261123_scope/results.json').read_text())
    paths={jid:root/'cyclescope/data/jobs'/jid/'state.json' for jid in previous}
    hashes={jid:sha(path) for jid,path in paths.items()}
    protected={str(path):sha(path) for path in [root/'cyclescope/service/gate_speed.py',root/'vision3/best/test_colonial/code/clearance_metrics.py']}
    args.output.mkdir(parents=True);videos=[];pairs=[];counts=Counter();variant_counts={};changes=[]
    original_times=p.frame_times
    try:
        for jid,path in paths.items():
            state=json.loads(path.read_text());cache=path.parent/'interaction_frame_times.json'
            if not cache.exists():
                videos.append(dict(job_id=jid,skipped='No saved timestamp cache; audit does not create one'));continue
            cached=json.loads(cache.read_text());video=path.parent/'video.mp4'
            if cached['identity']!=[video.stat().st_size,video.stat().st_mtime_ns]:raise ValueError(f'{jid}: stale timestamp cache')
            p.frame_times=lambda root,s:cached['times']
            events,info=p.analyze(root,state)
            zone=np.asarray(info['zone']['polygon_px'],np.float32);cell=info['cell_size_px'];tracks={t['id']:t for t in state['tracks']};prepared={}
            def prepare(tid):
                if tid not in prepared:
                    rr,_=p.samples(tracks[tid],cached['times'],zone)
                    prepared[tid]={name:(rows,p.motion(rows),p.occupancy(rows,cell,zone)) for name,rows in x.variants(rr)}
                return prepared[tid]
            same_snapshot=hashes[jid]==previous[jid]['source_state_sha256']
            def raw(e):return {k:v for k,v in e.items() if k not in ('review_diagnostics','calculation_version')}
            historical_equal=[raw(e) for e in events]==[raw(e) for e in previous[jid]['events']]
            video_counts=Counter()
            for e in events:
                aa,bb=prepare(e['cyclist_id']),prepare(e['other_id']);a,am,ac=aa['baseline'];b,bm,bc=bb['baseline']
                baseline={k:e['metrics'][k] for k in ('ttc','pet')};t,pet=p.evaluate_pair(a,b,zone,cell,((am,ac),(bm,bc)))
                assert baseline==dict(ttc=t,pet=pet),f'{jid}: raw kernel changed'
                episode=x.pet_episodes(a,b,cell,zone)
                compact={k:v for k,v in episode.items() if k!='episodes'}
                compact['episodes']=[{k:v for k,v in ep.items() if k!='evidence'} for ep in episode['episodes']]
                experiments={}
                for name in aa:
                    if name=='baseline':continue
                    ar,af,ao=aa[name];br,bf,bo=bb[name]
                    nt,np_=p.evaluate_pair(ar,br,zone,cell,((af,ao),(bf,bo)))
                    experiments[name]=dict(ttc=nt,pet=np_)
                nt,np_=p.evaluate_pair(a,b,zone,cell,((x.two_observation_motion(a),ac),(x.two_observation_motion(b),bc)))
                experiments['two_observation_secant']=dict(ttc=nt,pet=np_)
                for name,result in experiments.items():
                    variant_counts.setdefault(name,Counter()).update({f"ttc:{result['ttc']['status']}":1,f"pet:{result['pet']['status']}":1})
                    if any(result[k].get('value_s')!=baseline[k].get('value_s') or result[k]['status']!=baseline[k]['status'] for k in ('ttc','pet')):
                        changes.append(dict(job_id=jid,key=e['key'],experiment=name,before={k:dict(status=baseline[k]['status'],value_s=baseline[k]['value_s']) for k in ('ttc','pet')},after={k:dict(status=result[k]['status'],value_s=result[k]['value_s']) for k in ('ttc','pet')},reason='Only the named derived-input/motion factor changed; accuracy not established.'))
                video_counts.update({f"ttc:{t['status']}":1,f"pet:{pet['status']}":1,f"experimental_episode:{episode['status']}":1})
                pairs.append(dict(job_id=jid,key=e['key'],source_state_sha256=hashes[jid],legacy_calculation_version=e['calculation_version'],
                    baseline=baseline,review_diagnostics=e['review_diagnostics'],episode_experiment=compact,experiments=experiments))
            counts.update(video_counts)
            videos.append(dict(job_id=jid,name=state['name'],source_sha256=hashes[jid],candidates=len(events),counts=dict(video_counts),
                same_snapshot_as_Nov23=same_snapshot,raw_events_equal_to_Nov23=historical_equal,review_flags=info['review_diagnostics']['flagged_event_counts']))
            assert sha(path)==hashes[jid]
            print(jid,len(events),'legacy metrics preserved',flush=True)
    finally:p.frame_times=original_times
    assert all(sha(path)==hashes[jid] for jid,path in paths.items())
    assert all(sha(Path(path))==value for path,value in protected.items())
    summary=dict(calculation_versions=dict(production='pixel_pairing_v2_legacy_metrics',experimental=x.VERSION),
        videos=videos,total_candidates=len(pairs),counts=dict(counts),variant_counts={k:dict(v) for k,v in variant_counts.items()},
        changed_experimental_pair_variants=len(changes),production_metrics_unchanged=True,all_14_source_states_unchanged=True,
        speed_and_calibrated_metric_sources_unchanged=True,experiments_promoted=False,independent_accuracy_validation=False)
    (args.output/'pairs.json').write_text(json.dumps(pairs))
    (args.output/'changes.json').write_text(json.dumps(changes,indent=2))
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k not in ('videos','variant_counts')},indent=2))


if __name__=='__main__':main()
