"""Compare Track-Based geometry on reviewed pairs. No writes to review jobs."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cyclescope.service import gate_speed, live_speed


def compare(state):
    gate = gate_speed.config(ROOT, state)
    name = (state.get('remote_source') or {}).get('path') or state.get('name') or state['id']
    if not gate or 'baxter' not in str((name,state.get('camera_view_name'),gate.get('name'))).lower():
        return
    meta = state['meta']
    for t in state['tracks']:
        if t.get('cls') != 'cyclist' or t.get('deleted') or t.get('suppressed'):
            continue
        extra = live_speed.display_path(state,t)
        for pair in gate_speed.pairs(gate):
            contacts = gate_speed.pair_track(t,pair).get('speed_contacts') or {}
            if not all(contacts.get(f'{i}_crossing') for i in (0,1)):
                continue
            def estimate(track):
                return live_speed.estimate(track,meta,pair,meta.get('frame_timestamps_s') or [],allow_gap=True)
            before,_,_ = estimate(t)
            updated = dict(t,_display_speed=extra)
            after,notes,reason = estimate(updated)
            positions = live_speed.anchors(updated)
            for i,line in enumerate(pair['lines']):
                mark = contacts[f'{i}_crossing']['frame']
                # Only use the reviewed timestamp for retrospective comparison.
                hit = after.get(i,{})
                frame = hit.get('frame')
                near = min(positions,key=lambda item: abs(item[0]-mark),default=None)
                overlap = None
                if near and abs(near[0]-mark)<=2:
                    x,y,w = near[1]
                    overlap = gate_speed.crossing((x-w/2,y),(x+w/2,y),line,extend=True) is not None
                yield [name,state['id'],t['id'],pair.get('line_offset',0)+i+1,mark,
                       before.get(i,{}).get('frame'),frame,len(before)==2,len(after)==2,
                       None if frame is None else round(frame-mark,3),len(extra),
                       ','.join(hit.get('inferred',[])),overlap,notes.get(i,reason)]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout)
    writer.writerow(['video','job','rider','line','reviewed_frame','old_frame','new_frame',
                     'old_complete','new_complete','error_frames','inferred_frames_available',
                     'inference_at_crossing','box_bottom_touches_extended_line_near_mark','review'])
    count = 0
    for path in sorted((ROOT/'cyclescope/data/jobs').glob('*/state.json')):
        for row in compare(json.loads(path.read_text())):
            writer.writerow(row)
            count += 1
    if not count:
        sys.exit('No Baxter review jobs with paired contacts found.')
    print(f'{count} reviewed crossings compared',file=sys.stderr)
