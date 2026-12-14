import json

import pytest

from cyclescope.service import gate_speed, main, timing_setup


def test_saved_pairs_use_independent_distances_and_marks(tmp_path):
    base = dict(id='fixture', name='Camera', meta=dict(width=720,height=480,fps=30))
    def lines(a,b):
        return [[[a,100],[a,300]],[[b,100],[b,300]]]

    body=main.TimingSetup(lines=lines(10,20),distance_feet=25,
        additional_pairs=[dict(lines=lines(100,200),distance_feet=46)])
    timing_setup.save(tmp_path,base,body)
    primary,secondary=gate_speed.pairs(gate_speed.config(tmp_path,base))
    assert (primary['distance_feet'],secondary['distance_feet'],secondary['line_offset'])==(25,46,2)
    second_id=secondary['pair_id']
    saved=json.loads(timing_setup.registry(tmp_path).read_text())
    assert saved[0]['additional_pairs'][0]['id']==second_id

    mark1=dict(frame=0,point=[100,200])
    mark2=dict(frame=90,point=[200,200])
    track=dict(id=1,cls='cyclist',source='repository',
        timing_pair_contacts={second_id:{'0_crossing':mark1,'1_crossing':mark2}})
    base['tracks']=[track]
    output=dict(speeds={},speed_status={})
    gate_speed.apply(tmp_path,base,output)
    speed=output['speeds']['1']
    assert speed['timing_pair_id']==second_id
    assert speed['median_mph']==pytest.approx(46*3600/(3*5280))
    assert not gate_speed.pair_track(track,primary).get('speed_contacts')
    assert 'Lines 3–4' in output['speed_status']['1']

    edit=main.TimingSetup(lines=primary['lines'],distance_feet=25,
        additional_pairs=[dict(id=second_id,lines=secondary['lines'],distance_feet=46)])
    timing_setup.save(tmp_path,base,edit)
    assert gate_speed.pairs(base['timing_gate'])[1]['pair_id']==second_id
    other=dict(id='other',name='Camera',meta=base['meta'])
    timing_setup.save(tmp_path,other,main.TimingSetup(reuse_id=base['camera_view_id']))
    assert gate_speed.pairs(other['timing_gate'])[1]['distance_feet']==46


def test_crossings_from_different_pairs_do_not_make_a_speed(tmp_path):
    state=dict(id='fixture',name='Camera',meta=dict(width=720,height=480,fps=30))
    timing_setup.save(tmp_path,state,main.TimingSetup(
        lines=[[[10,100],[10,300]],[[20,100],[20,300]]],distance_feet=25,
        additional_pairs=[dict(lines=[[[30,100],[30,300]],[[40,100],[40,300]]],distance_feet=46)]))
    pair=gate_speed.pairs(state['timing_gate'])[1]
    state['tracks']=[dict(id=1,cls='cyclist',source='repository',
        speed_contacts={'0_crossing':dict(frame=20,point=[10,200])},
        timing_pair_contacts={pair['pair_id']:{'1_crossing':dict(frame=200,point=[40,200])}})]
    output=dict(speeds={},speed_status={})
    gate_speed.apply(tmp_path,state,output)
    assert output['speeds']=={}


def test_contact_click_assigns_solid_line_and_timing_pair(tmp_path, monkeypatch):
    state=dict(id='fixture',name='Camera',meta=dict(width=720,height=480,fps=30,frames=300),
               tracks=[dict(id=1,cls='cyclist',source='repository')])
    timing_setup.save(tmp_path,state,main.TimingSetup(
        lines=[[[10,100],[10,300]],[[80,100],[80,300]]],distance_feet=25,
        additional_pairs=[dict(lines=[[[150,100],[150,300]],[[220,100],[220,300]]],distance_feet=46)]))
    monkeypatch.setattr(main,'load',lambda _:state)
    monkeypatch.setattr(main,'refresh',lambda _,saved:saved)
    pair=gate_speed.pairs(state['timing_gate'])[1]
    reply=main.save_speed_contact('fixture',1,main.SpeedContact(
        line=0,side='crossing',frame=100,point=[220,200],identify_line=True))
    assert reply['contact_assignment']==dict(pair_id=pair['pair_id'],line=1,line_offset=2)
    assert '1_crossing' in state['tracks'][0]['timing_pair_contacts'][pair['pair_id']]
    assert not state['tracks'][0].get('speed_contacts')
    with pytest.raises(main.HTTPException,match='solid timing line'):
        main.save_speed_contact('fixture',1,main.SpeedContact(
            line=0,side='crossing',frame=100,point=[220,50],identify_line=True))

    with pytest.raises(main.HTTPException,match='other solid line'):
        main.save_speed_contact('fixture',1,main.SpeedContact(
            line=0,side='crossing',frame=101,point=[220,200],identify_line=True,
            pair_id=pair['pair_id'],other_than_line=1))
    assert state['tracks'][0]['timing_pair_contacts'][pair['pair_id']]['1_crossing']['frame']==100
    reply=main.save_speed_contact('fixture',1,main.SpeedContact(
        line=1,side='crossing',frame=140,point=[150,200],identify_line=True,
        pair_id=pair['pair_id'],other_than_line=1))
    assert reply['contact_assignment']['line']==0

    # Just past the tip of a short stripe still identifies its finite segment.
    reply=main.save_speed_contact('fixture',1,main.SpeedContact(
        line=1,side='crossing',frame=141,point=[150,310],identify_line=True,
        pair_id=pair['pair_id'],other_than_line=1))
    assert reply['contact_assignment']==dict(pair_id=pair['pair_id'],line=0,line_offset=2)
    assert state['tracks'][0]['timing_pair_contacts'][pair['pair_id']]['1_crossing']['frame']==100
