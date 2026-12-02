import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from tools import submit_quarter_metadata as submitter
from tools import queue_positive_cyclist_quarters as quarters


def payload(tmp_path,n=4):
    code=tmp_path/'code.zip';code.write_bytes(b'fixture');jobs=[]
    for i in range(n):
        d=tmp_path/str(i);d.mkdir();template=d/'job.slurm.template';template.write_text('#!/bin/bash\nset -euo pipefail\n')
        jobs.append(dict(website_job_id=str(i),remote_directory=str(d),source_path=str(tmp_path/'missing_source.mp4'),template=str(template)))
    return dict(jobs=jobs,code_path=str(code))


def test_metadata_submission_has_two_chains_and_idempotent_receipts(tmp_path,monkeypatch):
    p=payload(tmp_path);calls=[];monkeypatch.setattr(submitter.signal,'signal',lambda *a:None)
    def sbatch(args,**kwargs):
        calls.append(args);return SimpleNamespace(returncode=0,stdout=str(100+len(calls))+'\n',stderr='')
    monkeypatch.setattr(submitter.subprocess,'run',sbatch)
    result=submitter.submit_all(p)
    assert [r['dependency'] for r in result]==[None,None,'101','102']
    assert len(calls)==4
    assert '#SBATCH --dependency=afterany:101' in (tmp_path/'2/job.slurm').read_text()
    assert submitter.submit_all(p)==result and len(calls)==4
    assert all(c[0]=='sbatch' for c in calls)


def test_interrupted_submission_recovers_receipts_without_resubmitting(tmp_path,monkeypatch):
    p=payload(tmp_path);calls=[];monkeypatch.setattr(submitter.signal,'signal',lambda *a:None)
    def sbatch(args,**kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=1 if len(calls)==3 else 0,stdout=str(100+len(calls))+'\n',stderr='temporary submission limit')
    monkeypatch.setattr(submitter.subprocess,'run',sbatch)
    with pytest.raises(RuntimeError,match='temporary submission limit'):submitter.submit_all(p)
    assert (tmp_path/'0/slurm.id').read_text().strip()=='101'
    out=submitter.submit_all(p)
    assert [r['slurm_job_id'] for r in out]==['101','102','104','105']
    assert len(calls)==5


def test_missing_west_orange_intervals_remain_explicit_and_not_redistributed(tmp_path):
    m=quarters.build_manifest('West Orange Path')
    assert m['total_study_bicycles']==109
    assert len(m['intervals'])==55 and len(m['unavailable_intervals'])==18
    assert m['selected_study_bicycles']==81 and m['unavailable_study_bicycles']==28
    last=m['intervals'][-1]['source_path'];availability=tmp_path/'durations.json'
    availability.write_text(json.dumps({'sources':[{'path':last,'duration_s':450}]}))
    checked=quarters.build_manifest('West Orange Path',availability)
    assert len(checked['intervals'])==52 and len(checked['unavailable_intervals'])==21
    assert checked['selected_study_bicycles']==76 and checked['unavailable_study_bicycles']==33
    assert sum(r['source_coverage']=='partial'for r in checked['intervals'])==1
