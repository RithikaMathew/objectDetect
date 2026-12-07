"""Paired development speed summaries with random-review mean and CDF correction."""
from collections import defaultdict
import json,sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT/'b2')]
from dev_guard import load,log
from additions import summarize
from evaluate_experiment import speed_rows

SEED=20261204


def main():
    allowed,raw=load()
    rows=[r for r in raw if r['line'] is not None and not r['duplicate_line']]
    ids={r['id'] for r in rows}
    path=ROOT/'b1_predictions.json'
    models={int(k):v for k,v in json.loads(path.read_text())['hybrid'].items()}
    if not all(k in ids for k in models):
        raise PermissionError('Prediction outside development')
    log('C_group_speed_statement',dict(seed=SEED,review_sizes=[10,20,40,60,80],bootstrap='reviewed videos',draws=2000),
        [path,ROOT/'physical_marks.json'])
    pairs=speed_rows(rows,models)
    fully_automatic=[r for r in pairs if r['automatic'] is not None]
    h=np.array([r['human'] for r in fully_automatic])
    a=np.array([r['automatic'] for r in fully_automatic])
    n=len(h)
    residual=h-a
    rng=np.random.default_rng(SEED)
    draw=rng.permutation(n)
    corrections=[]
    for k in (10,20,40,60,80):
        chosen=draw[:k]
        grid=np.unique(np.r_[a,h[chosen]])
        cdf=np.mean(a[:,None]<=grid,axis=0)
        def med(curve):
            return float(grid[min(np.searchsorted(np.maximum.accumulate(curve),.5),len(grid)-1)])
        adjustments_by_rider={i:(h[i]<=grid).astype(float)-(a[i]<=grid).astype(float) for i in chosen}
        by_video=defaultdict(list)
        for i in chosen:
            by_video[fully_automatic[i]['video']].append(i)
        groups=list(by_video.values())
        weights=np.array([len(g) for g in groups])
        residuals=np.array([residual[g].sum() for g in groups])
        adjustments=np.array([sum(adjustments_by_rider[i] for i in g) for g in groups])
        centered_mean=float(residual[chosen].mean())
        centered_cdf=np.mean(list(adjustments_by_rider.values()),axis=0)
        draws=rng.integers(len(groups),size=(2000,len(groups)))
        denom=weights[draws].sum(axis=1)
        scale=np.sqrt((n-k)/(n-1))
        bootstrap_mean=a.mean()+centered_mean+scale*(residuals[draws].sum(axis=1)/denom-centered_mean)
        adjusted=cdf+centered_cdf
        bootstrap_median=[med(adjusted+scale*(adjustments[d].sum(axis=0)/count-centered_cdf))
                          for d,count in zip(draws,denom)]
        corrections.append(dict(k=k,reviewed_videos=len(groups),mean=float(a.mean()+centered_mean),
            mean_ci=np.quantile(bootstrap_mean,[.025,.975]).tolist(),median=med(adjusted),
            median_ci=np.quantile(bootstrap_median,[.025,.975]).tolist()))
    result=dict(all_human=summarize(pairs,'human'),paired_human=summarize(fully_automatic,'human'),
                uncorrected_automatic=summarize(fully_automatic,'automatic'),corrections=corrections,
                scope='Paired hybrid speeds; random review only. Video bootstrap with finite-population adjustment.')
    (HERE/'group_statement.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
