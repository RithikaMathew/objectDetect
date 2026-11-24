"""Isolated real-storage browser fixture. Never writes to the research workspace."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from fastapi import FastAPI
import uvicorn
from cyclescope.service import study
from cyclescope.service.study_routes import router


def prepare(destination):
    repository=Path(__file__).resolve().parents[2]
    _,original=study.audit(repository)
    source_collection=Path(original['clips_run'])
    riders=copy.deepcopy([r for r in original['riders'] if r['stream']=='manual'][:2])
    collection=destination/'vision3/best/test_colonial/exp_results/scale_validation/fixture_clips'
    (collection/'clips').mkdir(parents=True)
    requests=json.loads((source_collection/'requests.json').read_text())
    ids={m['clip_id'] for r in riders for s in r['samples'] for m in s['local_media']}
    rows=[r for r in requests if r['clip_id'] in ids]
    hashes={}
    for row in rows:
        name=row['clip_id']+'.mp4'
        shutil.copyfile(source_collection/'clips'/name,collection/'clips'/name)
        hashes[name]=study.sha(collection/'clips'/name)
    (collection/'requests.json').write_text(json.dumps(rows))
    (collection/'cyclist_clip_index.csv').write_text('fixture\n')
    (collection/'_SUCCESS').write_text(json.dumps(dict(hashes=hashes)))
    inventory=destination/'reports/timing_lines/facility_media/fixture_audit'
    inventory.mkdir(parents=True)
    (inventory/'audit.json').write_text(json.dumps(dict(run_id=inventory.name,clips_run=str(collection),riders=riders)))
    (inventory/'_SUCCESS').write_text(json.dumps(dict(output_hashes={'audit.json':study.sha(inventory/'audit.json')})))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--port',type=int,required=True);args=p.parse_args()
    prepare(args.root)
    app=FastAPI();app.include_router(router(args.root,args.root/'frames'))
    uvicorn.run(app,host='127.0.0.1',port=args.port,log_level='warning')
