"""Fit detected-box trajectories and validate on masked development tracks."""
from collections import defaultdict
import csv
import json
import sys

import numpy as np

from dev_guard import HERE,load,check,log
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'round2')]
from extract_ground_truth import JOBS,ROOT,gate_speed,timing,frame_pts,write_csv
from prepare_experiment import signed,predictions

RADII=(5,10,20,30)
MODES=('both','past','future')
ORDERS=(1,2)
CAPS={'both':(12,24,44,64),'past':(8,12,20,32),'future':(8,12,20,32)}
SEED=20261204


def save(name,data):
    (HERE/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def observed(track):
    # Repository observation frames have a known one-frame offset in some clips.
    # Resolve it from the recorded box geometry before excluding coasts and edits.
    source={int(f):np.array(b,float) for f,*b in track.get('boxes',[])}
    entries=[]
    for item in track.get('observations',[]):
        if str(item.get('coasted',0))!='0' or item.get('point_source') or 'track_id' not in item:
            continue
        try:
            f=int(item['frame'])
            geom=np.array([float(item[k]) for k in ('foot_x','foot_y','box_w','box_h')])
        except (KeyError,ValueError,TypeError):
            continue
        entries.append((f,geom))
    boxes={}
    for f,geom in entries:
        matches=[(np.linalg.norm(np.array([(b[0]+b[2])/2,b[3],b[2]-b[0],b[3]-b[1]])-geom),k)
                 for k in (f-1,f,f+1) if (b:=source.get(k)) is not None]
        if matches:
            error,k=min(matches)
            if error<=2:
                boxes[k]=geom
    if not boxes:
        return np.array([],int),np.empty((0,4),float)
    frames=np.array(sorted(boxes))
    return frames,np.array([boxes[f] for f in frames])


def robust(frames,geometry,order):
    if len(frames)<max(6,order+3):
        return None
    center=float(np.mean(frames))
    scale=max(1.,float(np.std(frames)))
    design=np.polynomial.polynomial.polyvander((frames-center)/scale,order)
    w=np.ones(len(frames))
    for _ in range(6):
        weighted=design*w[:,None]
        coefficient=np.linalg.lstsq(weighted,geometry*w[:,None],rcond=None)[0]
        residual=geometry-design@coefficient
        sigma=np.maximum(1.,1.4826*np.median(abs(residual-np.median(residual,axis=0)),axis=0))
        norm=np.sqrt(np.mean((residual/sigma)**2,axis=1))
        w=np.sqrt(np.minimum(1.,1.5/np.maximum(norm,.01)))
    residual=geometry-design@coefficient
    return coefficient,center,scale,residual,np.linalg.pinv(weighted.T@weighted)


def support(frames,t):
    before=frames[frames<=t]
    after=frames[frames>t]
    if len(before) and len(after):
        return 'both',float(after[0]-before[-1])
    return ('past',float(t-before[-1])) if len(before) else ('future',float(after[0]-t))


def solve(fit,frames,geometry,line,shift,video_frames):
    if fit is None:
        return None
    coeff,center,scale,residual,information=fit
    a,b=np.asarray(line)
    vector=b-a
    normal=np.array([-vector[1],vector[0]])/np.linalg.norm(vector)
    edge=max(1,min(8,len(frames)//3))
    move=np.median(geometry[-edge:,:2],axis=0)-np.median(geometry[:edge,:2],axis=0)
    distance=float(move@normal)
    if abs(distance)<3:
        return None
    polarity=1 if distance>0 else -1
    unit=move/np.linalg.norm(move)
    signed_coeff=coeff[:,:2]@normal+shift*float(unit@normal)*coeff[:,2]
    signed_coeff[0]-=a@normal
    viable=[]
    for z in np.polynomial.polynomial.polyroots(signed_coeff):
        if abs(z.imag)>1e-8:
            continue
        u=float(z.real)
        t=u*scale+center
        slope=float(np.polynomial.polynomial.polyval(u,np.polynomial.polynomial.polyder(signed_coeff))/scale)
        if not 0<=t<video_frames or t<frames[0]-32 or t>frames[-1]+32 or slope*polarity<=.15:
            continue
        mode,gap=support(frames,t)
        design=np.array([u**i for i in range(len(coeff))])
        r=residual[:,:2]@normal+shift*float(unit@normal)*residual[:,2]
        sigma=float(max(1.,1.4826*np.median(abs(r-np.median(r)))))
        half=1.96*sigma*np.sqrt(1+design@information@design)/abs(slope)
        viable.append(dict(frame=t,mode=mode,gap=gap,residual=sigma,interval_width=float(2*half),polarity=polarity))
    return viable[0] if len(viable)==1 else None


def sample(fit,t):
    coeff,center,scale,*_=fit
    return np.polynomial.polynomial.polyval((t-center)/scale,coeff)


def main():
    allowed,all_rows=load()
    rows=[r for r in all_rows if r['line'] is not None and not r['duplicate_line']]
    original={s['mark'] for s in json.loads((HERE/'crop_samples.json').read_text())}
    with (HERE/'missing_crops.csv').open() as stream:
        missing={int(r['mark']):r for r in csv.DictReader(stream)}
    parameters=HERE.parent/'round2/development_baselines.json'
    shifts=json.loads(parameters.read_text())['parameters']
    log('B0b_trajectory',dict(radii=RADII,modes=MODES,orders=ORDERS,limits=CAPS,seed=SEED),
        [HERE/n for n in ('physical_marks.json','crop_samples.json','missing_crops.csv')]+[parameters])
    videos=defaultdict(list)
    for r in all_rows:
        videos[r['video']].append(r)
    backtest,distances,prepared=[],[],[]
    for video,group in videos.items():
        check(video,allowed)
        folder=JOBS/video
        state=json.loads((folder/'state.json').read_text())
        meta=state['meta']
        lines=gate_speed.config(ROOT,state)['lines']
        tracks={t['id']:t for t in state['tracks']}
        timing_pts,_=timing(meta,folder,True)
        for row in group:
            key=row['id']
            mark=row['human_frame']
            frames,geo=observed(tracks[row['track']])
            before=frames[frames<mark]
            after=frames[frames>mark]
            if key in missing:
                distances.append(dict(mark=key,video=video,site=row['site'],reason=missing[key]['reason'],
                    direction=missing[key]['direction'],before=int(mark-before[-1]) if len(before) else None,
                    after=int(after[0]-mark) if len(after) else None,observed_at_click=bool(np.any(frames==mark)),
                    observations=len(frames),median_width=float(np.median(geo[:,2])) if len(frames) else None,
                    median_height=float(np.median(geo[:,3])) if len(frames) else None))
            if row['line'] is None or row['duplicate_line']:
                continue
            line=lines[row['previous_geometry_line']]
            shift=shifts[str(row['fold'])]['box_width_fraction']
            prepared.append((row,frames,geo,line,shift,meta,timing_pts))
            if mark not in frames:
                continue
            truth=geo[np.searchsorted(frames,mark)]
            for radius in RADII:
                for mode in MODES:
                    keep=(abs(frames-mark)>radius if mode=='both' else
                          frames<mark-radius if mode=='past' else frames>mark+radius)
                    fs,xy=frames[keep],geo[keep]
                    if len(fs)<2 or (mode=='both' and not (fs[0]<mark<fs[-1])):
                        continue
                    ds=np.array([signed(p[:2],line) for p in xy])
                    pol=1 if ds[-1]>ds[0] else -1
                    smooth=predictions(fs,ds,pol)['smooth9']['frame']
                    backtest.append(dict(mark=key,video=video,fold=row['fold'],radius=radius,mode=mode,method='smooth9',
                        frame_error=smooth-mark if smooth is not None else None,px=None,fraction=None,gap=None,support_mode=None))
                    for order in ORDERS:
                        fit=robust(fs,xy,order)
                        box_error=None if fit is None else float(np.linalg.norm(sample(fit,mark)[:2]-truth[:2]))
                        size_error=None if fit is None else float(np.linalg.norm(sample(fit,mark)[2:]-truth[2:]))
                        for name,fraction in [('plain',0),('shift',shift)]:
                            pred=solve(fit,fs,xy,line,fraction,meta['frames'])
                            backtest.append(dict(mark=key,video=video,fold=row['fold'],radius=radius,mode=mode,method=f'{order}_{name}',
                                frame_error=pred['frame']-mark if pred else None,px=box_error,
                                fraction=box_error/np.hypot(*truth[2:]) if box_error is not None else None,size_px=size_error,
                                gap=pred['gap'] if pred else None,support_mode=pred['mode'] if pred else None))
    choices={}
    for fold in range(3):
        choices[fold]={}
        for mode in MODES:
            candidates=[]
            for order in ORDERS:
                test=[r for r in backtest if r['fold']!=fold and r['mode']==mode and r['method']==f'{order}_shift']
                for cap in CAPS[mode]:
                    marks=[r for r in test if (r['radius']*2 if mode=='both' else r['radius'])<cap]
                    if not marks:
                        continue
                    errors=[abs(r['frame_error']) if r['gap'] is not None and r['gap']<=cap and r['support_mode']==mode else 8.
                            for r in marks]
                    # Normalize the tuning objective over every simulated gap size.
                    score=(sum(errors)+8.*(len(test)-len(marks)))/max(1,len(test))
                    candidates.append((score,cap,order))
            score,cap,order=min(candidates)
            choices[fold][mode]=dict(order=order,cap=cap,loss=score)
    for row in backtest:
        if row['method']=='smooth9':
            row['selected']=False
            continue
        cfg=choices[row['fold']][row['mode']]
        row['selected']=row['method'].startswith(f'{cfg["order"]}_') and row['support_mode']==row['mode'] and row['gap']<=cfg['cap']
    out=defaultdict(list)
    diagnostics=[]
    repaired={}
    for r,frames,geo,line,shift,meta,times in prepared:
        key=r['id']
        if key in original:
            continue
        options=[]
        for mode,setting in choices[r['fold']].items():
            fit=robust(frames,geo,setting['order'])
            proposal=solve(fit,frames,geo,line,shift,meta['frames'])
            if proposal and proposal['mode']==mode and proposal['gap']<=setting['cap'] and proposal['interval_width']<=24:
                options.append((proposal['interval_width'],proposal,fit,setting))
        diagnostics.append(dict(mark=key,video=r['video'],n_observed=len(frames),status='proposed' if options else 'no_supported_fit'))
        if not options:
            continue
        _,p,fit,settings=min(options,key=lambda q:q[0])
        t=p['frame']
        size=meta['width'],meta['height']
        slots=[]
        for f in range(max(0,round(t)-24),min(meta['frames'],round(t)+25)):
            mode,gap=support(frames,f)
            if gap>choices[r['fold']][mode]['cap']:
                continue
            x,y,w,h=sample(fit,f)
            coordinates=np.clip([x-w/2,y-h,x+w/2,y],0,[*size,*size])
            if coordinates[2]-coordinates[0]>=4 and coordinates[3]-coordinates[1]>=4:
                slots.append(dict(frame=f,pts=frame_pts(f,times),box=coordinates.tolist()))
        if not slots:
            diagnostics[-1]['status']='no_visible_projected_box'
            continue
        repaired[key]=dict(p,pts=frame_pts(t,times),score=1/(1+p['interval_width']),order=settings['order'])
        out[r['video']].append(dict(mark=key,line=line,polarity=p['polarity'],slots=slots,anchor=round(t),
            strips=[(f,frame_pts(f,times)) for f in range(max(0,round(t)-24),min(meta['frames'],round(t)+25))]))
    requests=[dict(video=v,fold=allowed[v]['fold'],remote=allowed[v]['remote_playback'],tasks=t) for v,t in out.items()]
    write_csv(HERE/'box_distances_b0b.csv',distances)
    write_csv(HERE/'masked_backtest_b0b.csv',backtest)
    save('trajectory_limits.json',choices)
    save('trajectory_outcomes.json',diagnostics)
    save('trajectory_shift.json',repaired)
    save('trajectory_requests.json',requests)


if __name__=='__main__':
    main()
