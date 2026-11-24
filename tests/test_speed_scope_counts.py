import copy
import json
import pytest
from cyclescope.service import gate_speed, count_comparison, repository
from test_automatic_gate_speed import track,gate


def test_vehicle_yellow_line_speed_and_pedestrian_exclusion(monkeypatch,tmp_path):
 vehicles=[]
 for i,cls in enumerate(('cyclist','car','truck','bus','motorcycle','person'),1):
  t=track([-2.5,2.5,7.5,12.5]);t.update(id=i,cls=cls,deleted=False);vehicles.append(t)
 s=dict(tracks=vehicles,meta=dict(fps=1),speed_overrides={'6':dict(mph=8,reason='legacy pedestrian override')})
 monkeypatch.setattr(gate_speed,'config',lambda *a:gate())
 monkeypatch.setattr(repository,'_analyze',lambda s:dict(speeds={'6':{'median_mph':3}},speed_status={},events=[]))
 out=repository.analyze(s)
 assert set(out['speeds'])=={'1','2','3','4','5'}
 assert '6' not in out['computed_speeds'] and '6' not in out['trajectory_speeds']
 assert out['speeds']['2']['median_mph']==pytest.approx(25/2*3600/5280)


def test_person_override_rejected_and_vehicle_contacts_allowed(tmp_path,monkeypatch):
 from cyclescope.service import main
 from fastapi import HTTPException
 monkeypatch.setattr(main,'DATA',tmp_path);monkeypatch.setattr(repository,'analyze',lambda s:{})
 monkeypatch.setattr(gate_speed,'config',lambda *a:gate())
 jid='fixture123';(tmp_path/jid).mkdir()
 t=track([-1,1,9,11]);t.update(cls='person',deleted=False)
 main.save(jid,dict(id=jid,status='ready',tracks=[t],meta=dict(fps=30,frames=100,width=120,height=80)))
 with pytest.raises(HTTPException):main.set_speed(jid,1,main.SpeedOverride(mph=8,reason='not permitted'))
 t['cls']='car';main.save(jid,dict(id=jid,status='ready',tracks=[t],meta=dict(fps=30,frames=100,width=120,height=80)))
 saved=main.save_speed_contact(jid,1,main.SpeedContact(line=0,side='crossing',frame=10,point=[0,5]))
 assert saved['tracks'][0]['speed_contacts']['0_crossing']['frame']==10


def test_source_linked_hour_counts_not_name_guesses_and_short_clips(tmp_path,monkeypatch):
 monkeypatch.setattr(count_comparison,'ROOT',tmp_path)
 path=tmp_path/'reports/positive_cyclist_hours/run/manifest.json';path.parent.mkdir(parents=True)
 path.write_text(json.dumps(dict(hours=[dict(hour='2019-11-12T08:00:00',source_path='/archive/hour.mp4',study_bicycles=6,study_interval_count=4)],source_sha256={'counts.xls':'sourcehash'})))
 s=dict(status='ready',name='Anything 999 cyclists',clip_start_s=0,clip_end_s=3599,remote_source=dict(path='/archive/hour.mp4',manifest=str(path),hour='2019-11-12T08:00:00'),tracks=[dict(id=1,cls='cyclist',reviewed=True),dict(id=2,cls='cyclist',source='manual'),dict(id=3,cls='cyclist',deleted=True),dict(id=4,cls='person')])
 out=count_comparison.summarize(s)
 assert out['expected_cyclists']==6 and out['current_cyclist_tracks']==2 and out['difference']==-4
 assert out['reviewed_cyclist_tracks']==1 and out['workbook_sources']==['counts.xls']
 s['clip_end_s']=900;out=count_comparison.summarize(s)
 assert out['expected_cyclists']==6 and out['difference'] is None and not out['comparable']
 s['remote_source']['manifest_sha256']='wrong'
 assert count_comparison.summarize(s)['expected_cyclists'] is None
 s.pop('remote_source');assert count_comparison.summarize(s)['expected_cyclists'] is None
