"""Score the unfitted Track-Based Speed method against development marks."""
from collections import defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from cyclescope.service import gate_speed, invalid_marks, live_speed, speed_method_results, speed_methods

R3=speed_methods.RESEARCH/'round3'
sys.path.insert(0,str(R3))
from dev_guard import check, load


def main():
    allow,marks=load()
    groups=defaultdict(lambda:defaultdict(list))
    for row in marks:
        if row['line'] is not None and not row['duplicate_line'] and not invalid_marks.reference_exposure(row['video'],{'id':row['track']}):
            groups[row['video']][row['track']].append(row)
    pairs={(r['video'],r['track']):r for r in speed_method_results.development_pairs()}
    output={}
    for video,group in groups.items():
        check(video,allow)
        folder=ROOT/'cyclescope/data/jobs'/video
        state=json.loads((folder/'state.json').read_text())
        meta=state['meta']
        gate=gate_speed.config(ROOT,state)
        if not gate or len(gate.get('lines',[]))!=2:
            raise ValueError(f'Missing timing gate for {video}')
        order=speed_methods.physical_order(gate['lines'])
        pts=speed_methods.playback_pts(meta,folder)
        tracks={t['id']:t for t in state['tracks']}
        output[video]={}
        for tid,refs in group.items():
            track=tracks.get(tid)
            start=perf_counter()
            hits,notes,reason=live_speed.estimate(track,meta,gate,pts,allow_gap=True) if track else ({},{},'Track unavailable')
            runtime_ms=(perf_counter()-start)*1000
            ref=pairs.get((video,tid))
            # Apply the frozen comparison's common clock for corresponding paired errors.
            _,mph,clock=speed_methods.pair_clock(list(hits.values()),meta,gate.get('distance_feet'),
                                                  bool(ref and ref['clock']!='playback PTS'))
            output[video][str(tid)]=dict(mph=mph, clock=clock, runtime_ms=runtime_ms,
                box_source='corrected' if track and (track.get('keys') or track.get('source')=='manual') else 'original',
                crossings={str(order.index(slot)+1):hit for slot,hit in hits.items()},notes=notes,
                reason=reason or ('Missing or ambiguous crossing' if len(hits)<2 else 'No usable elapsed time or gate distance' if mph is None else None))
    dest=Path(__file__).with_name('track_based_development.json')
    dest.write_text(json.dumps(dict(provenance='Development-only deterministic geometry on saved tracks',
        source_sha256=speed_methods.digest(Path(live_speed.__file__)),videos=output),indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
