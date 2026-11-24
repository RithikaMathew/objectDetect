"""Download existing missing review videos; no cluster jobs or inference.

Creates a new collection containing the unchanged excerpts plus checksummed full
review videos. Existing collections and annotations are never overwritten.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import uuid
from cyclescope.service import hipergator as h, study
from pipeline.scale_validation.phase_a import write_csv

ROOT=Path(__file__).resolve().parents[1]


def main():
    audit_folder,inventory=study.audit(ROOT)
    missing=[r for r in inventory['riders'] if r['media_status']!='available']
    if not missing:
        print('No missing review media.');return
    cfg=h.settings(); connection=h.check(cfg)
    if not connection['connected']:raise RuntimeError(connection['message'])
    paths=sorted({r['remote_review_video'] for r in missing})
    code=('import json,hashlib,pathlib\npaths='+repr(paths)+'\nrows=[]\nfor p in paths:\n'
          ' h=hashlib.sha256()\n with open(p,"rb") as f:\n'
          '  for b in iter(lambda:f.read(1048576),b""): h.update(b)\n'
          ' rows.append(dict(path=p,bytes=pathlib.Path(p).stat().st_size,sha256=h.hexdigest()))\nprint(json.dumps(rows))')
    receipt=json.loads(h.ssh(cfg,cfg['python']+' -c '+shlex.quote(code),timeout=60))
    old,rows=study.clip_catalog(ROOT)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=old.parent/stamp;(out/'clips').mkdir(parents=True)
    (out/'remote_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    provenance=json.loads((old/'provenance.json').read_text())
    provenance.update(source_collection=str(old),source_collection_receipt_sha256=study.sha(old/'_SUCCESS'),
        facility_inventory=str(audit_folder),code_sha256=study.sha(__file__),
        action='SCP existing review files; unchanged excerpts hard-linked or copied; no jobs/inference')
    (out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    try:
        hashes={}
        for row in rows:
            source=old/'clips'/(row['clip_id']+'.mp4');destination=out/'clips'/source.name
            try:os.link(source,destination)
            except OSError:shutil.copyfile(source,destination)
            actual=study.sha(destination)
            if actual!=json.loads((old/'_SUCCESS').read_text())['hashes'][source.name]:raise ValueError('Existing excerpt hash mismatch')
            hashes[source.name]=actual
        def download(item):
            key=Path(item['path']).stem; name=key+'_full_review.mp4';dest=out/'clips'/name
            h.copy(cfg,item['path'],str(dest),download=True)
            if dest.stat().st_size!=item['bytes'] or study.sha(dest)!=item['sha256']:raise ValueError('Downloaded video hash mismatch: '+key)
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                '-show_entries','stream=duration','-of','json',str(dest)],text=True))
            duration=float(probe['streams'][0]['duration'])
            riders=[r for r in missing if r['remote_review_video']==item['path']]
            print('Verified '+name,flush=True)
            return dict(clip_id=key+'_full_review',source_clip=key,site=riders[0]['site'],source_video=item['path'],
                start_s=0,end_s=duration,encounter_ids=[r['encounter_id'] for r in riders],
                time_basis='Original review-video playback offsets; burned-in camera clock unverified',
                purpose='Missing automatic-track facility review; source review video downloaded unchanged',
                expected_observations=[dict(encounter_id=r['encounter_id'],start_s=min(p['review_offset_s'] for p in r['samples']),
                                            end_s=max(p['review_offset_s'] for p in r['samples'])) for r in riders])
        with ThreadPoolExecutor(max_workers=2) as pool:
            for row in pool.map(download,receipt):
                rows.append(row);hashes[row['clip_id']+'.mp4']=study.sha(out/'clips'/(row['clip_id']+'.mp4'))
        (out/'requests.json').write_text(json.dumps(rows,indent=2)+'\n')
        write_csv(out/'cyclist_clip_index.csv',rows)
        (out/'_SUCCESS').write_text(json.dumps(dict(clips=len(rows),hashes=hashes,inference=False,
            remote_jobs_submitted=0,source_collection=str(old),downloaded_files=len(receipt),
            receipt_sha256=study.sha(out/'remote_receipt.json')),indent=2)+'\n')
        print(out,flush=True)
    except Exception as exc:
        (out/'_FAILED').write_text(json.dumps(dict(reason=str(exc)),indent=2)+'\n');raise


if __name__=='__main__':main()
