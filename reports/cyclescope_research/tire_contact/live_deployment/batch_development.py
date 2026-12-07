"""Cache operational predictions for every active cyclist in frozen development videos."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from cyclescope.service import gate_speed, speed_method_jobs as jobs, speed_methods

sys.path.insert(0,str(speed_methods.RESEARCH/'round3'))
from dev_guard import check, partition


def process(folder,state,track,gate,artifacts):
    vid,tid=state['id'],track['id']
    status,_=jobs.inspect(folder,state,track,gate)
    report=dict(video=vid,track=tid,status=status['status'],reason=status.get('reason'))
    if status['status']!='available':
        return report
    if speed_methods.partition(vid)!='development' or not jobs.can_run(state,track,gate):
        raise PermissionError('Attempt to process a video outside eligible development')
    key,path=jobs.key_and_path(folder,state,track,gate,artifacts)
    start=perf_counter()
    jobs._run(key,path,folder,state,track,gate,artifacts)
    status,_=jobs.inspect(folder,state,track,gate)
    return {**report,'status':status['status'],'reason':status.get('reason'),'bundle_seconds':perf_counter()-start}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    allowed=partition()
    artifacts=jobs.versions()
    if artifacts is None:
        raise RuntimeError('Atomic inference artifacts unavailable')
    with args.output.open('a') as log, ThreadPoolExecutor(max_workers=args.workers) as pool:
        for vid in sorted(allowed):
            check(vid,allowed)
            folder=ROOT/'cyclescope/data/jobs'/vid
            path=folder/'state.json'
            if not path.is_file():
                continue
            state=json.loads(path.read_text())
            if state['id']!=vid or state.get('status')!='ready':
                continue
            gate=gate_speed.config(ROOT,state)
            tracks=[t for t in state['tracks'] if t['cls']=='cyclist' and not t.get('deleted') and not t.get('suppressed')]
            futures=[pool.submit(process,folder,state,t,gate,artifacts) for t in tracks]
            for future in futures:
                result=future.result()
                log.write(json.dumps(result)+'\n')
                log.flush()
                print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
