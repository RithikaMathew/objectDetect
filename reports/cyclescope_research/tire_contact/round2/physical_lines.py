"""Create research-only physical IDs with temporal order stored separately."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from prepare_experiment import CFG, signed


def main():
    rows=json.loads((HERE.parent/'experiment_marks.json').read_text())
    geometry={v['video']:v['lines'] for kind in ('local','remote')
              for v in json.loads((HERE/f'{kind}_requests.json').read_text())}
    groups=defaultdict(list)
    for row in rows:
        lines=np.array(geometry[row['video']])
        low=float(lines[:,:,1].min())
        high=float(lines[:,:,1].max())
        y_mid=(low+high)/2
        def x_at(line,y):
            a,b=line
            return a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
        ordering=sorted(range(2),key=lambda i:x_at(lines[i],y_mid))
        left,right=lines[ordering]
        distances=[abs(signed(row['point'],line)) for line in (left,right)]
        nearest=int(np.argmin(distances))
        row['previous_geometry_line']=row['line']
        row['physical_line_distances_px']=distances
        row['physical_line_status']='assigned'
        if min(x_at(right,y)-x_at(left,y) for y in (low,high))<=0:
            row['physical_line_status']='lines_cross_in_calibrated_span'
        elif min(distances)>CFG['max_click_line_distance_px']:
            row['physical_line_status']='far_from_both'
        elif abs(distances[0]-distances[1])<CFG['min_line_distance_margin_px']:
            row['physical_line_status']='ambiguous_distance'
        row['line']=nearest if row['physical_line_status']=='assigned' else None
        row['physical_line_id']=None if row['line'] is None else row['line']+1
        if row['line'] is not None:
            row['physical_line_geometry']=lines[ordering[nearest]].tolist()
        if row['line'] is not None and ordering[nearest]!=row['previous_geometry_line']:
            raise ValueError('Crop geometry differs from the nearest physical line; rebuild requests')
        groups[row['video'],row['track']].append(row)
    for group in groups.values():
        ordered=sorted(group,key=lambda r:r['human_frame'])
        unique_frames=len({r['human_frame'] for r in group})==len(group)
        for index,row in enumerate(ordered,1):
            row['crossing_order']=index if len(group)>1 and unique_frames else None
            # Duplicate clicks can have a clear physical line, while the intended pair remains ambiguous.
            if row['duplicate_line']:
                row['physical_line_status']='duplicate_clicks_same_physical_line'
    (HERE/'physical_marks.json').write_text(json.dumps(rows,indent=2)+'\n')
    fields=['id','site','video','track','split','human_frame','point','stored_line','physical_line_id',
            'crossing_order','physical_line_status','physical_line_distances_px']
    for name,items in [('physical_line_assignments.csv',rows),
                       ('line_review_queue.csv',[r for r in rows if r['physical_line_status']!='assigned'])]:
        with (HERE/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore')
            writer.writeheader()
            writer.writerows(dict(r,stored_line=r['stored_line']+1) for r in items)


if __name__=='__main__':
    main()
