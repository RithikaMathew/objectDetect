"""Build a portable initial library listing from hash-verified seed records."""
import json
import hashlib
import sys
from pathlib import Path
from orange import LOCAL, workspace, verify_mount
from cyclescope.service import library


def main(group):
    verify_mount(group)
    root=group/'cyclescope-review-v1'
    workspace(root)
    entries={}
    for jid,files in json.loads((root/'initial.json').read_bytes()).items():
        if not jid.isalnum() or len(jid)!=10:
            raise ValueError(jid)
        p=LOCAL/jid/'state.json'
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=files['state.json']:
            raise RuntimeError('Local seed changed for '+jid)
        stamp=p.stat().st_mtime
        entries[jid]=dict(library.summary(json.loads(raw)),modified_at=stamp,uploaded_at=stamp)
    folder=root/'team-list'
    folder.mkdir(exist_ok=True)
    with (folder/'seed.json').open('x') as out:
        json.dump(entries,out)
    print(len(entries),'verified summaries')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
