"""Run review-only guided recovery for a saved queue snapshot."""
import argparse
import concurrent.futures,json,os,subprocess,sys,tempfile
from pathlib import Path
from time import sleep
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
from cyclescope.service import atomic_speed, camera_regions, gate_speed, location_results, speed_method_jobs, speed_methods, video_cache
from cyclescope.service.speed_registry import ATOMIC
DEPLOY=speed_methods.RESEARCH/'live_deployment'
def targets(files):
    selected=[]
    for file in files:
        data=json.loads(file.read_text())
        for rider in data['speed_inventory']['riders']:
            if (rider['split']=='development' and rider['missing_crossing']
                    and (rider.get('queue_decision') or {}).get('status','pending')=='pending'):
                selected.append((data['location'],rider))
    return selected


def current_targets(locations):
    selected=[]
    data=ROOT/'cyclescope/data/jobs'
    for location in locations:
        result=location_results.collect(ROOT,data,location)
        for rider in result['speed_inventory']['riders']:
            sidecar=data/rider['video_id']/'speed-method-cache'/f"{rider['track_id']}-guided-review.json"
            audited=sidecar.is_file()
            if (rider['split']=='development' and (rider['missing_crossing'] or audited)
                    and (rider.get('queue_decision') or {}).get('status','pending')=='pending'):
                selected.append((location,rider))
    return selected


def run(item):
    site,r=item
    vid,tid=r['video_id'],r['track_id']
    if speed_methods.partition(vid)!='development':
        raise PermissionError('Video is outside the development partition')
    folder=ROOT/'cyclescope/data/jobs'/vid
    dest=folder/'speed-method-cache'/f'{tid}-guided-review.json'
    state=json.loads((folder/'state.json').read_text())
    for saved_track in state.get('tracks',[]):
        if 'speed_contacts' in saved_track:
            saved_track['speed_contacts']={k:v for k,v in saved_track['speed_contacts'].items()
                                           if k in ('0_crossing','1_crossing')}
    state=camera_regions.apply(ROOT,state)
    track=next(t for t in state['tracks'] if t['id']==tid)
    gate=gate_speed.config(ROOT,state)
    if not speed_method_jobs.can_run(state,track,gate):
        return
    artifacts=speed_method_jobs.versions()
    if artifacts is None:
        raise RuntimeError('Live method artifacts unavailable')
    prior,_=speed_method_jobs.key_and_path(folder,state,track,gate,artifacts)
    if dest.is_file() and json.loads(dest.read_text()).get('prior_sha256')==prior:
        return
    status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
    if status['status']!='ready':
        if status['status'] in ('available','failed'):
            speed_method_jobs.enqueue(folder,state,track,gate)
            status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
        while status['status']=='running':
            sleep(2)
            status,bundle=speed_method_jobs.inspect(folder,state,track,gate)
        if status['status']!='ready':
            raise RuntimeError(status.get('reason') or 'Automatic method bundle did not become ready.')
    result=atomic_speed.comparison(state,track,gate,folder,bundle)
    methods={m['id']:{str(p['line']):p for p in m['crossings']} for m in result['methods'] if m['id'] in ATOMIC}
    data=dict(site=site,video=vid,track=tid,original={m['id']:{'mph':m['mph'],'accepted':m['accepted'],
        'crossings':m['crossings'],'line_notes':m['line_notes']} for m in result['methods'] if m['id'] in ATOMIC})
    try:
        media=video_cache.ensure(folder,state)
        task=dict(id=vid,track={k:v for k,v in track.items() if k in ('id','source','boxes','keys','observations')},
                  video=str(media),meta={k:state['meta'][k] for k in ('fps','frames','width','height')},gate=gate,
                  times=speed_methods.playback_pts(state['meta'],folder),methods=methods,site=site,
                  recovered_boxes=(bundle or {}).get('recovered_boxes',{}).get(str(tid),{}))
        data['prior_sha256']=speed_method_jobs.key_and_path(folder,state,track,gate,speed_method_jobs.versions())[0]
        task['targets']=[k for k in ('ridge','logistic','line_strip','resnet18','pose') if len(methods[k])<2]
        with tempfile.TemporaryDirectory() as tmp:
            src,dst=Path(tmp)/'input.json',Path(tmp)/'output.json'
            env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'}
            src.write_text(json.dumps(task))
            subprocess.run([sys.executable,str(DEPLOY/'recover.py'),str(src),str(dst)],check=True,timeout=150,
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env)
            data['recovered']=json.loads(dst.read_text())
            marks={str(p['line']):p['frame'] for p in result['methods'][0]['crossings']}
            if marks and any(len(methods[k])<2 for k in ATOMIC):
                task['manual_guides']=marks
                for k,hits in data['recovered'].items():
                    methods[k]={**hits,**methods[k]}
                src.write_text(json.dumps(task))
                subprocess.run([sys.executable,str(DEPLOY/'recover.py'),str(src),str(dst)],check=True,timeout=150,
                               stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env)
                recovered=json.loads(dst.read_text())
                data['assisted']={k:{line:p for line,p in hits.items() if p['source']=='manual-assisted'}
                                  for k,hits in recovered.items()}
        data['distance']=gate.get('distance_feet');data['fps']=state['meta']['fps']
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:
        data['error']=(e.stderr.decode()[-700:] if getattr(e,'stderr',None) else str(e))
    if 'error' not in data:
        dest.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',dir=dest.parent,delete=False) as file:
            json.dump(data,file)
        Path(file.name).replace(dest)
    print(vid,tid,{k:len(v) for k,v in data.get('recovered',{}).items()},data.get('error',''),flush=True)
def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventories',nargs='*',type=Path,help='Saved /api/location-review-results responses')
    parser.add_argument('--locations',nargs='+',help='Derive the pending queue from current reviewed job data')
    parser.add_argument('--workers',type=int,choices=range(1,5),default=2)
    args=parser.parse_args()
    if bool(args.locations)==bool(args.inventories):
        parser.error('Provide either inventory files or --locations, but not both.')
    selected=current_targets(args.locations) if args.locations else targets(args.inventories)
    print('Eligible:',len(selected),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run,selected))


if __name__=='__main__':
    cli()
