"""Read-only current-state scope equivalence audit and frozen, metric-hidden sample.

Run: python -m tools.audit_interaction_scope --output NEW_FOLDER
No inference, SSH, annotation writes, or physical-risk classifications.
"""
import argparse
import copy
import csv
import hashlib
import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from cyclescope.service import pixel_interactions as p, interaction_settings as settings

CATEGORIES=('physically_close_interaction','perspective_or_occlusion_overlap',
            'duplicate_or_fragmented_id','stationary_or_queued_vehicle','misclassification','cannot_tell')


def sample_manifest(details,n=30,seed=20261123):
    population=[dict(job_id=jid,event_key=e['key'],subject_id=e['cyclist_id'],subject_class=e['subject_cls'],
        other_id=e['other_id'],other_class=e['other_cls'],frame=e['frame'],
        window_start_s=max(0,e['time_s']-5),window_end_s=e['time_s']+10,
        source_state_sha256=entry['source_state_sha256'])
        for jid,entry in sorted(details.items()) for e in sorted(entry['events'],key=lambda v:v['key'])]
    return dict(seed=seed,population_size=len(population),sampling='Uniform without replacement over saved pair candidates; not all video encounters',
        categories=CATEGORIES,near_miss_definition='Not adopted; no confirmed-near-miss label offered',
        limitation='Review estimates candidate usefulness only; missed events need an independent full-video scan. Opening normal interaction cards reveals metrics.',
        rows=random.Random(seed).sample(population,min(n,len(population))))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--jobs',type=Path,default=Path('reports/interaction_review/20261123/baseline.json'))
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Choose a new output folder; frozen samples cannot be overwritten')
    ids=json.loads((args.root/args.jobs).read_text());details={};counts=Counter();unchanged=0
    for jid in sorted(ids):
        path=args.root/'cyclescope/data/jobs'/jid/'state.json';raw=path.read_bytes();s=json.loads(raw)
        if s.get('interaction_settings'):raise ValueError(f'{jid}: already has an explicit scope; audit that separately')
        events,info=p.analyze(args.root,s)
        explicit=copy.deepcopy(s);explicit['interaction_settings']={'pair_types':list(settings.DEFAULT_TYPES),'conflict_polygon_px':None}
        comparison,_=p.analyze(args.root,explicit)
        assert [{k:v for k,v in e.items() if k!='pair_type'} for e in comparison]==events,f'{jid}: default pair mismatch'
        assert path.read_bytes()==raw,f'{jid}: annotations changed during audit; retry'
        details[jid]=dict(name=s['name'],source_state_sha256=hashlib.sha256(raw).hexdigest(),events=events,info=info)
        unchanged+=int([{k:v for k,v in e.items() if k!='review_diagnostics'} for e in events]==ids[jid]['events'])
        counts.update(info.get('review_diagnostics',{}).get('pet_categories',{}))
        print(jid,len(events),'default scope identical; source unchanged',flush=True)
    manifest=sample_manifest(details)
    args.output.mkdir(parents=True)
    (args.output/'results.json').write_text(json.dumps(details))
    (args.output/'sample_manifest.json').write_text(json.dumps(manifest,indent=2))
    with (args.output/'metric_hidden_review.csv').open('w') as handle:
        fields=['sample','job_id','event_key','subject_id','subject_class','other_id','other_class','frame','window_start_s','window_end_s','source_state_sha256','category','notes']
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        for i,row in enumerate(manifest['rows'],1):writer.writerow(dict(sample=i,**row,category='',notes=''))
    summary=dict(created=datetime.now(timezone.utc).isoformat(),videos=len(details),candidates=manifest['population_size'],
        pet_categories=dict(counts),default_scope_equivalent=True,source_states_unchanged=True,
        sample_size=len(manifest['rows']),seed=manifest['seed'],human_labels=0,near_miss_count=None,
        raw_event_results_identical_to_previous_audit_videos=unchanged)
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
