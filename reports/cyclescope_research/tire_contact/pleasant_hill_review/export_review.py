"""Export the Pleasant Hill missing-reference and method coverage review queues."""
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT))
from cyclescope.service import location_results, location_speed_inventory

BASE='https://cyclescope-review.tail130b41.ts.net/'


def links(row):
    video=f'{BASE}#/job/{row["video_id"]}?rider={row["track_id"]}'
    return video,video+'&blind=1' if row['blind_available'] else ''


def write(name,rows,fields):
    with (HERE/name).open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    batch=json.loads((HERE/'batch_status.json').read_text())
    if any(r['status']=='running' for r in batch):
        raise SystemExit('Wait for the batch to finish before exporting final coverage.')
    data=ROOT/'cyclescope/data/jobs'
    videos=sorted({r['video'] for r in batch})
    reviewed=[location_results.video_result(ROOT,data/video/'state.json') for video in videos]
    inventory=location_speed_inventory.collect(ROOT,data,reviewed,videos,None)
    assert {(r['video_id'],r['track_id']) for r in inventory['riders']}=={(r['video'],r['track']) for r in batch}
    independent=[]
    missing=[]
    for row in sorted(inventory['riders'],key=lambda r:(r['video_name'],r['track_id'])):
        video,blind=links(row)
        common=dict(video=row['video_name'],video_id=row['video_id'],cyclist_id=row['track_id'],video_link=video)
        if not row['reference']:
            independent.append(dict(common,blind_review_link=blind,action=row['reference_reason']))
        for method,reason in row['missing'].items():
            missing.append(dict(common,method=method,reason=reason))
    fields=['video','video_id','cyclist_id','video_link']
    write('missing_independent_references.csv',independent,[*fields,'blind_review_link','action'])
    write('missing_method_results.csv',missing,[*fields,'method','reason'])
    method_ids=[m['id'] for m in inventory['methods']]
    write('cyclist_method_speeds.csv',[
        dict(video=r['video_name'],video_id=r['video_id'],cyclist_id=r['track_id'],
             video_link=links(r)[0],**r['speeds'])
        for r in sorted(inventory['riders'],key=lambda r:(r['video_name'],r['track_id']))
    ],[*fields,*method_ids])
    lines=['# Pleasant Hill independent manual reference queue','',
           f'{len(independent)} of {inventory["cyclists"]} riders are outside the {inventory["reference_riders"]}-rider recorded independent benchmark.',
           '', 'Mark the front tire’s ground contact on the first frame it touches or passes each physical line. Use a reviewer who has not seen the estimates or existing marks for that rider. The blind review links hide both. Saved blind marks form a separate prospective cohort. The reserved holdout stays outside this workflow.',
           '', '| Video and cyclist | Blind review | What to do |','| --- | --- | --- |']
    for r in independent:
        browse=f'[{r["video"]} · #{r["cyclist_id"]}]({r["video_link"]})'
        blind=f'[Blind review]({r["blind_review_link"]})' if r['blind_review_link'] else 'Reserved holdout'
        lines.append(f'| {browse} | {blind} | {r["action"]} |')
    (HERE/'MISSING_REFERENCES.md').write_text('\n'.join(lines)+'\n')
    summary=dict(cyclists=inventory['cyclists'],reference_riders=inventory['reference_riders'],
                 refs_to_collect=sum(bool(r['blind_review_link']) for r in independent),
                 excluded_holdout=sum(not r['blind_review_link'] for r in independent),
                 methods=inventory['methods'],same_riders=inventory['common_automatic'])
    (HERE/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
