"""Export one already specified 128 px development-fold training recipe."""
import json
import torch
import numpy as np
import train_live as t

config=t.read('design.json')
plan=t.read('plan.json')
index,unit=next((i,u) for i,u in enumerate(plan) if
                (u['size'],u['fraction'],u['fold'],u['seed'])==(128,1,0,20261204))
labels=t.read('labels.json')
folds=t.read('development_folds.json')
rows=sum((t.read(f'samples_{i}.json') for i in range(3)),[])
assert all(r['split']=='development' and r['video'] in folds for r in labels.values())
assert all(r['video'] in folds and labels[str(r['mark'])]['video']==r['video'] for r in rows)
assert all(folds[v]!=unit['fold'] for v in unit['train'])
initial=torch.load(t.HERE/'resnet18-f37072fd.pth',map_location='cpu',weights_only=True)
frames=torch.from_numpy(np.concatenate([np.load(t.HERE/f'images_128_{i}.npy') for i in range(3)])).cuda()
torch.backends.cudnn.deterministic=True
torch.backends.cudnn.benchmark=False
t.write=lambda *args: None
t.fit_one(config,unit,rows,frames,labels,folds,initial,index,checkpoint_output='live-resnet18-128.pt')
(t.HERE/'live-resnet18-receipt.json').write_text(json.dumps(dict(run=index,unit=unit,checkpoint=t.sha(t.HERE/'live-resnet18-128.pt'))))
