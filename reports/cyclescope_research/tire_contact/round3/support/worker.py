"""Compare detector settings with identity association anchored to existing track geometry."""
import argparse,json,os
from collections import defaultdict
from pathlib import Path
import cv2
import numpy as np
from ultralytics import RTDETR
from dev_guard import HERE,check
from extract_pixels import decode


def iou(a,b):
    cross=max(0.,min(a[2],b[2])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[1],b[1]))
    aa=(a[2]-a[0])*(a[3]-a[1])
    bb=(b[2]-b[0])*(b[3]-b[1])
    return cross/(aa+bb-cross) if aa+bb>cross else 0.


def detect(model,images,device,threshold=.05,offsets=None):
    out=[]
    offsets=offsets or [(0,0)]*len(images)
    for batch in range(0,len(images),12):
        predictions=model.predict(images[batch:batch+12],device=device,imgsz=640,conf=threshold,verbose=False)
        for p,(x,y) in zip(predictions,offsets[batch:batch+12]):
            out.append([[float(a+x),float(b+y),float(c+x),float(d+y),float(score)] for a,b,c,d,score,cls in p.boxes.data.cpu().tolist()
                        if p.names[int(cls)].lower() in {'cyclist','person','bicyclist','bicycle','pedestrian'}])
    return out


def associate(active,detected,other,history,mode,frame):
    result={}
    counts=dict(duplicate=0,wrong_track=0,unassigned_near_track=0)
    feasible=[]
    for t,expected in active:
        key=t['mark']
        if mode=='tracker' and len(history[key])>=2:
            f0,b0=history[key][-2];f1,b1=history[key][-1]
            if 0<frame-f1<=3:
                motion=(np.asarray(b1)-b0)*(frame-f1)/(f1-f0)
                expected=(.60*(np.asarray(b1)+motion)+.40*np.asarray(expected)).tolist()
        choices=[]
        for i,p in enumerate(detected):
            score=iou(p,expected)
            if score<.22:
                continue
            wrong=max((iou(p,b) for tid,*b in other if tid!=t['track']),default=0)
            if wrong>=.45 and wrong>score+.10:
                counts['wrong_track']+=1
                continue
            choices.append((score,i))
        for score,i in choices:
            feasible.append((score,detected[i][4],key,i))
        if choices:
            best=max(choices)[1]
            counts['duplicate']+=sum(i!=best and iou(detected[i],detected[best])>=.50 for _,i in choices)
    used=set()
    for score,confidence,key,i in sorted(feasible,reverse=True):
        if key in result or i in used:
            continue
        result[key]=detected[i][:4]
        history[key].append((frame,detected[i][:4]))
        used.add(i)
    counts['unassigned_near_track']=len({i for _,_,_,i in feasible}-used)
    return result,counts


def tiles(image,active):
    h,w=image.shape[:2]
    crops,offset=[],[]
    picked=set()
    for task,b in active:
        x=(b[0]+b[2])/2;y=(b[1]+b[3])/2
        left=max(0,min(w-384,int(x)-192));top=max(0,min(h-320,int(y)-160))
        # Coalesce windows centered less than one 64 px grid cell apart.
        slot=(left//64,top//64)
        if slot in picked:
            continue
        picked.add(slot)
        crops.append(image[top:top+320,left:left+384])
        offset.append((left,top))
    return crops,offset


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--local',action='store_true')
    p.add_argument('--checkpoint',required=True)
    p.add_argument('--v2')
    p.add_argument('--device',default='0')
    p.add_argument('--limit',type=int)
    args=p.parse_args()
    allowed=json.loads((HERE/'development_allowlist.json').read_text())
    all_requests=json.loads((HERE/'requests.json').read_text())
    for r in all_requests:
        check(r['video'],allowed)
        if r['fold']!=allowed[r['video']]:
            raise PermissionError('Development fold mismatch')
    shard=int(os.environ.get('SLURM_ARRAY_TASK_ID','0'))
    shards=int(os.environ.get('SUPPORT_SHARDS','1'))
    chosen=all_requests[shard::shards]
    if args.local:
        chosen=[r for r in chosen if Path(r['local']).is_file()]
    if args.limit:
        chosen=chosen[:args.limit]
    base=RTDETR(args.checkpoint)
    v2=RTDETR(args.v2) if args.v2 else None
    output=[]
    for v in chosen:
        by_frame=defaultdict(list)
        for t in v['tasks']:
            for f,b in t['slots'].items():
                by_frame[int(f)].append((t,b))
        cap=cv2.VideoCapture(v['local'] if args.local else v['remote'])
        valid=cap.isOpened() and round(cap.get(cv2.CAP_PROP_FRAME_COUNT))==v['frames']
        o={m:dict(boxes={},qa={}) for m in ('baseline','lower_confidence','tiled','tracker',*(['earlier_checkpoint'] if v2 else []))}
        if valid:
            frames=list(decode(cap,set(by_frame)))
            imgs=[i for _,i,_ in frames]
            if imgs:
                # Lower confidence shares the same full-frame inference and changes only the threshold.
                combined=detect(base,imgs,args.device)
                earlier=detect(v2,imgs,args.device,.25) if v2 else None
                history={m:defaultdict(list) for m in o}
                for index,(f,im,_) in enumerate(frames):
                    active=by_frame[f]
                    crops,offsets=tiles(im,active)
                    tile=[b for group in detect(base,crops,args.device,.25,offsets) for b in group] if crops else []
                    hi=[b for b in combined[index] if b[4]>=.25]
                    options=dict(baseline=hi,lower_confidence=combined[index],tiled=tile,tracker=hi)
                    if v2:
                        options['earlier_checkpoint']=earlier[index]
                    for m,boxes in options.items():
                        assigned,qa=associate(active,boxes,v['other'].get(str(f),[]),history[m],m,f)
                        for k,b in assigned.items():
                            dictionary=o[m]['boxes'].setdefault(k,{})
                            dictionary[f]=b
                        for key,n in qa.items():
                            o[m]['qa'][key]=o[m]['qa'].get(key,0)+n
        cap.release()
        output.append(dict(video=v['video'],readable=valid,variants=o))
        print(v['video'],valid,len(by_frame),flush=True)
    label='local' if args.local else f'part_{shard}'
    (HERE/f'{label}.json').write_text(json.dumps(output,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
