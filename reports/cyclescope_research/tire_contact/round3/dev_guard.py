"""Fail closed if a round-three video request is outside the development allowlist."""
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
SPLIT_SHA='d13f875c4cdb8a485a80a1d0fbac2b1c51ba1c1efffddf9c47bb4e8ac58c5c80'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(stream.read()).hexdigest()


def partition():
    manifest=HERE.parent/'split_manifest.json'
    if sha(manifest)!=SPLIT_SHA:
        raise ValueError('Frozen video split fingerprint differs')
    return {r['video_id']:r for r in json.loads(manifest.read_text())['videos'] if r['split']=='development'}


def check(video,allowed):
    if video not in allowed:
        raise PermissionError('Video request is outside frozen development allowlist')


def log(name,config,inputs,git_head=None):
    if git_head is None:
        git_head=subprocess.check_output(['git','-C',str(HERE),'rev-parse','HEAD'],text=True).strip()
    event=dict(time=datetime.now(timezone.utc).isoformat(),run=name,partition_guard='active',
               split_sha256=SPLIT_SHA,git_head=git_head,config=config,
               data_sha256={p.name:sha(p) for p in inputs})
    with (HERE/'runs.jsonl').open('a') as stream:
        stream.write(json.dumps(event)+'\n')


def load():
    sys.path.insert(0,str(HERE.parents[3]))
    from cyclescope.service import invalid_marks
    allowed=partition()
    rows=json.loads((HERE/'physical_marks.json').read_text())
    for r in rows:
        check(r['video'],allowed)
        if r['split']!='development' or r['fold']!=allowed[r['video']]['fold']:
            raise PermissionError('Development fold mismatch')
    # Preserve the original duplicate-line population for diagnostic counts.
    # Other registry matches may not enter development scoring or fitting.
    return allowed,[r for r in rows if r['duplicate_line'] or not invalid_marks.reference_entry(r)]
