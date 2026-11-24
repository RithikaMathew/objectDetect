import json
import copy
from types import SimpleNamespace
import cv2
import numpy as np
import pytest
from cyclescope.service import library,timing_setup,gate_speed,manual_tracker


def state():
 return dict(id='fixture123',name='Aloma Path · hour',status='ready',tracks=[dict(id=1,reviewed=True)],meta={'width':120,'height':80,'fps':10})


def test_library_complete_is_explicit_and_cache_tracks_file_changes(tmp_path):
 s=state();path=tmp_path/'state.json';path.write_text(json.dumps(s))
 assert library.read(path)['location']=='Aloma Path'
 assert not library.read(path)['review_complete']
 s['review_completion']={'saved':'now'};path.write_text(json.dumps(s))
 assert library.read(path)['review_complete']
 s['status']='processing';path.write_text(json.dumps(s));assert not library.read(path)['review_complete']
 assert library.location({'name':'s00_aloma_path_2019-10-30_120000'})=='Aloma Path'
 assert library.location({'name':'random.mp4'})=='Other videos'


def test_setup_reuse_scope_and_missing_distance(tmp_path):
 s=state();s['remote_source']={'path':'/archive/MioVision Data/Bike Lane Study/MioVision Video/Aloma Path/camera/hour.mp4'}
 b=SimpleNamespace(lines=[[[10,10],[10,70]],[[90,10],[90,70]]],distance_feet=25,name='Aloma camera',distance_note='assumed workbook',reuse_id=None)
 timing_setup.save(tmp_path,s,b);saved=gate_speed.confirmed_distance(copy.deepcopy(s['timing_gate']))
 another=state();another['remote_source']={'path':s['remote_source']['path'].replace('hour','next-hour')}
 assert gate_speed.config(tmp_path,another)==saved
 another['remote_source']['path']=another['remote_source']['path'].replace('Aloma Path','Pleasant Hill')
 assert gate_speed.config(tmp_path,another) is None
 b.reuse_id=saved['id'];timing_setup.save(tmp_path,another,b);assert gate_speed.config(tmp_path,another)==saved
 another['meta']['width']=1280
 with pytest.raises(ValueError):timing_setup.save(tmp_path,another,b)
 b.reuse_id=None;b.distance_feet=None;timing_setup.save(tmp_path,s,b)
 assert s['timing_gate']['distance_feet'] is None
 b.lines[0][0]=[float('nan'),0]
 with pytest.raises(ValueError):timing_setup.save(tmp_path,s,b)


def test_review_completion_reopened_on_correction(tmp_path,monkeypatch):
 from cyclescope.service import main
 monkeypatch.setattr(main,'DATA',tmp_path);monkeypatch.setattr(main.repository,'analyze',lambda s:{})
 monkeypatch.setattr(main.gate_speed,'config',lambda *a:None)
 s=state();(tmp_path/s['id']).mkdir();main.save(s['id'],s)
 result=main.complete_review(s['id'],main.VideoReview(complete=True));assert result['review_completion']
 assert main.list_jobs()[0]['review_complete']
 main.refresh(s['id'],result);assert not main.list_jobs()[0]['review_complete']


def test_assisted_flow_follows_moving_texture_and_does_not_create_human_keys(tmp_path):
 path=tmp_path/'moving.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(120,80))
 assert writer.isOpened()
 tile=np.random.default_rng(42).integers(30,255,(24,24,3),dtype=np.uint8)
 for frame in range(15):
  image=np.zeros((80,120,3),np.uint8);image[25:49,20+frame*2:44+frame*2]=tile;writer.write(image)
 writer.release()
 track=dict(source='manual',keys={'0':[20,25,44,49]},boxes=[[0,20,25,44,49]])
 before=copy.deepcopy(track['keys']);manual_tracker.apply(track,path,{'fps':10},1)
 assert len(track['boxes'])>=9
 assert abs(track['boxes'][-1][1]-(20+track['boxes'][-1][0]*2))<4
 assert track['keys']==before
 assert len(gate_speed.observed(track))==1
 assert track['tracking_proposal']['needs_review']


def test_tracking_stops_without_texture(tmp_path):
 path=tmp_path/'blank.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(120,80))
 for _ in range(5):writer.write(np.zeros((80,120,3),np.uint8))
 writer.release();boxes,reason=manual_tracker.follow(path,0,[10,10,40,40],10,1)
 assert not boxes and 'detail' in reason
