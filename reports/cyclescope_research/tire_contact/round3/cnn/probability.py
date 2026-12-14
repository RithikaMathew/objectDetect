"""Classifier A crossing extractor, copied unchanged for the cluster worker."""
from collections import defaultdict
import numpy as np
from scipy.ndimage import median_filter
from prepare_experiment import supported_crossing

def classifier_predictions(samples, probability):
    grouped=defaultdict(list)
    for row,p in zip(samples,probability):
        grouped[row['mark']].append((row['frame'],row['pts'],p,row['box_origin']))
    result={}
    for key,rows in grouped.items():
        rows.sort()
        if len(rows)<5:
            continue
        frames=np.array([r[0] for r in rows])
        raw=np.array([r[2] for r in rows])
        values=median_filter(raw,size=3,mode='nearest')
        # A direction reversal or multiple up-crossings is an abstention.
        if np.median(values[-3:])<=np.median(values[:3]):
            continue
        frame,gap=supported_crossing(frames,values-.5,1,gap_limit=3)
        if frame is None:
            continue
        left=max(i for i,f in enumerate(frames) if f<=frame)
        right=min(left+1,len(rows)-1)
        a,b=rows[left],rows[right]
        pts=(a[1]+(frame-a[0])/(b[0]-a[0])*(b[1]-a[1])
             if a[1] is not None and b[1] is not None and b[0]>a[0] else None)
        residual=float(np.median(abs(values-raw)))
        strength=float(np.quantile(values,.9)-np.quantile(values,.1))
        estimated=sum(r[3]!='saved' for r in (a,b))
        score=strength/(gap*(1+5*residual+estimated*.25))
        result[key]=dict(frame=frame,pts=pts,score=score,bracket=gap,residual=residual)
    return result
