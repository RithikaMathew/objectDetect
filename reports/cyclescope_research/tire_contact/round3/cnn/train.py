"""Guarded ImageNet ResNet18 fine-tuning and probability-crossing inference."""
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import resnet18

from dev_guard import HERE,check,sha,SPLIT_SHA
from probability import classifier_predictions


def read(name):
    return json.loads((HERE/name).read_text())


def write(path,value):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,separators=(',',':')))
    tmp.replace(path)


def network(initial):
    model=resnet18(weights=None)
    model.load_state_dict(initial)
    conv=model.conv1
    model.conv1=nn.Conv2d(4,64,kernel_size=7,stride=2,padding=3,bias=False)
    with torch.no_grad():
        model.conv1.weight[:,:3]=conv.weight
        model.conv1.weight[:,3:].zero_()
    model.fc=nn.Linear(512,1)
    return model.cuda().to(memory_format=torch.channels_last)


def prep(x,augment):
    x=x.float().permute(0,3,1,2)/255.
    rgb=x[:,:3]
    line=x[:,3:4]
    if augment:
        n=len(x)
        shape=(n,1,1,1)
        flip=torch.rand(shape,device=x.device)<.5
        rgb=torch.where(flip,rgb.flip((3,)),rgb)
        line=torch.where(flip,line.flip((3,)),line)
        bright=.85+.30*torch.rand(shape,device=x.device)
        contrast=.85+.30*torch.rand(shape,device=x.device)
        rgb=((rgb-.5)*contrast+.5)*bright
        rgb=rgb.clamp(0,1)
    mean=torch.tensor([.485,.456,.406],device=x.device).view(1,3,1,1)
    stdev=torch.tensor([.229,.224,.225],device=x.device).view(1,3,1,1)
    return torch.cat(((rgb-mean)/stdev,(line-.5)*2),axis=1).contiguous(memory_format=torch.channels_last)


def forward(model,features,indexes,amp,augmentation=False):
    with torch.autocast(device_type='cuda',dtype=torch.bfloat16,enabled=amp):
        return model(prep(features[indexes],augmentation)).flatten().float()


def resolve(labels,samples,folds,unit,exclude):
    train=set(unit['train'])
    inner=set(unit['inner_validation'])
    outer=unit['outer_test_fold']
    for v in train:
        check(v,folds)
        if folds[v]==outer:
            raise PermissionError('Outer validation video assigned to training')
    if not inner or not inner<train:
        raise PermissionError('Invalid inner split')
    fit=[];val=[];test=[];in_sample=[]
    target=[]
    for i,s in enumerate(samples):
        r=labels[str(s['mark'])]
        v=s['video']
        check(v,folds)
        d=s['frame']-r['human_frame']
        target.append(float(d>0))
        if folds[v]==outer:
            test.append(i)
        if v not in train:
            continue
        if v not in inner:
            in_sample.append(i)
        if s['stream']=='original' and abs(d)>exclude:
            (val if v in inner else fit).append(i)
    return fit,val,test,in_sample,np.asarray(target,dtype=np.float32)


def fit_one(cfg,unit,samples,features,labels,folds,initial,index,checkpoint_output=None):
    start=time.monotonic()
    seed=unit['seed']
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    rng=np.random.default_rng(seed)
    train,inner,outer,in_sample,target=resolve(labels,samples,folds,unit,cfg['exclusion_frames'])
    if len(set(target[train]))!=2 or len(set(target[inner]))!=2:
        raise ValueError('Both classes required for training and early stopping')
    yt=torch.tensor(target,device='cuda')
    net=network(initial)
    optimizer=torch.optim.AdamW(net.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay'],fused=True)
    amp=torch.cuda.is_bf16_supported()
    bs=cfg['train_batch']
    best=float('inf')
    best_state=None
    patience=0
    history=[]
    # Use a balanced example sample on each epoch. The within-size stopping
    # rule, sample cap, architecture and augmentation remain fixed.
    subsets=[np.asarray(train)[target[train]==k] for k in (0,1)]
    training_caps=min(cfg['samples_per_epoch_cap'],len(train))
    for epoch in range(cfg['max_epochs']):
        net.train()
        selected=np.concatenate([rng.choice(p,training_caps//2,replace=len(p)<training_caps//2) for p in subsets])
        rng.shuffle(selected)
        for batch in range(0,len(selected),bs):
            i=selected[batch:batch+bs]
            if len(i)<2:
                continue
            optimizer.zero_grad(set_to_none=True)
            z=forward(net,features,i,amp,True)
            loss=F.binary_cross_entropy_with_logits(z,yt[i])
            loss.backward()
            optimizer.step()
        net.eval()
        with torch.inference_mode():
            error=torch.cat([F.binary_cross_entropy_with_logits(
                forward(net,features,np.asarray(inner[b:b+bs]),amp),yt[inner[b:b+bs]],reduction='none')
                    for b in range(0,len(inner),bs)]).cpu().numpy()
        actual=target[inner]
        val_loss=float(.5*error[actual==0].mean()+.5*error[actual==1].mean())
        history.append(val_loss)
        if val_loss<best-cfg['min_delta']:
            best=val_loss
            patience=0
            best_state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
            best_epoch=epoch+1
        else:
            patience+=1
        if epoch+1>=cfg['min_epochs'] and patience>=cfg['patience']:
            break
    net.load_state_dict(best_state)
    net.eval()
    if checkpoint_output is not None:
        torch.save(best_state,checkpoint_output)
    def predict(ids):
        with torch.inference_mode():
            p=torch.cat([forward(net,features,np.asarray(ids[b:b+bs]),amp).sigmoid().cpu()
                         for b in range(0,len(ids),bs)]).numpy()
        return classifier_predictions([samples[i] for i in ids],p)
    data=dict(unit=unit,val=predict(outer),train=predict(in_sample),best_epoch=best_epoch,
              inner_balanced_bce=history,training_crops=len(train),training_marks=len({samples[i]['mark'] for i in train}),
              training_videos=len({samples[i]['video'] for i in train}),inner_videos=len(unit['inner_validation']),
              inner_crops=len(inner),outer_crops=len(outer),elapsed_seconds=time.monotonic()-start)
    write(HERE/'outputs'/f'{index}.json',data)
    print(index,unit['size'],unit['fold'],unit['fraction'],best_epoch,len(data['val']),round(data['elapsed_seconds'],1),flush=True)


def main():
    cfg=read('design.json')
    labels=read('labels.json')
    folds=read('development_folds.json')
    plan=read('plan.json')
    block=read('blocks.json')[int(os.environ['SLURM_ARRAY_TASK_ID'])]
    checkpoint=HERE/'resnet18-f37072fd.pth'
    if not sha(checkpoint).startswith(cfg['checkpoint_sha256_prefix']):
        raise ValueError('Pretrained checkpoint mismatch')
    for r in labels.values():
        check(r['video'],folds)
        if r['split']!='development' or r['fold']!=folds[r['video']]:
            raise PermissionError('Label outside frozen development fold')
    samples=sum((read(f'samples_{i}.json') for i in range(3)),[])
    for s in samples:
        check(s['video'],folds)
        if s['video']!=labels[str(s['mark'])]['video']:
            raise PermissionError('Pixel record and label mismatch')
    (HERE/'outputs').mkdir(exist_ok=True)
    (HERE/'run_records').mkdir(exist_ok=True)
    initial=torch.load(checkpoint,map_location='cpu',weights_only=True)
    torch.backends.cudnn.deterministic=True
    torch.backends.cudnn.benchmark=False
    current=None
    frames=None
    for index in block:
        unit=plan[index]
        size=unit['size']
        if (HERE/'outputs'/f'{index}.json').is_file():
            continue
        if current!=size:
            frames=None
            shards=[HERE/f'images_{size}_{i}.npy' for i in range(3)]
            values=np.concatenate([np.load(f,mmap_mode='r') for f in shards])
            if len(values)!=len(samples):
                raise ValueError('Crop arrays and sample metadata disagree')
            frames=torch.from_numpy(values).cuda()
            del values
            current=size
        names=['plan.json','design.json','labels.json','development_folds.json','resnet18-f37072fd.pth',
               *[f'samples_{i}.json' for i in range(3)]]
        write(HERE/'run_records'/f'{index}.json',dict(partition_guard='active',split_sha256=SPLIT_SHA,
              git_head=os.environ['CNN_HEAD'],config=unit,hashes={name:sha(HERE/name) for name in names}))
        fit_one(cfg,unit,samples,frames,labels,folds,initial,index)


if __name__=='__main__':
    main()
