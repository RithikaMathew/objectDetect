"""Read-only rerun against a saved baseline; outputs derived audit files only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from cyclescope.service import pixel_interactions as p


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args();baseline=json.loads(args.baseline.read_text());details={};summary=[]
    for jid,old in baseline.items():
        path=args.root/'cyclescope/data/jobs'/jid/'state.json';raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=old['state_sha256']:raise ValueError(f'{jid}: annotations changed since baseline; create a new baseline')
        state=json.loads(raw);events,info=p.analyze(args.root,state)
        original=[{k:v for k,v in e.items() if k!='review_diagnostics'} for e in events]
        if original!=old['events']:raise AssertionError(f'{jid}: raw event/metric difference')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=old['state_sha256']:raise AssertionError(f'{jid}: source changed during analysis')
        diag=info['review_diagnostics'];details[jid]=dict(name=state['name'],info=info,events=events)
        row=dict(job_id=jid,name=state['name'],candidates=len(events),unchanged=True,**diag)
        summary.append(row);print(jid,len(events),diag['pet_categories'],flush=True)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'after.json').write_text(json.dumps(details))
    counts=Counter();flags=Counter()
    for r in summary:counts.update(r['pet_categories']);flags.update(r['flagged_event_counts'])
    result=dict(videos=len(summary),candidates=sum(r['candidates'] for r in summary),pet_categories=dict(counts),flagged_event_counts=dict(flags),all_raw_events_identical=True,source_states_unchanged=True,by_video=summary)
    (args.output/'summary.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='by_video'},indent=2))


if __name__=='__main__':main()
