"""Refit the existing nested development hybrid and verify the recorded OOF predictions."""
import contextlib
import hashlib
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
R3=HERE.parent/'round3'
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT),str(HERE.parent),str(R3)]
import b1_models


def main():
    written={}
    b1_models.write=lambda name,content:written.update({name:content})
    b1_models.log=lambda *args,**kwargs:None
    with contextlib.redirect_stdout(sys.stderr):
        b1_models.main()
    stored=(R3/'b1_predictions.json').read_bytes()
    original=json.loads(stored)['hybrid']
    fresh=written['b1_predictions.json']['hybrid']
    fresh={str(k):v for k,v in fresh.items()}
    assert original.keys()==fresh.keys()
    assert all(original[k]['hybrid_source']==p['hybrid_source'] and
               math.isclose(original[k]['frame'],p['frame'],rel_tol=0,abs_tol=1e-6)
               for k,p in fresh.items())
    report=dict(fold_regularization=written['b1_models.json']['ridge_by_fold'],
        frame_predictions=len(fresh),max_frame_difference=max(abs(original[k]['frame']-p['frame']) for k,p in fresh.items()),
        original_prediction_sha256=hashlib.sha256(stored).hexdigest())
    (HERE/'hybrid_refit_verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    main()
