"""Freeze video groups, inner validation splits, and a packed neural Slurm plan."""
from collections import defaultdict
import hashlib,json,random,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log,check

def main():
    allowed,labels=load()
    records={r['id']:r for r in labels if not r['duplicate_line'] and r['line'] is not None}
    old=json.loads((ROOT/'b2/plan.json').read_text())
    cfg=json.loads((HERE/'design.json').read_text())
    requests=json.loads((ROOT/'gate_c/requests.json').read_text())
    media=[]
    useful=defaultdict(set)
    for v in requests:
        check(v['video'],allowed)
        if v['fold']!=allowed[v['video']]['fold']:
            raise PermissionError('Video has wrong fold')
        v={k:v[k] for k in ('video','fold','size','frames','remote','crops')}
        for s in v['crops']:
            if records[s['mark']]['video']!=v['video']:
                raise PermissionError('Unknown mark or video mismatch')
            offset=s['frame']-records[s['mark']]['human_frame']
            if s['stream']=='original' and abs(offset)>cfg['exclusion_frames']:
                useful[v['video']].add(offset>0)
        media.append(v)
    output=[]
    for i,u in enumerate(old):
        selected=set(u['train'])
        fold=u['fold']
        for v in selected:
            check(v,allowed)
            assert allowed[v]['fold']!=fold
        candidates=sorted(v for v in selected if len(useful[v])==2)
        rng=random.Random(cfg['seed']+i)
        rng.shuffle(candidates)
        n=min(max(1,round(len(candidates)*cfg['inner_validation_fraction'])),len(candidates)-1)
        if n<1:
            raise ValueError(f'Inner validation requires two label-bearing videos: plan {i}')
        validation=candidates[:n]
        for size in ([96,128] if u['fraction']==1 else [cfg['learning_curve_size']]):
            output.append(dict(**u,size=size,inner_validation=validation,outer_test_fold=fold))
    (HERE/'plan.json').write_text(json.dumps(output,indent=2)+'\n')
    (HERE/'requests.json').write_text(json.dumps(media,separators=(',',':'))+'\n')
    (HERE/'development_folds.json').write_text(json.dumps({v:r['fold'] for v,r in allowed.items()})+'\n')
    (HERE/'labels.json').write_text(json.dumps({i:{k:r[k] for k in ('id','video','fold','human_frame','split')}
        for i,r in records.items()},separators=(',',':'))+'\n')
    # Share one GPU among three independent fits. All outputs are separate.
    blocks=[list(range(i,min(i+3,len(output)))) for i in range(0,len(output),3)]
    (HERE/'blocks.json').write_text(json.dumps(blocks)+'\n')
    log('CNN_frozen_plan',dict(seed=cfg['seed'],fits=len(output),holdout_used=False),
        [HERE/n for n in ('plan.json','requests.json','labels.json','design.json')]+[ROOT/'b2/plan.json'])
    print(len(output),'fits in',len(blocks),'array tasks')

if __name__=='__main__':
    main()
