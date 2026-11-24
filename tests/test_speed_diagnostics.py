import copy
import pytest
from cyclescope.service import gate_speed
from test_automatic_gate_speed import track,gate


def test_specific_missing_line_gap_and_assisted_only_reasons():
 t=track([-2,2,5]);_,reason,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['code']=='missing_line_crossing' and 'line 2' in reason and 'split ID' in reason
 t=track([-2,2,8,12]);t['observations'][3]['frame']=7
 _,reason,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['code']=='detection_gap' and 'frames 2 and 6' in reason
 t=dict(source='manual',keys={'100':[0,0,10,10]},tracking_proposal={'frames':300})
 _,reason,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['code']=='insufficient_observations' and 'Assisted tracking' in reason
 assert 'two crossing frames' in d['action']


def test_detour_inside_crossing_endpoints_flagged_from_route():
 t=track([-2,2,5,8,12]);t['observations'][2]['foot_y']=20
 speed,_,_=gate_speed.diagnose(t,{'fps':30},gate())
 assert speed['route_outside_marked_corridor'] and speed['equivalent_rate']
 assert not speed['extended_lines_used']


def test_human_contacts_resolve_jitter_without_changing_model_observations():
 t=track([-2,2,-2,2,8,12]);before=copy.deepcopy(t['observations'])
 assert gate_speed.diagnose(t,{'fps':30},gate())[2]['code']=='multiple_crossings'
 t['speed_contacts']={'0_crossing':{'frame':10,'point':[0,5]},'1_crossing':{'frame':40,'point':[10,5]}}
 speed,_,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['code']=='human_contacts' and speed['source']=='reviewed_gate_contacts'
 assert speed['crossings'][1]['quality']=='single_crossing_frame' and speed['timing_bound_mph'][0]<speed['median_mph']<speed['timing_bound_mph'][1]
 assert t['observations']==before



def test_contact_api_preserves_partial_and_invalid_drafts_and_audits(tmp_path,monkeypatch):
 from cyclescope.service import main
 from fastapi import HTTPException
 monkeypatch.setattr(main,'DATA',tmp_path);monkeypatch.setattr(main.repository,'analyze',lambda s:{})
 monkeypatch.setattr(main.gate_speed,'config',lambda *a:gate())
 jid='fixture123';(tmp_path/jid).mkdir();t=track([-2,2,5]);s=dict(id=jid,status='ready',tracks=[t],meta={'fps':30,'frames':100,'width':120,'height':80})
 main.save(jid,s)
 main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=10,point=[1,5]))
 out=main.load(jid);assert out['tracks'][0]['speed_contacts']['0_crossing']['frame']==10
 assert len(out['speed_contact_audit'])==1
 with pytest.raises(HTTPException):main.save_speed_contact(jid,1,main.SpeedContact(line=1,side='crossing',frame=101,point=[1,5]))
 assert len(main.load(jid)['speed_contact_audit'])==1


def test_jump_targets_keep_line_identity_and_before_after_brackets():
 t=track([-2,2,8,12]);_,_,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert [(v['line'],v['side'],v['frame'])for v in d['jump_targets']]==[(1,'before',0),(1,'after',1),(2,'before',2),(2,'after',3)]
 t['observations'][3]['frame']=7
 _,_,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['jump_targets'][-1]['line']==2
 assert d['jump_targets'][-1]['side']=='after gap' and d['jump_targets'][-1]['frame']==6
 t=track([12,14,16]);_,_,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['jump_targets'][0]['kind']=='track_start'


def test_short_gap_yields_coarse_speed_and_bracket_bounds_without_new_labels():
 t=track([-1,1,9,11])
 for row,frame in zip(t['observations'],[1,2,50,65]):row['frame']=frame
 before=copy.deepcopy(t)
 speed,reason,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert d['code']=='coarse_gate' and speed['coarse_timing']
 assert speed['source']=='automatic_gate_coarse'
 assert speed['maximum_crossing_gap_s']==.5
 assert speed['timing_bound_mph'][0]<speed['median_mph']<speed['timing_bound_mph'][1]
 assert 'No extra clicks required' in d['action'] and t==before
 # Long missing interval or ambiguous crossing order must remain unavailable.
 t['observations'][-1]['frame']=95
 assert gate_speed.diagnose(t,{'fps':30},gate())[0] is None



def test_two_crossing_frames_compute_without_before_after_clicks_and_keep_legacy():
 t=track([-1,1,9,11]);t['speed_contacts']={
  '0_before':{'frame':1,'point':[-1,5]},'0_after':{'frame':2,'point':[1,5]},
  '1_before':{'frame':61,'point':[9,5]},'1_after':{'frame':62,'point':[11,5]}}
 original=copy.deepcopy(t['speed_contacts'])
 t['speed_contacts']['0_crossing']={'frame':10,'point':[0,5]}
 assert gate_speed.human_hits(t,{'fps':30},gate()) is None
 t['speed_contacts']['1_crossing']={'frame':70,'point':[10,5]}
 speed,_,d=gate_speed.diagnose(t,{'fps':30},gate())
 assert speed['annotation_method']=='two_crossing_frames'
 assert speed['median_mph']==pytest.approx(25/2*3600/5280)
 assert speed['timing_bound_mph'][0]<speed['median_mph']<speed['timing_bound_mph'][1]
 assert len(d['jump_targets'])==2 and d['jump_targets'][0]['side']=='crossing'
 assert {k:v for k,v in t['speed_contacts'].items()if not k.endswith('_crossing')}==original


def test_excel_distance_owner_confirmation_keeps_geometry_separate():
 g={**gate(),'provenance':{'workbook':{'feet':25,'source':'excel'}}}
 out=gate_speed.confirmed_distance(g)
 assert out['distance_basis']=='owner_confirmed_excel_zone_equals_yellow_lines'
 assert out['distance_feet']==25 and out['provenance']==g['provenance']



def test_two_click_api_computes_after_second_save_and_correction_preserves_other(tmp_path,monkeypatch):
 from cyclescope.service import main
 monkeypatch.setattr(main,'DATA',tmp_path)
 monkeypatch.setattr(main.repository,'_analyze',lambda s:dict(speeds={},speed_status={}))
 monkeypatch.setattr(main.gate_speed,'config',lambda *a:gate())
 jid='fixture123';(tmp_path/jid).mkdir();t=track([-1,1,9,11]);original=copy.deepcopy(t['observations'])
 main.save(jid,dict(id=jid,status='ready',tracks=[t],meta={'fps':30,'frames':100,'width':120,'height':80}))
 first=main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=10,point=[0,5]))
 assert first['analysis']['speeds'].get('1',{}).get('source')!='reviewed_gate_contacts'
 second=main.save_speed_contact(jid,1,main.SpeedContact(line=1,side='crossing',frame=70,point=[10,5]))
 assert second['analysis']['speeds']['1']['annotation_method']=='two_crossing_frames'
 saved_second=copy.deepcopy(second['tracks'][0]['speed_contacts']['1_crossing'])
 corrected=main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=12,point=[.2,5]))
 assert corrected['tracks'][0]['speed_contacts']['1_crossing']==saved_second
 assert corrected['tracks'][0]['observations']==original
 assert len(corrected['speed_contact_audit'])==3
 deleted=main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=0,point=[0,0],clear_line=True))
 assert '0_crossing' not in deleted['tracks'][0]['speed_contacts']
 assert deleted['tracks'][0]['speed_contacts']['1_crossing']==saved_second
 assert deleted['analysis']['speeds'].get('1',{}).get('source')!='reviewed_gate_contacts'
 assert len(deleted['speed_contact_audit'])==4
 cleared=main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=0,point=[0,0],clear=True))
 assert not cleared['tracks'][0].get('speed_contacts')


def test_refresh_returns_inherited_lines_without_persisting_them(tmp_path,monkeypatch):
 from cyclescope.service import main
 import json
 monkeypatch.setattr(main,'DATA',tmp_path)
 monkeypatch.setattr(main.repository,'analyze',lambda s:{})
 monkeypatch.setattr(main.gate_speed,'config',lambda *a:gate())
 jid='fixture123';(tmp_path/jid).mkdir()
 state=dict(id=jid,status='ready',tracks=[])
 out=main.refresh(jid,state)
 assert out['timing_gate']==gate()
 assert 'timing_gate' not in json.loads((tmp_path/jid/'state.json').read_text())


def test_load_retires_legacy_clicks_without_inventing_crossing_points(tmp_path,monkeypatch):
 from cyclescope.service import main
 from pydantic import ValidationError
 monkeypatch.setattr(main,'DATA',tmp_path)
 jid='fixture123';(tmp_path/jid).mkdir()
 main.save(jid,dict(tracks=[dict(id=45,speed_contacts={'0_before':{'frame':1},'1_after':{'frame':5},'1_crossing':{'frame':4}})]))
 assert main.load(jid)['tracks'][0]['speed_contacts']=={'1_crossing':{'frame':4}}
 with pytest.raises(ValidationError):main.SpeedContact(line=0,side='before',frame=1,point=[0,0])
