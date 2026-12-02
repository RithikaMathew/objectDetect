"""Isolated two-anchor LK recovery experiment; never writes job state."""
import json,hashlib,copy
from pathlib import Path
import numpy as np
import cv2
from cyclescope.service import manual_tracker,pixel_interactions as p,repository

def iou(a,b):
    a,b=np.array(a),np.array(b);area=np.prod(np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2])))
    return float(area/(np.prod(a[2:]-a[:2])+np.prod(b[2:]-b[:2])-area))

def recover(track,path,fps):
    cap=cv2.VideoCapture(str(path));w,h=cap.get(cv2.CAP_PROP_FRAME_WIDTH),cap.get(cv2.CAP_PROP_FRAME_HEIGHT);cap.release()
    clipped=[]
    keys=[]
    for f,b in sorted(track['keys'].items(),key=lambda x:int(x[0])):
        bb=np.clip(b,[0,0,0,0],[w,h,w,h]).tolist()
        if bb!=b:clipped.append(dict(frame=int(f),original=b,tracking_only_clipped=bb))
        keys.append((int(f),bb))
    agreed={};spans=[]
    for (f,a),(g,b) in zip(keys,keys[1:]):
        forward,fr=manual_tracker.follow(path,f,a,fps,(g-f)/fps,1)
        backward,br=manual_tracker.follow(path,g,b,fps,(g-f)/fps,-1)
        ff={x[0]:x[1:] for x in forward};bb={x[0]:x[1:] for x in backward};common=set(ff)&set(bb)&set(range(f+1,g))
        scores={k:iou(ff[k],bb[k]) for k in sorted(common)}
        # Screening criterion only; agreement is not independent validation.
        accepted={k:((np.array(ff[k])+bb[k])/2).tolist() for k,v in scores.items() if v>=.5}
        agreed.update(accepted);spans.append(dict(first=f,last=g,forward_frames=len(forward),backward_frames=len(backward),forward_stop=fr,backward_stop=br,agreement_iou=scores,screened_frames=len(accepted)))
    return dict(clipped_anchors=clipped,method='existing LK + forward/backward feature consistency + RANSAC, independently seeded at both manual anchors',screening_iou=.5,measurement_eligible=False,spans=spans,boxes=[[f,*b] for f,b in sorted(agreed.items())])

def main():
    folder=Path('cyclescope/data/jobs/aa375a3a2d');raw=(folder/'state.json').read_bytes();s=json.loads(raw);times=p.frame_times(repository.ROOT,s);meta=s['meta'];zone=np.array([[0,0],[meta['width'],0],[meta['width'],meta['height']],[0,meta['height']]],np.float32)
    results={};actual=[];experimental=[]
    for tid in (11,14):
        t=next(t for t in s['tracks'] if t['id']==tid);result=recover(t,folder/'video.mp4',meta['fps']);results[str(tid)]=result
        rows,_=p.samples(t,times,zone);actual.append(rows)
        # Explicitly separate what-if test: NOT production-accepted evidence.
        proposal=copy.deepcopy(t);proposal['source']='merged';rr={int(r['frame']):r for r in p.gate_speed.observed(t)}
        for f,x1,y1,x2,y2 in result['boxes']:rr[f+1]=dict(frame=f+1,foot_x=(x1+x2)/2,foot_y=y2,box_w=x2-x1,box_h=y2-y1,coasted=0,point_source='experimental_reconstruction')
        proposal['observations']=list(rr.values());experimental.append(p.samples(proposal,times,zone)[0])
        result['usable_original_points']=len(rows);result['experimental_velocity_fits']=len(p.motion(experimental[-1]))
    original=p.evaluate_pair(*actual,zone,min(meta['width'],meta['height'])/60)
    whatif=p.evaluate_pair(*experimental,zone,min(meta['width'],meta['height'])/60)
    report=dict(source_state_sha256=hashlib.sha256(raw).hexdigest(),tracks=results,original_metrics=original,experimental_only_metrics=whatif,warning='Two-direction agreement is not ground truth. Reconstructions are not promoted to observed evidence. Screening does not validate metric reliability.')
    assert (folder/'state.json').read_bytes()==raw
    out=Path('reports/trajectory_recovery/20261124');out.mkdir(parents=True,exist_ok=True);(out/'anchor_recovery.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
