#!/usr/bin/env python3
"""Hypothetical scale factors applied to saved mph; not inferred scale or confidence intervals."""
import argparse
import csv
import json
from pathlib import Path

def scenarios(rows,factors=(.5,.75,1,1.25,1.5)):
 out=[]
 for row in rows:
  if row['estimator']!='legacy_replay_exploratory_transfer' or row['speed_mph'] is None:continue
  for factor in factors:
   if factor<=0:raise ValueError('Positive factors required')
   out.append(dict(clip_key=row['clip_key'],site=row['site'],encounter_id=row['encounter_id'],base_conditional_mph=row['speed_mph'],hypothetical_scale_factor=factor,
    scenario_mph=row['speed_mph']*factor,scenario_basis='user-requested hypothetical multiplicative sensitivity; factors are NOT measured or probability bounds',
    baseline='learned mapping with historical full-frame support transfer; physically unvalidated',
    interpretation='If every mapped distance were multiplied by this factor, speed would scale linearly. Perspective/plane errors can vary spatially; this cannot validate them.',
    usable_as_calibration=False,usable_as_near_miss_clearance=False))
 return out

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 rows=scenarios(json.loads((a.run/'data.json').read_text())['tables']['Speeds'])
 with a.out.open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
