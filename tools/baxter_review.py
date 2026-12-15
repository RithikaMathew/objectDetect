"""Run python tools/baxter_review.py from a checkout containing local review jobs."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cyclescope.service import gate_speed, live_speed


def rows(state):
    gate = gate_speed.config(ROOT, state)
    video = (state.get('remote_source') or {}).get('path') or state.get('name') or state['id']
    if 'baxter' not in ' '.join(str(x) for x in (
            video, state.get('camera_view_name'), (gate or {}).get('name'))).lower():
        return
    if not gate:
        print(f"No gate for {video}", file=sys.stderr)
        return
    meta = state['meta']
    for track in state.get('tracks', []):
        if track.get('cls') != 'cyclist' or track.get('deleted') or track.get('suppressed'):
            continue
        frames = sorted(b[0] for b in track.get('boxes', []))
        for pair in gate_speed.pairs(gate):
            subject = gate_speed.pair_track(track, pair)
            contacts = subject.get('speed_contacts') or {}
            hits, notes, reason = live_speed.estimate(
                subject, meta, pair, meta.get('frame_timestamps_s') or [], allow_gap=True)
            for i, line in enumerate(pair['lines']):
                mark = contacts.get(f'{i}_crossing', {}).get('frame')
                issue = ''
                if not frames:
                    issue = 'No saved boxes'
                elif mark is not None and frames[0] > mark:
                    issue = f'Path begins {frames[0]-mark} frames late'
                elif mark is not None and frames[-1] < mark:
                    issue = f'Path ends {mark-frames[-1]} frames early'
                elif mark is not None and not any(abs(f-mark) <= 2 for f in frames):
                    issue = 'Gap near reviewed contact'
                elif i not in hits or i in notes:
                    issue = notes.get(i) or reason or 'No unique box crossing'
                if issue:
                    yield [video, state['id'], track['id'], pair.get('pair_id') or 'primary',
                           i+1, 'left' if sum(p[0] for p in line) < meta['width'] else 'right',
                           mark, frames[0] if frames else None, frames[-1] if frames else None,
                           track.get('source'), issue]


if __name__ == '__main__':
    jobs = sorted((ROOT/'cyclescope/data/jobs').glob('*/state.json'))
    if not jobs:
        sys.exit('No local CycleScope review jobs found.')
    writer = csv.writer(sys.stdout)
    writer.writerow(['video','job','rider','pair','line','side','reviewed_frame',
                     'first_box','last_box','source','review_reason'])
    for path in jobs:
        writer.writerows(rows(json.loads(path.read_text())))
