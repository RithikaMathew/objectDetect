"""Prepare/resume source-linked, positive 15-minute Slurm batches.

Original workbooks/videos are read only. The standard RT-DETR/X-CLIP worker trims
inside Slurm, before inference. Clock associations remain filename-inferred.
"""
import argparse
from datetime import datetime,timezone,timedelta
import hashlib,json,csv,math
from pathlib import Path
import uuid
from tools import plan_positive_cyclist_hours as planner
from tools import queue_positive_cyclist_hours as hourly

ROOT=hourly.ROOT
SITES={
 'University SW Speed':'University_SW_Speed_701118_09-25-2019.xls',
 'Lee Road N':'Lee_Road_N_676809_07-10-2019.xls',
 'Colonial North':'Colonial_North_676806_07-10-2019.xls',
 'Carroll NBL':'Carroll_NBL_693689_09-10-2019.xls',
 'Columbia Ave':'Columbia_Ave_693688_09-10-2019.xls',
 'Aloma Path':'Aloma_Path_716686_10-30-2019.xls',
 'Edgewater N':'Edgewater_N_697168_09-18-2019.xls',
 'Daniels Path':'Daniels_Path_713788_10-23-2019.xls',
 'Winter Park Rd Speed':'Winter_Park_Rd._Speed_701117_09-25-2019.xls',
 'Daniels Sidewalk':'Daniels_Sidewalk_713790_10-23-2019.xls',
 'Baxter':'Baxter_697165_09-18-2019.xls',
 'Pleasant Hill Path':'Pleasant_Hill_Path_723248_11-12-2019.xls',
 'West Orange Path':'West_Orange_Path_710336_10-15-2019.xls',
 'Rinehart Path':'Rinehart_Path_704275_10-02-2019.xls',
}


def eligibility(site, *, detection_only=False):
    """Require verified timing inputs for the speed workflow, but not for detection-only batches."""
    if detection_only:
        return dict(eligible=site in SITES, site=site, detection_only=True,
                    reason='Object detection only; no timing distance or gate inferred')
    association={'Daniels Path':('Daniels','Path'),'Daniels Sidewalk':('Daniels','Sidewalk'),
                 'Winter Park Rd Speed':('Winter Park','Travel Lane'),'Baxter':('Baxter','Travel Lane'),
                 'Pleasant Hill Path':('Pleasant Hill','Path'),'West Orange Path':('West Orange/Park','Path'),
                 'Rinehart Path':('Rinehart/CST','Path'),'Aloma Path':('Aloma','Path')}
    if site not in association:return dict(eligible=False,reason='No verified site/facility selection rule')
    street,facility=association[site]
    visibility_path=ROOT/'reports/timing_lines/visibility_review_20261117.json'
    reference_path=ROOT/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    review=json.loads(visibility_path.read_text())
    visible=any(r['site']==street and r['status']=='visible' and r.get('visible_line_count',0)>=2 for r in review['sites'])
    with reference_path.open() as f:
        distances=sorted({float(r['zone_length_feet']) for r in csv.DictReader(f) if r['street']==street and r['facility']==facility and r['zone_length_feet']})
    valid=len(distances)==1 and math.isfinite(distances[0]) and distances[0]>0
    return dict(eligible=visible and valid,site=site,yellow_lines_reviewed_visible=visible,distance_candidates_feet=distances,
        reason='Reviewed yellow lines and one facility reference distance' if visible and valid else 'Two yellow lines not confirmed visible' if not visible else 'Missing or multiple reference distances',
        visibility_source=str(visibility_path.relative_to(ROOT)),reference_source=str(reference_path.relative_to(ROOT)),
        visibility_scope=review.get('scope'),policy='Only submit cameras with reviewed visible yellow lines and one unique reference distance; do not choose among multiple distances.')


COLUMBIA_CLOCK = Path(__file__).with_name('columbia_camera_clock.json')


def columbia_sources(inventory):
    with inventory.open() as f:
        files = {r['archive_path']:r['video'] for r in csv.DictReader(f) if r['site']=='Columbia Ave'}
    return [(datetime.fromisoformat(r['start']), r['duration'], r['member'], files[r['member']])
            for r in json.loads(COLUMBIA_CLOCK.read_text())['sources']]


def camera_interval(quarter, sources):
    start = datetime.fromisoformat(quarter['start'])
    end = datetime.fromisoformat(quarter['end'])
    parts = []
    for clock,duration,member,path in sources:
        left = max(start,clock)
        right = min(end,clock+timedelta(seconds=duration))
        if right > left:
            parts.append(dict(member=member, path=path, start_s=(left-clock).total_seconds(),
                              end_s=(right-clock).total_seconds(), clock=clock.isoformat()))
    if not 1 <= len(parts) <= 2:
        raise ValueError(f'No unique camera coverage for {start}')
    first = parts[0]
    seconds = sum(p['end_s']-p['start_s'] for p in parts)
    window = dict(start_s=first['start_s'],end_s=first['start_s']+900)
    if len(parts)>1:
        window['parts']=parts
    return dict(source_duration_s=None,source_coverage='partial' if seconds<900 else 'camera_matched',
                available_seconds=seconds,interval_start=quarter['start'],interval_end=quarter['end'],
                hour=quarter['hour'],source_path=first['path'],source_archive_path=first['member'],
                source_window=window,study_bicycles=quarter['total'],study_interval_count=1,
                workbook_row=quarter['workbook_row'],clock_alignment='first_frame_camera_clock_seconds')


def build_manifest(site,availability=None):
    workbook=ROOT/'Bike Lane Study Counts'/SITES[site]
    if not workbook.exists():raise FileNotFoundError(workbook)
    inventory=ROOT/'reports/cluster_returns/20261024/recording_lengths/per_source.csv'
    hours=planner.plan(workbook,site,inventory);intervals=[];unavailable=[]
    known={r['path']:r for r in json.loads(Path(availability).read_text()).get('sources',[])} if availability else {}
    restart = columbia_sources(inventory) if site=='Columbia Ave' else []
    for hour in hours:
        for quarter in hour['positive_15min_bins']:
            if restart and quarter['start'] >= '2019-09-11T07:00:00':
                intervals.append(camera_interval(quarter,restart))
                continue
            if hour['source_status']!='nominal_hour_source_matched':
                unavailable.append(dict(interval_start=quarter['start'],interval_end=quarter['end'],study_bicycles=quarter['total'],reason='No unique matching source video',workbook_row=quarter['workbook_row']));continue
            start=(datetime.fromisoformat(quarter['start'])-datetime.fromisoformat(hour['hour'])).total_seconds()
            duration=known.get(hour['source_path'],{}).get('duration_s')
            if duration is not None and start>=duration:
                unavailable.append(dict(interval_start=quarter['start'],interval_end=quarter['end'],study_bicycles=quarter['total'],reason='Requested interval starts after the source video ends',source_path=hour['source_path'],source_duration_s=duration,workbook_row=quarter['workbook_row']));continue
            intervals.append(dict(source_duration_s=duration,source_coverage='partial' if duration is not None and start+900>duration else 'nominal_interval_matched',interval_start=quarter['start'],interval_end=quarter['end'],hour=hour['hour'],
                source_path=hour['source_path'],source_archive_path=hour['source_archive_path'],
                source_window=dict(start_s=start,end_s=start+900),study_bicycles=quarter['total'],study_interval_count=1,
                workbook_row=quarter['workbook_row'],clock_alignment=hour['clock_alignment']))
    sources=[workbook,inventory]
    if availability:sources.append(Path(availability).resolve())
    if restart:sources.append(COLUMBIA_CLOCK)
    return dict(schema='positive_quarters_v1',site=site,intervals=intervals,
        total_study_bicycles=sum(h['study_bicycles'] for h in hours),selected_study_bicycles=sum(q['study_bicycles'] for q in intervals),unavailable_intervals=unavailable,
        unavailable_study_bicycles=sum(q['study_bicycles'] for q in unavailable),
        source_sha256={(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p.resolve())):hourly.sha(p) for p in sources},
        scope='Cyclist-positive 15-minute intervals only; not whole-recording recall or false-positive-rate evaluation.',
        clock_note='Nominal filename hours unless the interval specifies a first-frame camera clock.')


def create(sites,availability=None,*,detection_only=False,reuse_cancelled=False):
    checks=[eligibility(site,detection_only=detection_only) for site in sites]
    rejected=[c for c in checks if not c['eligible']]
    if rejected:raise ValueError('Ineligible selection: '+json.dumps(rejected))
    manifests=[build_manifest(site,availability) if availability else build_manifest(site) for site in sites]
    for manifest in manifests:
        manifest['detection_only']=detection_only
    # Check interval identities before writing or replacing any job state.
    keys={(q['source_path'],q['interval_start']) for m in manifests for q in m['intervals']}
    reuse={}
    for p in hourly.DATA.glob('*/state.json'):
        state=json.loads(p.read_text());source=state.get('remote_source') or {}
        key=(source.get('path'),source.get('interval_start'))
        if key not in keys:
            continue
        editable=(detection_only and reuse_cancelled and state['status']=='failed'
                  and state.get('remote',{}).get('phase')=='cancelled'
                  and not any(state.get(field) for field in ('tracks','meta','raw_snapshot','review_completion',
                           'review_audit','speed_audit','speed_contact_audit','track_merge_history')))
        if key in reuse or not editable:
            raise ValueError(f'Interval already registered as {state["id"]}; resume the saved plan instead')
        reuse[key]=state
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    folder=ROOT/'reports/positive_cyclist_hours'/run;folder.mkdir(parents=True,exist_ok=False)
    cfg=hourly.hpg.settings();jobs=[];manifest_hashes={}
    for m in manifests:
        path=folder/(m['site'].lower().replace(' ','_')+'_quarters.json');hourly.persist(path,m);digest=hourly.sha(path);manifest_hashes[str(path.relative_to(ROOT))]=digest
        for n,q in enumerate(m['intervals'],1):
            previous=reuse.get((q['source_path'],q['interval_start']))
            jid=previous['id'] if previous else uuid.uuid4().hex[:10]
            local=hourly.DATA/jid
            if previous:
                hourly.persist(local/f'before_detection_only_{run}.json',previous)
            else:
                local.mkdir()
            remote=cfg['remote_root']+'/'+run+'/'+jid
            item=dict(q,site=m['site'],website_job_id=jid,session_start=q['interval_start'],remote_directory=remote)
            jobs.append(item)
            start=datetime.fromisoformat(q['interval_start']);end=datetime.fromisoformat(q['interval_end'])
            hourly.persist(local/'state.json',dict(id=jid,name=f'{m["site"]} · {n:02d}/{len(m["intervals"]):02d} · {start:%Y-%m-%d %H:%M}–{end:%H:%M} · {q["study_bicycles"]} Excel cyclists',
                camera_view_name=m['site'],status='failed',error='Prepared 15-minute batch; awaiting HiPerGator submission',progress=0,
                tracks=[],calibration=None,research_raw_capture=True,research_purpose='detection_only_cyclist_quarter' if detection_only else 'positive_cyclist_quarter',
                processing_target='hipergator',session_start=q['interval_start'],session_start_source=q['clock_alignment'],
                source_media=None,clip_start_s=0,clip_end_s=900,
                remote_source=dict(path=q['source_path'],manifest=str(path.relative_to(ROOT)),manifest_sha256=digest,
                    hour=q['hour'],interval_start=q['interval_start'],interval_end=q['interval_end'],source_window=q['source_window'],
                    study_bicycles=q['study_bicycles'],clock_alignment=q['clock_alignment']),
                remote=dict(directory=remote,config=cfg,phase='preparing'),speed_overrides={},speed_audit=[],decisions={},analysis={},meta=None))
    if detection_only:
        # Interleave cameras so each starts near the front of the two Slurm chains.
        next_index={site:0 for site in sites}
        site_order={site:index for index,site in enumerate(sites)}
        def priority(job):
            site=job['site']
            index=next_index[site]
            next_index[site]+=1
            return index,site_order[site]
        jobs.sort(key=priority)
    # launch() uses the combined digest as transport provenance; each website state
    # separately fingerprints the exact site-specific count manifest.
    digest=hashlib.sha256(json.dumps(manifest_hashes,sort_keys=True).encode()).hexdigest()
    hourly.persist(folder/'plan.json',dict(run=run,site=', '.join(sites),config=cfg,remote_batch=cfg['remote_root']+'/'+run,
        pilot_slurm_job_id=None,concurrency_limit=2,jobs=jobs,manifest_sha256=digest,manifest_hashes=manifest_hashes,
        interval_minutes=15,prepared_only=True,detection_only=detection_only))
    return folder


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--site',action='append',choices=SITES)
    ap.add_argument('--resume',type=Path);ap.add_argument('--submit',action='store_true');ap.add_argument('--limit',type=int);ap.add_argument('--availability',type=Path);ap.add_argument('--fast-submit',action='store_true');ap.add_argument('--detection-only',action='store_true');ap.add_argument('--reuse-cancelled',action='store_true');args=ap.parse_args()
    if not args.resume and not args.site:ap.error('Specify --site or --resume')
    if args.resume and args.detection_only:ap.error('Detection-only mode is saved when the plan is created')
    if args.reuse_cancelled and not args.detection_only:ap.error('--reuse-cancelled requires a new detection-only plan')
    folder=args.resume or create(args.site,args.availability,detection_only=args.detection_only,reuse_cancelled=args.reuse_cancelled)
    print('BATCH',folder,flush=True)
    if args.submit:
        if args.fast_submit:
            from tools.queue_quarters_fast import launch
            launch(folder)
        else:hourly.launch(folder,limit=args.limit)
    else:
        plan=json.loads((folder/'plan.json').read_text());print(json.dumps(dict(jobs=len(plan['jobs']),sites=plan['site'],status='prepared_not_submitted')))

if __name__=='__main__':main()
