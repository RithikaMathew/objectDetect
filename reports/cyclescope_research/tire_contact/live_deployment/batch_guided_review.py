"""Run review-only guided recovery for a saved queue snapshot."""
import argparse
import json
import fcntl
import sys
import tempfile
from pathlib import Path
from time import perf_counter, sleep
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
from cyclescope.service import atomic_speed, camera_regions, gate_speed, location_results, speed_method_jobs, speed_methods, video_cache
from cyclescope.service.speed_registry import ATOMIC
DEPLOY=speed_methods.RESEARCH/'live_deployment'
sys.path.insert(0,str(DEPLOY))
import recover
def targets(files, all_development=False):
    selected=[]
    for file in files:
        data=json.loads(file.read_text())
        for rider in data['speed_inventory']['riders']:
            pending=(rider.get('queue_decision') or {}).get('status','pending')=='pending'
            if rider['split']=='development' and (all_development or rider['missing_crossing'] and pending):
                selected.append((data['location'],rider))
    return selected


def manual_guide_frames(state,track,gate):
    return {str(point['line']):point['frame'] for point in speed_methods.manual_points(state,track,gate)}


def reusable_sidecar(folder,state,track,gate,artifacts):
    sidecar=Path(folder)/'speed-method-cache'/f"{track['id']}-guided-review.json"
    if not sidecar.is_file():
        return False
    result=json.loads(sidecar.read_text())
    if (result.get('error') or 'recovered' not in result
            or result.get('manual_guide_frames',{})!=manual_guide_frames(state,track,gate)):
        return False
    key,bundle_path=speed_method_jobs.key_and_path(folder,state,track,gate,artifacts)
    return result.get('prior_sha256')==key and bundle_path.is_file()


def current_targets(locations,all_development=False):
    jobs=ROOT/'cyclescope/data/jobs'
    selected=[]
    for location in locations:
        result=location_results.collect(ROOT,jobs,location,include_quality=False)
        for rider in result['speed_inventory']['riders']:
            pending=(rider.get('queue_decision') or {}).get('status','pending')=='pending'
            if rider['split']=='development' and (all_development or rider['missing_crossing'] and pending):
                selected.append((location,rider))
    return selected


def run(item,runtime):
    _,r=item
    folder=ROOT/'cyclescope/data/jobs'/r['video_id']/'speed-method-cache'
    folder.mkdir(exist_ok=True)
    with (folder/f"{r['track_id']}-guided.lock").open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        _run(item,runtime)


def _run(item,runtime):
    site,r=item
    vid,tid=r['video_id'],r['track_id']
    dest=ROOT/'cyclescope/data/jobs'/vid/'speed-method-cache'/f'{tid}-guided-review.json'
    progress_path=dest.with_name(f'{tid}-guided-review-progress.jsonl')
    dest.parent.mkdir(exist_ok=True)
    run_started=perf_counter()
    events=[]
    def progress(event):
        event=dict(event)
        started=event.pop('started',None)
        if started is not None:
            event['elapsed_s']=round(perf_counter()-started,3)
        row=dict(video=vid,track=tid,site=site,run_elapsed_s=round(perf_counter()-run_started,3),**event)
        events.append(row)
        with progress_path.open('a') as stream:
            stream.write(json.dumps(row,separators=(',',':'))+'\n')
        method=f" method={row['method']}" if row.get('method') else ''
        elapsed=f" elapsed={row['elapsed_s']:.3f}s" if isinstance(row.get('elapsed_s'),(int,float)) else ''
        print(f"progress {vid}/{tid} {row['stage']}{method} {row['status']}{elapsed} total={row['run_elapsed_s']:.1f}s",flush=True)

    progress(dict(stage='rider',status='started'))
    if speed_methods.partition(vid)!='development':
        raise PermissionError('Video is outside the development partition')
    folder=ROOT/'cyclescope/data/jobs'/vid
    stage_started=perf_counter()
    state=json.loads((folder/'state.json').read_text())
    for saved_track in state.get('tracks',[]):
        if 'speed_contacts' in saved_track:
            saved_track['speed_contacts']={k:v for k,v in saved_track['speed_contacts'].items()
                                           if k in ('0_crossing','1_crossing')}
    state=camera_regions.apply(ROOT,state)
    track=next(t for t in state['tracks'] if t['id']==tid)
    gate=gate_speed.config(ROOT,state)
    progress(dict(stage='state_load',started=stage_started,status='complete'))
    if not speed_method_jobs.can_run(state,track,gate):
        progress(dict(stage='rider',status='skipped',reason='Live inference is unavailable for this rider.'))
        return
    stage_started=perf_counter()
    artifacts=runtime['artifacts']
    prior,_=speed_method_jobs.key_and_path(folder,state,track,gate,artifacts)
    if reusable_sidecar(folder,state,track,gate,artifacts):
        progress(dict(stage='cache',started=stage_started,status='reused',reason='Recovery sidecar matches current input and method fingerprint.'))
        progress(dict(stage='rider',status='complete',reused=True))
        return
    progress(dict(stage='cache',started=stage_started,status='stale_or_missing'))
    stage_started=perf_counter()
    status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
    bundle_key,bundle_path=speed_method_jobs.key_and_path(folder,state,track,gate,artifacts)
    bundle_progress=bundle_path.with_name(f'{tid}-{bundle_key}.progress.jsonl')
    seen_progress=0
    if status['status']!='ready':
        if status['status'] in ('available','failed'):
            progress(dict(stage='method_bundle',status='queued',reason=status.get('reason')))
            speed_method_jobs.enqueue(folder,state,track,gate)
            status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
        last_report=perf_counter()
        while status['status']=='running':
            sleep(2)
            status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
            if bundle_progress.is_file():
                lines=bundle_progress.read_text().splitlines()
                for line in lines[seen_progress:]:
                    event=json.loads(line)
                    progress(dict(stage=f"live_{event.get('stage','worker')}",
                                  method=event.get('method'),status=event.get('status','running'),
                                  elapsed_s=event.get('elapsed_s'),**{
                                      key:value for key,value in event.items()
                                      if key not in ('video','track','stage','method','status','elapsed_s')}))
                seen_progress=len(lines)
            if perf_counter()-last_report>=10:
                progress(dict(stage='method_bundle',status='waiting',elapsed_s=perf_counter()-stage_started))
                last_report=perf_counter()
        if status['status']!='ready':
            raise RuntimeError(status.get('reason') or 'Automatic method bundle did not become ready.')
    progress(dict(stage='method_bundle',started=stage_started,status='ready',
                  methods=sorted((bundle or {}).get('methods',{}))))
    stage_started=perf_counter()
    result=atomic_speed.comparison(state,track,gate,folder,bundle)
    methods={m['id']:{str(p['line']):p for p in m['crossings']} for m in result['methods'] if m['id'] in ATOMIC}
    data=dict(site=site,video=vid,track=tid,original={m['id']:{'mph':m['mph'],'accepted':m['accepted'],
        'crossings':m['crossings'],'line_notes':m['line_notes']} for m in result['methods'] if m['id'] in ATOMIC})
    progress(dict(stage='comparison',started=stage_started,status='complete',
                  methods={name:len(hits) for name,hits in methods.items()}))
    try:
        stage_started=perf_counter()
        media=video_cache.ensure(folder,state)
        progress(dict(stage='video_cache',started=stage_started,status='ready'))
        task=dict(id=vid,track={k:v for k,v in track.items() if k in ('id','source','boxes','keys','observations')},
                  video=str(media),meta={k:state['meta'][k] for k in ('fps','frames','width','height')},gate=gate,
                  times=speed_methods.playback_pts(state['meta'],folder),methods=methods,site=site,
                  recovered_boxes=(bundle or {}).get('recovered_boxes',{}).get(str(tid),{}))
        data['prior_sha256']=speed_method_jobs.key_and_path(folder,state,track,gate,speed_method_jobs.versions())[0]
        task['targets']=[k for k in ('ridge','logistic','line_strip','resnet18','pose') if len(methods[k])<2]
        progress(dict(stage='recovery',status='started',targets=task['targets']))
        data['recovered']=recover.recover(task,weights=runtime['weights'],pose_model=runtime['pose'],progress=progress)
        marks=manual_guide_frames(state,track,gate)
        data['manual_guide_frames']=marks
        if marks and any(len(methods[k])<2 for k in ATOMIC):
            progress(dict(stage='manual_assisted_recovery',status='started',guides=len(marks)))
            task['manual_guides']=marks
            for k,hits in data['recovered'].items():
                methods[k]={**hits,**methods[k]}
            assisted=recover.recover(task,weights=runtime['weights'],pose_model=runtime['pose'],progress=progress)
            data['assisted']={k:{line:p for line,p in hits.items() if p['source']=='manual-assisted'}
                              for k,hits in assisted.items()}
            progress(dict(stage='manual_assisted_recovery',status='complete',
                          methods={name:len(hits) for name,hits in data['assisted'].items()}))
        data['distance']=gate.get('distance_feet');data['fps']=state['meta']['fps']
    except (OSError,ValueError,RuntimeError) as e:
        data['error']=str(e)
    if 'error' not in data:
        data['processing_events']=events
        stage_started=perf_counter()
        dest.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',dir=dest.parent,delete=False) as file:
            json.dump(data,file)
        Path(file.name).replace(dest)
        progress(dict(stage='sidecar_write',started=stage_started,status='complete'))
    progress(dict(stage='rider',status='failed' if 'error' in data else 'complete',
                  error=data.get('error'),recovered={k:len(v) for k,v in data.get('recovered',{}).items()}))


def load_runtime(artifacts):
    started=perf_counter()
    import numpy as np
    weights=np.load(DEPLOY/'linear_models.npz')
    pose=recover.original.YOLO(str(recover.original.POSE))
    print(json.dumps(dict(stage='shared_models',status='loaded',elapsed_s=perf_counter()-started)),flush=True)
    return {'weights':weights,'pose':pose,'artifacts':artifacts}
def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventories',nargs='*',type=Path,help='Saved /api/location-review-results responses')
    parser.add_argument('--locations',nargs='+',help='Derive the pending queue from current reviewed job data')
    parser.add_argument('--all-development',action='store_true',
                        help='Process every listed development cyclist, including riders without any existing crossings.')
    parser.add_argument('--cache-check-only',action='store_true',
                        help='Report cache compatibility and exit without loading models or running inference')
    parser.add_argument('--workers',type=int,choices=(1,),default=1,
                        help='One shared worker reuses the loaded classifiers and Pose model.')
    args=parser.parse_args()
    if bool(args.locations)==bool(args.inventories):
        parser.error('Provide either inventory files or --locations, but not both.')
    selected=(current_targets(args.locations,args.all_development) if args.locations
              else targets(args.inventories,args.all_development))
    artifacts=speed_method_jobs.versions()
    if artifacts is None:
        raise RuntimeError('Live method artifacts unavailable')
    pending=[]
    current_folder=None
    for index,item in enumerate(selected,1):
        _,r=item
        folder=ROOT/'cyclescope/data/jobs'/r['video_id']
        if folder!=current_folder:
            state=camera_regions.apply(ROOT,json.loads((folder/'state.json').read_text()))
            gate=gate_speed.config(ROOT,state)
            current_folder=folder
        track=next(t for t in state['tracks'] if t['id']==r['track_id'])
        dest=folder/'speed-method-cache'/f"{r['track_id']}-guided-review.json"
        started=perf_counter()
        print(json.dumps(dict(video=r['video_id'],track=r['track_id'],site=item[0],
                              index=index,total=len(selected),stage='cache_validation',status='started')),
              flush=True)
        reusable=reusable_sidecar(folder,state,track,gate,artifacts)
        event=dict(video=r['video_id'],track=r['track_id'],site=item[0],index=index,total=len(selected),
                   stage='cache_validation',status='reused' if reusable else 'stale_or_missing',
                   elapsed_s=round(perf_counter()-started,3))
        print(json.dumps(event),flush=True)
        if reusable:
            prior=json.loads(dest.read_text()).get('prior_sha256')
            print(json.dumps(dict(video=r['video_id'],track=r['track_id'],stage='cache',
                                  status='reused_compatible',prior_sha256=prior)),flush=True)
        else:
            pending.append(item)
    print(f'Eligible: {len(selected)}; reusable: {len(selected)-len(pending)}; to process: {len(pending)}',flush=True)
    if args.cache_check_only:
        print('Cache check only: no models loaded and no inference run.',flush=True)
        return
    if not pending:
        return
    runtime=load_runtime(artifacts)
    for item in pending:
        try:
            run(item,runtime)
        except (OSError,ValueError,RuntimeError) as error:
            print(json.dumps(dict(stage='rider',status='failed',video=item[1]['video_id'],
                                  track=item[1]['track_id'],error=str(error))),flush=True)


if __name__=='__main__':
    cli()
