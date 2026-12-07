"""Diagnose the pilot on its original development folds and crop set."""
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from train_pose import infer
from ultralytics import YOLO


def main():
    records={r['id']:r for r in json.loads((HERE.parent/'experiment_marks.json').read_text())}
    samples=json.loads((HERE.parent/'crop_samples.json').read_text())
    with np.load(HERE.parent/'crops.npz') as crops:
        images=crops['images']
    details={}
    for fold in range(3):
        selected=[i for i,s in enumerate(samples) if records[s['mark']]['fold']==fold]
        model=YOLO(str(HERE.parent/f'pose_runs/fold_{fold}/weights/last.pt'))
        _,detail,_=infer(model,[samples[i] for i in selected],images[selected],records,'cpu',size=64)
        details[fold]=detail
    (HERE/'pilot_diagnostics.json').write_text(json.dumps(details,indent=2)+'\n')


if __name__=='__main__':
    main()
