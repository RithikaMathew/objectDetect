"""Audit saved media review states without scoring or changing any job."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from cyclescope.service import gate_speed, speed_warnings


def main():
    with (HERE.parent/'video_manifest.csv').open() as stream:
        manifest = list(csv.DictReader(stream))
    rows = []
    counts = dict(videos=0, tracks=0, pairs=0, speeds=0)
    for video in manifest:
        path = ROOT/video['playback_path']
        state = json.loads(path.with_name('state.json').read_text())
        meta = state['meta']
        gate = gate_speed.config(ROOT,state)
        counts['videos'] += 1
        for track in state['tracks']:
            if track.get('cls')!='cyclist':
                continue
            tid = str(track['id'])
            active = not (track.get('deleted') or track.get('suppressed'))
            marks = track.get('speed_contacts') or {}
            override = state.get('speed_overrides',{}).get(tid)
            speed = (state.get('analysis') or {}).get('speeds',{}).get(tid,{})
            mph = override.get('mph') if override else speed.get('median_mph')
            counts['tracks'] += 1
            counts['pairs'] += all(key in marks for key in ('0_crossing','1_crossing'))
            counts['speeds'] += mph is not None
            result = speed_warnings.assess(marks,meta,gate,mph)
            if not result['issues']:
                continue
            rows.append(dict(site=video['site'],video=video['video_id'],track=tid,object_class=track['cls'],active=active,
                slot_1_frame=(marks.get('0_crossing') or {}).get('frame'),
                slot_2_frame=(marks.get('1_crossing') or {}).get('frame'),
                saved_mph=mph,saved_source='reviewed_override' if override else speed.get('source'),
                pair_mph=result['pair_mph'],elapsed_s=result['pair_elapsed_s'],clock=result['clock'],
                warnings='; '.join(issue['code'] for issue in result['issues'])))
    assert counts['videos']==153
    with (HERE/'saved_speed_review_queue.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (HERE/'sweep_counts.json').write_text(json.dumps(dict(counts,flagged=len(rows),flagged_videos=len({r['video'] for r in rows})),indent=2)+'\n')


if __name__=='__main__':
    main()
