"""Export protocol events as crossing/passage/gate/scan CSVs, with reliability checks.

No rider-to-speed matches are inferred. V-A method agreement remains unavailable
until the same rider AND measurement window are explicitly matched.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid
from collections import defaultdict
from cyclescope.service import study
from pipeline.scale_validation.phase_a import write_csv

ROOT=Path(__file__).resolve().parents[1]


def export(root=ROOT):
    root=Path(root); run,clips=study.clip_catalog(root)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=root/'reports/timing_lines/protocol_exports'/stamp;out.mkdir(parents=True,exist_ok=False)
    crossings=[];passages=[];gates=[];scans=[];clocks=[];hashes={};pairs=defaultdict(list)
    for clip in clips:
        base=study.protocol_folder(root,run.name,clip['clip_id'])
        for folder in sorted(base.glob('*')):
            if not folder.is_dir():continue
            data=study.protocol_read(root,run.name,clip['clip_id'],folder.name)
            for path in folder.glob('*.json'):hashes[str(path)]=study.sha(path)
            shared=dict(clip=clip['clip_id'],source_clip=clip['source_clip'],session=folder.name)
            for gate in data['gates'].values():gates.append(dict(shared,**gate))
            for scan in data['scans']:scans.append(dict(shared,**scan))
            for clock in data['clocks']:clocks.append(dict(shared,**clock))
            for p in data['passages'].values():
                definition=p['gate_definition']
                passages.append(dict(shared,**p))
                for c in p['crossings']:
                    crossings.append(dict(shared,passage=p['passage_id'],gate_id=p['gate_id'],
                        gate_key={k:definition[k] for k in ('site','camera_session','facility','lane','direction','gate_id')},
                        reference_point=p['reference_point'],rider_cluster=p['rider_cluster'],saw_draft=p['saw_draft'],
                        saw_proposals=p.get('saw_proposals',False),annotator=p['annotator'],ts=p['ts'],**c))
                    key=(clip['clip_id'],p['gate_id'],p['passage_id'],c['line'],p['reference_point'])
                    pairs[key].append(dict(session=folder.name,t_cross=c['t_cross'],pts_bracket=[c['t_before'],c['t_after']],
                                          gate_definition=definition))
    reliability=[]
    for key,rows in pairs.items():
        for i,a in enumerate(rows):
            for b in rows[i+1:]:
                if a['session']==b['session']:continue
                keys=('site','camera_session','facility','lane','direction','gate_id','lines','distances')
                same=all(a['gate_definition'][k]==b['gate_definition'][k] for k in keys)
                reliability.append(dict(clip=key[0],gate_id=key[1],passage=key[2],line=key[3],reference_point=key[4],
                    session_a=a['session'],session_b=b['session'],time_difference_s=b['t_cross']-a['t_cross'],
                    gate_definitions_identical=same,
                    note='Matching IDs are candidate correspondence only; verify rider identity and gate geometry before interpreting reliability.'))
    tables=dict(crossings=crossings,passages=passages,gates=gates,scan_intervals=scans,clock_readings=clocks,reliability=reliability)
    for name,rows in tables.items():write_csv(out/(name+'.csv'),rows or [dict(status='pending_no_human_annotations')])
    (out/'README.md').write_text('# Timing study export\n\nAppend-only human session records; absent annotations remain pending.\n\n'
        'Crossing interpolation is conditional on visible contact placement and local motion. Coarse brackets and draft-assisted passages are excluded from primary analysis.\n\n'
        'Reliability pairs require manual identity checks; matching text IDs alone do not prove the same rider. ICC and method Bland–Altman results remain unavailable without sufficient verified paired observations.\n\n'
        'No scale correction, detector evaluation, physical clearance, or automatic near-miss classification is performed.\n')
    (out/'_SUCCESS').write_text(json.dumps(dict(rows={k:len(v) for k,v in tables.items()},input_hashes=hashes,
        code_sha256=study.sha(__file__),inference=False,method_agreement='pending_verified_same_rider_and_window_pairs'),indent=2)+'\n')
    return out


if __name__=='__main__':
    print(export())
