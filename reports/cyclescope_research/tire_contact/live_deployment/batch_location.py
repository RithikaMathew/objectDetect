"""Fill missing method results for a reviewed location without changing its annotations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from time import sleep

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from cyclescope.service import atomic_speed,gate_speed,location_results,speed_method_jobs

METHODS={'direction_shift','ridge','logistic','resnet18','line_strip','pose'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('location')
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    data=ROOT/'cyclescope/data/jobs'
    result=location_results.collect(ROOT,data,args.location)
    targets={(r['video_id'],r['track_id']) for r in result['speed_inventory']['riders']}
    states={}
    for vid in sorted({v for v,_ in targets}):
        folder=data/vid
        state=json.loads((folder/'state.json').read_text())
        states[vid]=folder,state,gate_speed.config(ROOT,state)
    eligible=[]
    reports=[]
    print(f'{len(targets)} reviewed cyclists in {len(states)} videos',flush=True)
    with ThreadPoolExecutor(max_workers=3) as executor:
        for vid,tid in sorted(targets):
            folder,state,gate=states[vid]
            track=next(t for t in state['tracks'] if t['id']==tid)
            status,saved=speed_method_jobs.inspect(folder,state,track,gate)
            item=dict(video=vid,track=tid,status=status['status'],reason=status.get('reason'))
            reports.append(item)
            if status['status']=='unavailable':
                continue
            method_results=atomic_speed.comparison(state,track,gate,folder,saved)
            incomplete=any(m['id'] in METHODS and len(m['crossings'])<2 for m in method_results['methods'])
            if status['status'] in ('ready','available') and not incomplete:
                item['status']='previously_available'
                continue
            if status['status']=='ready':
                continue
            item['status']=speed_method_jobs.enqueue(folder,state,track,gate,executor=executor)['status']
            eligible.append((folder,state,track,gate,item))
        print(f'{len(eligible)} submitted or already running',flush=True)
        while eligible:
            pending=[]
            for folder,state,track,gate,item in eligible:
                status,_=speed_method_jobs.inspect(folder,state,track,gate)
                if status['status']=='running':
                    pending.append((folder,state,track,gate,item))
                else:
                    item.update(status=status['status'],reason=status.get('reason'))
                    print(json.dumps(item),flush=True)
            args.output.write_text(json.dumps(reports,indent=2)+'\n')
            eligible=pending
            if eligible:sleep(4)
    args.output.write_text(json.dumps(reports,indent=2)+'\n')


if __name__=='__main__':
    main()
