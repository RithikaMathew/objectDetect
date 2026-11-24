#!/usr/bin/env python3
"""Evidence gate for one independent along-road length check, never fit a homography."""
import argparse
import json
from pathlib import Path
import numpy as np

def check(evidence,H):
 requirements=('exact_camera_pin','segment_matches_2019','same_visible_endpoints','same_rider_plane','perspective_mapping_trusted','independent_measurement')
 missing=[k for k in requirements if (not evidence.get(k) if k=='exact_camera_pin' else evidence.get(k) is not True)]
 for k in ('source','plane','image_points','length_m','length_uncertainty_m','endpoint_uncertainty_note'):
  if evidence.get(k) is None or evidence.get(k)=='':missing.append(k)
 if missing:return dict(status='unavailable',missing=missing,value=None,ratio=None,reason='Unmatched geometry must not be converted to a camera scale')
 points=np.asarray(evidence['image_points'],float);H=np.asarray(H,float)
 if points.shape!=(2,2) or H.shape!=(3,3) or not np.isfinite(points).all() or not np.isfinite(H).all():raise ValueError('Two finite image endpoints and finite H required')
 q=np.c_[points,np.ones(2)]@H.T
 if np.any(np.abs(q[:,2])<1e-9):raise ValueError('Singular projection')
 xy=q[:,:2]/q[:,2,None];learned=float(np.linalg.norm(xy[1]-xy[0]));length=float(evidence['length_m']);unc=float(evidence['length_uncertainty_m'])
 if length<=0 or unc<0 or not np.isfinite([length,unc]).all():raise ValueError('Invalid measured distance/uncertainty')
 return dict(status='conditional_check',source_class='measured_geometry',plane=evidence['plane'],learned_length_m=learned,measured_length_m=length,
  measured_length_uncertainty_m=unc,ratio_learned_to_measured=learned/length,disagreement_flag=abs(learned/length-1)>.15,
  ratio_uncertainty=None,uncertainty_note='Measured-distance uncertainty alone is insufficient; mapped endpoint and learned-H uncertainty not independently quantified.',
  note='One along-road length consistency check conditional on trusted perspective; no lateral clearance or homography validation. No automatic scale correction.')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('--calibration',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 r=check(json.loads(a.evidence.read_text()),json.loads(a.calibration.read_text())['H']);a.out.mkdir(parents=True,exist_ok=False)
 (a.out/'geometry.json').write_text(json.dumps(r,indent=2,allow_nan=False));(a.out/('_FAILED' if r['status']=='unavailable' else '_SUCCESS')).write_text(json.dumps(r,indent=2))
 print(a.out/'geometry.json')
if __name__=='__main__':main()
