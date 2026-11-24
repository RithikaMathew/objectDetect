"""Conditional paired method agreement, requiring explicit rider/window matching.

Input CSV: gate_id, method, cluster_id, mapping_mph, gate_mph,
rider_matching, measurement_window_matching, distance_status. No matches inferred.
"""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid
import numpy as np
from cyclescope.service.study import sha, finite


def summarize(rows):
    groups=defaultdict(lambda:defaultdict(list)); excluded=[]
    for i,r in enumerate(rows,2):
        if r.get('rider_matching')!='full' or r.get('measurement_window_matching')!='full':
            excluded.append(dict(source_csv_row=i,reason='Full rider and measurement-window matches required'));continue
        try:
            a,b=finite(float(r['mapping_mph'])),finite(float(r['gate_mph']))
            if a<0 or b<=0:raise ValueError('Positive gate speed and nonnegative mapping speed required')
            key=(r['gate_id'],r['method'],r['distance_status'])
            if not all(key) or not r['cluster_id']:raise ValueError('Gate, method, cluster and distance status required')
        except (ValueError,KeyError,TypeError) as exc:
            excluded.append(dict(source_csv_row=i,reason=str(exc)));continue
        groups[key][r['cluster_id']].append((a,b))
    summary=[]
    for (gate,method,distance),clusters in groups.items():
        # Each overlapping-rider cluster has one mean in descriptive agreement.
        means=np.array([np.mean(v,axis=0) for v in clusters.values()]); differences=means[:,0]-means[:,1]
        n=len(means); bias=float(differences.mean()); sd=float(differences.std(ddof=1)) if n>=2 else None
        summary.append(dict(gate_id=gate,method=method,distance_status=distance,rider_clusters=n,
            paired_riders=sum(len(v) for v in clusters.values()),cluster_mean_difference_mph=bias,
            difference_SD_mph=sd,lower_agreement_mph=bias-1.96*sd if sd is not None else None,
            upper_agreement_mph=bias+1.96*sd if sd is not None else None,
            cluster_mean_ratio=float(np.mean(means[:,0]/means[:,1])),
            status='descriptive_small_sample' if n>=2 else 'insufficient_clusters_for_limits',
            note='Cluster-mean Bland–Altman summary; normal-difference approximation, unstable at small N. Conditional on entered gate distance and supplied correspondence evidence; not an accuracy or scale correction.'))
    return dict(agreement=summary,excluded=excluded,scale_correction=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pairs',type=Path);a=p.parse_args()
    with a.pairs.open() as f:result=summarize(list(csv.DictReader(f)))
    out=Path('reports/timing_lines/gate_agreement')/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    (out/'agreement.json').write_text(json.dumps(dict(result,input_sha256=sha(a.pairs),code_sha256=sha(__file__)),indent=2)+'\n')
    print(out/'agreement.json')


if __name__=='__main__':main()
