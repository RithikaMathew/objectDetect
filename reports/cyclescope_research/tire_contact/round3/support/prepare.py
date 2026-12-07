"""Build guarded, click-free detector windows and a separate diagnostic audit."""
import csv,json,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent),str(ROOT.parent/'round2'),str(ROOT/'gate_c')]
from dev_guard import load,check,log
from extract_ground_truth import JOBS,ROOT as REPO,gate_speed,box_index,timing,frame_pts
from trajectory_b0b import observed
from prepare_experiment import signed,box_at

def read(path):
    return json.loads(path.read_text())

def project(point,line,size):
    a,b=np.array(line); u=b-a
    x,y=a+np.dot(np.asarray(point)-a,u)/np.dot(u,u)*u
    return [float(x),float(y),float(min(x,size[0]-x,y,size[1]-y))]

def bounds(g):
    x,y,w,h=g
    return [float(x-w/2),float(y-h),float(x+w/2),float(y)]

def main():
    allow,rows=load()
    routing={(r['video'],int(r['track'])):r['outcome']
             for r in csv.DictReader((ROOT/'gate_c/development_review_routing.csv').open())}
    groups=defaultdict(list)
    for r in rows:
        if (r['video'],r['track']) in routing and not r['duplicate_line'] and r['line'] is not None:
            groups[r['video']].append(r)
    audit,requests=[],[]
    for v,entries in groups.items():
        check(v,allow)
        folder=JOBS/v
        state=read(folder/'state.json'); m=state['meta']
        size=[m['width'],m['height']]
        original={t['id']:t for t in state['tracks']}
        lines=gate_speed.config(REPO,state)['lines']
        ts,_=timing(m,folder,True)
        remote=allow[v]['remote_playback']
        req=dict(video=v,site=entries[0]['site'],fold=allow[v]['fold'],remote=remote,local=str(folder/'video.mp4'),
                 size=size,frames=m['frames'],tasks=[],pts={},other={})
        wanted=set()
        for r in entries:
            track=original[r['track']]
            obs,g=observed(track)
            seen={int(f):bounds(b) for f,b in zip(obs,g)}
            box=box_index(track)
            ff=sorted(box)
            line=lines[r['previous_geometry_line']]
            endpoint=min(min(x,size[0]-x,y,size[1]-y) for x,y in line)
            near=int(np.argmin(abs(obs-r['human_frame']))) if len(obs) else None
            delta=int(abs(obs[near]-r['human_frame'])) if near is not None else None
            sample=g[near].tolist() if near is not None else None
            anchor=r.get('anchor')
            if anchor is None and ff:
                anchor=min(ff,key=lambda f:abs(signed(((box[f][0]+box[f][2])/2,box[f][3]),line)))
            seed=box_at(box,anchor,size,ff)[0] if anchor is not None else None
            prior=project([(seed[0]+seed[2])/2,seed[3]],line,size) if seed is not None else None
            audit.append(dict(video=v,site=r['site'],track=r['track'],mark=r['id'],line=r['physical_line_id'],routing=routing[v,r['track']],
                line_endpoint_clearance_px=round(endpoint,3),projected_x=prior[0] if prior else None,projected_y=prior[1] if prior else None,
                projected_clearance_px=prior[2] if prior else None,nearest_detected_delta_frames=delta,
                detection_within_2=delta is not None and delta<=2,nearest_detected_x=sample[0] if sample else None,
                nearest_detected_y=sample[1] if sample else None,nearest_detected_width=sample[2] if sample else None,
                nearest_detected_height=sample[3] if sample else None,
                anchor_box_width=seed[2]-seed[0] if seed else None,anchor_box_height=seed[3]-seed[1] if seed else None))
            slots={}
            if anchor is not None:
                for f in range(max(0,anchor-18),min(m['frames'],anchor+19)):
                    b,_=box_at(box,f,size,ff)
                    if b is None and len(ff)>=2:
                        loc=int(np.searchsorted(ff,f))
                        a,z=ff[:2] if loc==0 else ff[-2:] if loc==len(ff) else ff[loc-1:loc+1]
                        if min(abs(f-a),abs(f-z))<=20 and z-a<=32:
                            b=(np.array(box[a])+(f-a)/(z-a)*(np.array(box[z])-box[a])).tolist()
                    if b is not None:
                        b=np.clip(b,0,[*size,*size]).tolist()
                        if b[2]-b[0]>=4 and b[3]-b[1]>=4:
                            slots[f]=b
            if slots:
                wanted.update(slots)
                req['tasks'].append(dict(mark=r['id'],track=r['track'],line=line,anchor=anchor,slots=slots,observed=seen))
        for f in wanted:
            req['pts'][f]=frame_pts(f,ts)
        for t in state['tracks']:
            if t['id'] not in {r['track'] for r in entries} and (t.get('deleted') or t.get('suppressed')):
                continue
            tf,tg=observed(t)
            for f,b in zip(tf,tg):
                if int(f) in wanted:
                    req['other'].setdefault(int(f),[]).append([t['id'],*bounds(b)])
        requests.append(req)
    (HERE/'requests.json').write_text(json.dumps(requests,separators=(',',':'))+'\n')
    with (HERE/'crossing_audit.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(audit[0]))
        writer.writeheader(); writer.writerows(audit)
    log('support_audit_and_windows',dict(seed=20261204,window=18,click_used_for_scoring_only=True),
        [HERE/'requests.json',HERE/'crossing_audit.csv',ROOT/'gate_c/development_review_routing.csv'])
    print('Riders',len(routing),'requests',len(requests),'windows',sum(len(v['tasks']) for v in requests))

if __name__=='__main__':
    main()
