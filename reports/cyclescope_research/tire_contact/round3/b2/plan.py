"""Freeze nested video subsets and stage only development records."""
import json
from pathlib import Path
import sys
import random
import math

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from dev_guard import load,log
allow,rows=load()
cfg=json.loads((HERE/'design.json').read_text())
rows={r['id']:r for r in rows if r['line'] is not None and not r['duplicate_line']}
videos={v:m['fold'] for v,m in allow.items()}
known={s['mark'] for s in json.loads((HERE.parent/'crop_samples.json').read_text()) if s['mark'] in rows and s['frame']==rows[s['mark']]['human_frame']}
fit_videos={rows[k]['video'] for k in known}
experiments=[]
for fold in range(3):
    candidates=sorted(v for v,f in videos.items() if f!=fold)
    for j in range(cfg['subsets_below_full']):
        rng=random.Random(cfg['seed']+fold*100+j)
        shuffled=rng.sample(candidates,len(candidates))
        # Ensure the smallest nested subset has a pose label, without inspecting validation.
        if not set(shuffled[:math.ceil(len(shuffled)*.1)])&fit_videos:
            k=next(i for i,v in enumerate(shuffled) if v in fit_videos)
            shuffled[0],shuffled[k]=shuffled[k],shuffled[0]
        for size in cfg['fractions'][:-1]:
            selected=sorted(shuffled[:math.ceil(len(shuffled)*size)])
            experiments.append(dict(fold=fold,fraction=size,rep=j,seed=cfg['seed']+j%3,train=selected))
    for rep,seed in enumerate(cfg['pose_seeds_full']):
        experiments.append(dict(fold=fold,fraction=1.,rep=rep,seed=seed,train=candidates))
(HERE/'plan.json').write_text(json.dumps(experiments,indent=2)+'\n')
(HERE/'development_folds.json').write_text(json.dumps(videos,indent=2)+'\n')
log('B2_frozen_design',cfg,[HERE/'design.json',HERE/'plan.json',HERE.parent/'physical_marks.json',HERE.parent/'crop_samples.json'])
