import copy,json,subprocess
from pathlib import Path
from unittest.mock import patch
import pytest
from tools import queue_positive_cyclist_quarters as quarters
from tools import plan_positive_cyclist_hours as planner
from cyclescope.service import count_comparison,media,remote_worker

ROOT=Path(__file__).resolve().parents[1]


def test_real_quarter_counts_and_unique_windows():
    for site,n,total in [('Daniels Path',10,11),('Winter Park Rd Speed',11,11),('Baxter',16,35)]:
        m=quarters.build_manifest(site)
        assert len(m['intervals'])==n and m['total_study_bicycles']==total
        assert len({(q['source_path'],q['interval_start']) for q in m['intervals']})==n
        assert all(q['study_bicycles']>0 and q['source_window']['end_s']-q['source_window']['start_s']==900 for q in m['intervals'])
    rows=planner.bicycle_bins(ROOT/'Bike Lane Study Counts'/quarters.SITES['Winter Park Rd Speed'])
    assert sum(r['total'] for r in rows)==11
    assert all(sum(r['counts'].values())==r['total']==sum(c['count'] for c in r['channel_counts']) for r in rows)


def test_quarter_count_comparison_does_not_use_full_hour_or_proportions(tmp_path,monkeypatch):
    monkeypatch.setattr(count_comparison,'ROOT',tmp_path)
    folder=tmp_path/'reports/positive_cyclist_hours/run';folder.mkdir(parents=True)
    m=quarters.build_manifest('Daniels Path');path=folder/'counts.json';path.write_text(json.dumps(m));q=m['intervals'][0]
    s=dict(status='ready',tracks=[dict(id=1,cls='cyclist')],clip_start_s=0,clip_end_s=900,meta={'selected_duration_s':900},
        remote_source=dict(path=q['source_path'],interval_start=q['interval_start'],interval_end=q['interval_end'],source_window=q['source_window'],manifest=str(path),manifest_sha256=media.sha256(path)))
    out=count_comparison.summarize(s)
    assert out['expected_cyclists']==q['study_bicycles'] and out['interval_minutes']==15 and out['comparable'] and out['difference']==0
    s['meta']['source_window']={'truncated_end_s':.2}
    slight=count_comparison.summarize(s)
    assert slight['comparable'] and slight['expected_cyclists']==q['study_bicycles']
    assert slight['coverage_shortfall_s']==.2 and slight['coverage_warning']
    for missing,accepted in [(1.435,True),(2.,True),(2.001,False),(436.7,False)]:
        s['meta'].update(selected_duration_s=900-missing,source_window={'truncated_end_s':missing})
        result=count_comparison.summarize(s)
        assert result['comparable']==accepted
        assert result['expected_cyclists']==q['study_bicycles']
        assert (result['difference'] is not None)==accepted
        if accepted:assert result['coverage_warning']
        else:assert 'Excel count available' in result['reason']
    s['meta']['selected_duration_s']=900
    s['meta'].pop('source_window')
    s['meta']['selected_duration_s']=3600
    assert not count_comparison.summarize(s)['comparable']
    s['remote_source']['source_window']={'start_s':0,'end_s':900}
    assert count_comparison.summarize(s)['expected_cyclists'] is None


def test_remote_trim_preserves_source_and_is_retry_safe(tmp_path):
    source=tmp_path/'original.mp4';job=tmp_path/'job';job.mkdir()
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=160x120:rate=10:duration=8','-c:v','libx264',str(source)],check=True)
    digest=media.sha256(source);(job/'video.mp4').symlink_to(source)
    request={'source_window':{'start_s':2,'end_s':5}}
    receipt=remote_worker.prepare_video(job,request)
    assert media.sha256(source)==digest and not (job/'video.mp4').is_symlink()
    assert abs(media.probe(job/'video.mp4')['duration_s']-3)<.1
    selected=media.sha256(job/'video.mp4')
    assert remote_worker.prepare_video(job,request)==receipt and media.sha256(job/'video.mp4')==selected
    assert media.sha256(source)==digest
    partial=tmp_path/'partial';partial.mkdir();(partial/'video.mp4').symlink_to(source)
    missing=remote_worker.prepare_video(partial,{'source_window':{'start_s':6,'end_s':9}})
    assert missing['truncated_end_s']==1 and abs(missing['clip_duration_s']-2)<.1
    assert media.sha256(source)==digest


def test_prepared_jobs_have_exact_quarter_clocks_and_duplicate_guard(tmp_path):
    data=tmp_path/'jobs';data.mkdir();m=quarters.build_manifest('Daniels Path')
    with patch.object(quarters,'ROOT',tmp_path),patch.object(quarters.hourly,'DATA',data),patch.object(quarters,'build_manifest',return_value=m),patch.object(quarters,'eligibility',return_value={'eligible':True}),patch.object(quarters.hourly.hpg,'settings',return_value=dict(quarters.hourly.hpg.DEFAULTS)):
        folder=quarters.create(['Daniels Path']);plan=json.loads((folder/'plan.json').read_text());assert len(plan['jobs'])==10
        q=plan['jobs'][0];s=json.loads((data/q['website_job_id']/'state.json').read_text())
        assert s['session_start']==q['interval_start'] and s['clip_end_s']==900 and s['research_purpose']=='positive_cyclist_quarter'
        assert s['remote_source']['source_window']==q['source_window']
        assert s['tracks']==[] and s['status']=='failed' and not q.get('slurm_job_id')
        with pytest.raises(ValueError,match='already registered'):quarters.create(['Daniels Path'])


def test_submission_eligibility_requires_visible_lines_and_one_distance():
    assert not quarters.eligibility('Daniels Path')['eligible']
    assert quarters.eligibility('West Orange Path')['eligible']
    assert quarters.eligibility('Rinehart Path')['eligible']
    assert quarters.eligibility('Aloma Path')['eligible']
    assert quarters.eligibility('Pleasant Hill Path')['eligible']
    assert quarters.eligibility('Daniels Path')['distance_candidates_feet']==[27.]
    for site in ('Winter Park Rd Speed','Baxter','Daniels Sidewalk'):
        assert not quarters.eligibility(site)['eligible']
    with pytest.raises(ValueError,match='Ineligible selection'):quarters.create(['Baxter'])


def test_api_retry_cannot_restart_ineligible_quarter(monkeypatch):
    from cyclescope.service import main
    from fastapi import BackgroundTasks,HTTPException
    monkeypatch.setattr(main,'load',lambda jid:dict(id=jid,status='failed',tracks=[],camera_view_name='Baxter',research_purpose='positive_cyclist_quarter'))
    with pytest.raises(HTTPException,match='Not submitted') as exc:main.reprocess('fixture',BackgroundTasks())
    assert exc.value.status_code==422


def test_remaining_detection_locations_match_workbook_quarters():
    for site, n, total in [('University SW Speed',115,258), ('Lee Road N',115,209),
                           ('Colonial North',65,89), ('Carroll NBL',23,31), ('Columbia Ave',118,243)]:
        manifest=quarters.build_manifest(site)
        assert not manifest['unavailable_intervals']
        assert len(manifest['intervals'])==n
        assert manifest['selected_study_bicycles']==total
        assert all(q['study_bicycles']>0 for q in manifest['intervals'])
    split=[r for r in manifest['intervals'] if r['source_window'].get('parts')]
    assert len(split)==11 and 884<split[0]['available_seconds']<885
    assert all(898<=r['available_seconds']<=900 for r in split[1:])


def test_split_camera_clip_does_not_borrow_from_next_quarter(tmp_path):
    import zipfile
    job=tmp_path/'job'
    job.mkdir()
    bundle=tmp_path/'sources.zip'
    with zipfile.ZipFile(bundle,'w') as archive:
        for name in ['first.mp4','second.mp4']:
            source=tmp_path/name
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=10:duration=6',
                            '-c:v','libx264',str(source)],check=True)
            archive.write(source,name)
    req=dict(source_archive=str(bundle),source_archive_member='first.mp4',
             source_window=dict(start_s=4,end_s=10,parts=[
                 dict(member='first.mp4',start_s=4,end_s=6),
                 dict(member='second.mp4',start_s=0,end_s=3)]))
    receipt=remote_worker.prepare_video(job,req)
    assert receipt['coverage_gap_s']==1
    assert abs(receipt['clip_duration_s']-5)<.1
    assert remote_worker.prepare_video(job,req)==receipt
