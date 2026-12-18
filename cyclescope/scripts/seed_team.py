"""Owner-only additive migration of review settings after the original seed."""
from orange import LOCAL, ROOT, copy_verified, verify_mount, workspace
import json
import sys
from pathlib import Path


def sources():
    for name in ('camera_regions.json', 'timing_gates.json', 'invalid_marks.json', 'speed_methodologies.json'):
        yield ROOT/'cyclescope/config'/name, Path('config')/name
    for pattern in ('ground-planes/**/*.json', 'calibrations/**/*.json',
                    'jobs/*/research/independent/**/*.json', 'jobs/*/blind-speed-references/**/*.json'):
        for src in LOCAL.parent.glob(pattern):
            yield src, src.relative_to(LOCAL.parent)
    base = ROOT/'reports/timing_lines'
    for pattern in ('protocol/**/*.json','gate_reviews/*/reviews/**/*.json','facility_media/*/labels/**/*.json'):
        for src in base.glob(pattern):
            yield src, Path('sessions')/src.relative_to(base)


def main(group):
    verify_mount(group)
    root = group/'cyclescope-review-v1'
    workspace(root)
    receipt = root/'team-v1.json'
    if receipt.exists():
        sys.exit('Team settings already initialized.')
    lock = root/'.team-seed'
    lock.mkdir()
    try:
        files = {}
        for src, rel in sources():
            dest = root/rel
            if src.is_symlink() or dest.resolve()!=dest:
                raise ValueError(rel)
            if rel.parts[0]=='jobs' and not (root/'jobs'/rel.parts[1]/'state.json').exists():
                dest = root/'sessions'/'archived'/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            files[str(dest.relative_to(root))] = copy_verified(src,dest)
        tmp = lock/'receipt'
        tmp.write_text(json.dumps(files,indent=2))
        tmp.rename(receipt)
        print(len(files),'settings and session files verified')
    finally:
        lock.rmdir()


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
