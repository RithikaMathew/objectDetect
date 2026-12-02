"""Isolated built-in OpenCV MIL experiment; no dependency/model download, no state writes."""
import json,hashlib
from pathlib import Path
import cv2,numpy as np
from tools.test_anchor_recovery import iou

def follow(path,start,end,box):
    cap=cv2.VideoCapture(str(path));scale=720/cap.get(cv2.CAP_PROP_FRAME_WIDTH);out={};direction=1 if end>start else -1
    def frame(f):
        cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,img=cap.read()
        return cv2.resize(img,None,fx=scale,fy=scale) if ok else None
    try:
        image=frame(start);h,w=image.shape[:2];b=np.array(box)*scale;b=np.clip(b,[0,0,0,0],[w,h,w,h]);x,y,x2,y2=np.round(b).astype(int)
        tracker=cv2.TrackerMIL_create();tracker.init(image,(int(x),int(y),int(x2-x),int(y2-y)))
        for f in range(start+direction,end+direction,direction):
            image=frame(f)
            if image is None:break
            ok,b=tracker.update(image)
            if not ok:break
            x,y,w,h=b;out[f]=(np.array([x,y,x+w,y+h])/scale).tolist()
        return out
    finally:cap.release()

def main():
    folder=Path('cyclescope/data/jobs/aa375a3a2d');raw=(folder/'state.json').read_bytes();s=json.loads(raw);result={}
    for tid in (11,14):
        t=next(t for t in s['tracks'] if t['id']==tid);keys=sorted((int(f),b) for f,b in t['keys'].items());spans=[]
        for (f,a),(g,b) in zip(keys,keys[1:]):
            fw=follow(folder/'video.mp4',f,g,a);bw=follow(folder/'video.mp4',g,f,b);scores={k:iou(fw[k],bw[k]) for k in sorted(set(fw)&set(bw)&set(range(f+1,g)))}
            spans.append(dict(first=f,last=g,forward_endpoint_iou=iou(fw[g],b) if g in fw else None,backward_endpoint_iou=iou(bw[f],a) if f in bw else None,agreement_iou=scores,forward_boxes=fw,backward_boxes=bw))
        result[str(tid)]=spans
    assert (folder/'state.json').read_bytes()==raw
    Path('reports/trajectory_recovery/20261124/mil_recovery.json').write_text(json.dumps(dict(source_state_sha256=hashlib.sha256(raw).hexdigest(),method='OpenCV built-in MIL at width720; two manually seeded directions',measurement_eligible=False,tracks=result),indent=2))
if __name__=='__main__':main()
