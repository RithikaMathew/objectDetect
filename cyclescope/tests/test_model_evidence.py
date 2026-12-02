import csv
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from cyclescope.service import model_evidence as m, hipergator, library


def test_actual_bundle_imports_repository_without_local_source_tree(tmp_path):
    payload=tmp_path/'payload.zip';hipergator.bundle(payload)
    workspace=tmp_path/'workspace'
    with zipfile.ZipFile(payload) as z:
        for module in ('site_inventory','timing_evidence','coverage','model_evidence','count_comparison','pixel_interactions'):
            assert f'cyclescope/service/{module}.py' in z.namelist()
        z.extractall(workspace)
    result=subprocess.run([sys.executable,'-I','-c',f'import sys;sys.path.insert(0,{str(workspace)!r});from cyclescope.service import repository;print(repository.__file__)'],cwd=tmp_path,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    assert str(workspace) in result.stdout


def test_missing_nan_and_zero_are_not_conflated():
    assert m.number('nan') is None and m.number('') is None
    assert m.number('0')==0 and m.number('0.901')==.901
    assert m.number('2') is None
    row=m.person({'weighted_bicyclist':'nan','weighted_pedestrian':'nan','mean_conf':'.8','label':'unscored'})
    assert row['xclip_bicyclist'] is None and row['detector_mean_confidence']==.8


def test_vehicle_stats_section_does_not_take_person_confidence():
    text='person_track,frames,mean_conf\n1,4,.2\n\nvehicle_track,frames,mean_conf\n1,4,.9\n'
    assert m.vehicle_stats(text)['1']['detector_mean_confidence']==.9


def test_archive_recovery_preserves_manual_class_and_shows_merge_members(tmp_path):
    job=tmp_path/'cyclescope/data/jobs/fixture';job.mkdir(parents=True)
    with zipfile.ZipFile(job/'remote-evidence.zip','w') as z:
        z.writestr('inference/video_tracks.csv','track_id,label,mean_conf,weighted_bicyclist,weighted_pedestrian,det_label\n19,BICYCLIST,.8,.9,.1,cyclist\n')
    state={'id':'fixture','tracks':[{'id':12,'source':'merged','pipeline_stream':'person','pipeline_id':'19','cls':'person','merged_member_ids':[12,20]}, {'id':20,'source':'manual','cls':'person'}]}
    before=json.dumps(state,sort_keys=True);out=m.for_state(tmp_path,state)
    member=out['12']['members'][0]
    assert member['xclip_bicyclist']==.9 and member['final_pipeline_label']=='BICYCLIST'
    assert out['20']['manual'] and not out['20']['members']
    assert json.dumps(state,sort_keys=True)==before


def test_library_keeps_failed_upload_and_exposes_error_and_creation_time(tmp_path):
    job=tmp_path/'upload';job.mkdir();path=job/'state.json'
    path.write_text(json.dumps({'id':'upload','name':'New recording.mov','status':'failed','error':'Missing module','tracks':[]}))
    row=library.read(path)
    assert row['status']=='failed' and row['error']=='Missing module'
    assert row['uploaded_at']>0 and row['location']=='Other videos'
