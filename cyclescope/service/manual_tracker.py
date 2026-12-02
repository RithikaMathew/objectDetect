"""Short assisted optical-flow tracks. Display proposals, not human measurements."""
import cv2
import numpy as np


def follow(path,frame,box,fps,seconds,direction=1):
    if direction not in (-1,1):raise ValueError("Direction must be -1 or 1")
    cap=cv2.VideoCapture(str(path));results=[];reason='Requested interval finished'
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,image=cap.read()
        if not ok:raise ValueError('Cannot read the starting video frame')
        height,width=image.shape[:2];box=np.asarray(box,dtype=float)
        if box[0]<0 or box[1]<0 or box[2]>width or box[3]>height:raise ValueError('Starting box must be inside the video')
        gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
        def features(img,b):
            mask=np.zeros_like(img);x1,y1,x2,y2=np.round(b).astype(int);mask[y1:y2,x1:x2]=255
            return cv2.goodFeaturesToTrack(img,maxCorners=100,qualityLevel=.02,minDistance=3,mask=mask)
        points=features(gray,box)
        for step in range(1,int(fps*seconds)+1):
            if points is None or len(points)<6:reason='Not enough visible object detail; add another box';break
            if direction==-1:
                if frame-step<0:reason="Start of video";break
                cap.set(cv2.CAP_PROP_POS_FRAMES,frame-step)
            ok,image=cap.read()
            if not ok:reason='End of video';break
            nxt=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
            moved,status,_=cv2.calcOpticalFlowPyrLK(gray,nxt,points,None,winSize=(21,21),maxLevel=3)
            if moved is None:reason='Object lost';break
            back,back_status,_=cv2.calcOpticalFlowPyrLK(nxt,gray,moved,None,winSize=(21,21),maxLevel=3)
            if back is None:reason='Object lost';break
            valid=(status.ravel()==1)&(back_status.ravel()==1)&(np.linalg.norm(back-points,axis=2).ravel()<1.5)
            a,b=points[valid],moved[valid]
            if len(a)<6 or len(a)<len(points)*.5:reason='Tracking became uncertain; add another box';break
            affine,inliers=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2)
            if affine is None or inliers.sum()<6 or inliers.mean()<.6:reason='Inconsistent motion; add another box';break
            scale=np.hypot(affine[0,0],affine[1,0])
            if not .9<scale<1.1:reason='Object changed too much; add another box';break
            corners=np.array([[box[0],box[1]],[box[2],box[1]],[box[2],box[3]],[box[0],box[3]]])
            warped=corners@affine[:,:2].T+affine[:,2]
            proposal=np.r_[warped.min(axis=0),warped.max(axis=0)]
            proposal[[0,2]]=np.clip(proposal[[0,2]],0,width);proposal[[1,3]]=np.clip(proposal[[1,3]],0,height)
            if min(proposal[2:]-proposal[:2])<4:reason='Object left the image';break
            results.append([frame+direction*step,*np.round(proposal,2).tolist()]);box=proposal;gray=nxt
            points=b[inliers.ravel()==1].reshape(-1,1,2)
            if step%5==0 or len(points)<20:points=features(gray,box)
        return results,reason
    finally:cap.release()


def apply(track,path,meta,seconds,start_frame=None):
    if track['source'] not in ('manual','merged'):raise ValueError('Add a manual correction before assisted tracking')
    if not track.get('keys'):raise ValueError('Add a starting box first')
    start=max(int(f)for f in track['keys']) if start_frame is None else int(start_frame);box=track['keys'][str(start)]
    boxes,reason=follow(path,start,box,meta['fps'],seconds)
    if not boxes:raise ValueError(reason)
    existing={b[0]:b for b in track.get('tracking_boxes',[]) if b[0]<start}
    existing.update({b[0]:b for b in boxes});track['tracking_boxes']=list(existing.values())
    update_display(track,meta['fps'])
    track['tracking_proposal']=dict(start_frame=start,end_frame=boxes[-1][0],frames=len(boxes),stop_reason=reason,
        method='LK forward/backward consistency + RANSAC affine',needs_review=True,
        note='Assisted boxes can drift; only explicit human keyframes are used for speed measurements.')


def update_display(track,fps):
    from .repository import boxes_from_keys
    if track['source']=='merged':
        track.setdefault('correction_base_boxes',[list(b) for b in track['boxes']])
    boxes={b[0]:b for b in track.get('tracking_boxes',[])}
    boxes.update({b[0]:b for b in boxes_from_keys(track['keys'],fps)})
    if track['source']=='merged':
        track['manual_display_frames']=sorted(f for f in boxes if str(f) not in track['keys'])
        # A correction must not fall back to stale coasted predictions afterward.
        first=min(map(int,track['keys']))
        predicted={int(r['frame'])-1 for r in track.get('observations',[])
                   if any(str(r.get(k,0)).lower() in ('1','true','yes') for k in ('coasted','predicted','interpolated'))}
        track['superseded_prediction_frames']=sorted(f for f in predicted if f>=first)
        base={b[0]:b for b in track['correction_base_boxes'] if not (b[0]>=first and b[0] in predicted)}
        base.update(boxes);boxes=base
        from .gate_speed import observed
        corrections=observed(dict(source='manual',keys=track['keys']))
        rows={int(r['frame']):r for r in track.get('observations',[])}
        rows.update({int(r['frame']):r for r in corrections})
        track['observations']=sorted(rows.values(),key=lambda r:int(r['frame']))
    track['boxes']=sorted(boxes.values(),key=lambda b:b[0])
