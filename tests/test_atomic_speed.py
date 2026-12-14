import pytest

from cyclescope.service import atomic_speed, gate_speed, live_speed, speed_methods
from cyclescope.service.speed_registry import ATOMIC


def test_pleasant_hill_12_interpolates_the_entire_crossing_bracket():
    # Reduced fixture from 16f2efafd3 track 12. Translate both line
    # intersections to vertical lines while preserving their fractions.
    lo, hi = 72346, 72361
    first, second = 72397, 72398
    u, v = .39358571217, .16047285496
    track = {'source':'detector','observations':[
        {'frame':frame+1,'foot_x':x,'foot_y':10,'box_w':40}
        for frame,x in [(lo,0),(hi,10),(first,20),(second,30)]
    ]}
    gate={'id':'pleasant-hill','lines':[[[10*u,0],[10*u,20]],[[20+10*v,0],[20+10*v,20]]],
          'distance_feet':25, 'assumption':'saved gate', 'provenance':{}}
    meta={'fps':29.97}
    pts=[index/29.97 for index in range(second+1)]
    pts[lo]=2414.1442676489387-u*.5005
    pts[hi]=pts[lo]+.5005
    pts[first]=2415.6543323372784-v*.033367
    pts[second]=pts[first]+.033367
    hits,_,_=live_speed.estimate(track,meta,gate,pts,allow_gap=True)
    assert hits[0]['frame']==pytest.approx(72351.90378568,abs=1e-7)
    assert hits[0]['pts']==pytest.approx(pts[lo]+u*(pts[hi]-pts[lo]),abs=1e-8)
    assert speed_methods.pair_clock(list(hits.values()),meta,25)[1]==pytest.approx(11.29,abs=.02)
    _,_,legacy=gate_speed.diagnose(track,meta,gate)
    assert legacy['suggested_crossings']['0_crossing']['frame']==72352


def test_original_box_excludes_manual_keyframes():
    track={'source':'manual','keys':{'0':[0,0,10,20],'4':[40,0,50,20]}}
    assert live_speed.anchors(track,corrections=False)==[]
    assert len(live_speed.anchors(track))==2


def test_recovered_boxes_augment_anchors_without_overwriting_observed_boxes():
    track={'source':'detector','observations':[
        {'frame':1,'foot_x':2,'foot_y':3,'box_w':4},
        {'frame':3,'foot_x':8,'foot_y':9,'box_w':6},
    ]}
    anchors=live_speed.anchors(track,corrections=False,recovered_boxes={
        '0':[100,100,120,140], '1':[10,10,16,24],
    })
    assert anchors==[(0,(2,3,4)),(1,(13,24,6)),(2,(8,9,6))]


def test_atomic_holdout_only_shows_already_recorded_direction_shift(monkeypatch):
    monkeypatch.setattr(speed_methods,'partition',lambda _: 'test')
    monkeypatch.setattr(speed_methods,'read',lambda _: {
        'reserved':{'2':{'1':{'frame':18,'point':[0,10]}}}
    })
    state={'id':'reserved','meta':{'fps':30}}
    gate={'lines':[[[0,0],[0,20]],[[25,0],[25,20]]],'distance_feet':25}
    data=atomic_speed.comparison(state,{'id':2},gate,live={'methods':{'pose':{'1':{'frame':99}}}})
    assert [m['id'] for m in data['methods']]==['manual','direction_shift']
    assert {m['id'] for m in data['unavailable_methods']}==set(ATOMIC)-{'direction_shift'}
    assert data['methods'][1]['crossings'][0]['frame']==18


def test_queue_decision_preserves_crossings_and_completed_review(monkeypatch):
    from cyclescope.service import main

    track={'id':12,'cls':'cyclist','speed_contacts':{'0_crossing':{'frame':100}}}
    state={'status':'ready','tracks':[track],'review_completion':{'saved':'earlier'}}
    saved=[]
    monkeypatch.setattr(main,'load',lambda _:state)
    monkeypatch.setattr(main,'save',lambda video,data:saved.append((video,data)))
    decision=main.set_speed_queue_decision('video',12,main.SpeedQueueDecision(status='no_speed',note=' Turned before Line 2 '))
    assert decision=={'status':'no_speed','note':'Turned before Line 2'}
    assert saved[0][1]['speed_queue_decisions']['12']==decision
    assert track['speed_contacts']=={'0_crossing':{'frame':100}}
    assert state['review_completion']=={'saved':'earlier'}
    main.set_speed_queue_decision('video',12,main.SpeedQueueDecision(status='pending'))
    assert state['speed_queue_decisions']=={}


def test_location_inventory_counts_automatic_recovery_separately_from_assisted(tmp_path, monkeypatch):
    from cyclescope.service import location_speed_inventory as inventory

    video_id='review-test-video'
    state={'id':video_id,'tracks':[{'id':4,'cls':'cyclist'}]}
    row={'id':video_id,'name':'Test video','speeds':{},'segments':{}}
    baseline={'methods':[
        {'id':'original_box','mph':None,'crossings':[{'slot':0}],'reason':'One crossing','line_notes':{}},
        {'id':'pose','mph':None,'crossings':[{'slot':0}],'reason':'One crossing','line_notes':{}},
    ]}
    proposals={
        'original_box':{'automatic':{'mph':10.5,'crossings':[{'slot':1}]}},
        'pose':{'assisted':{'mph':10.1,'crossings':[{'slot':1}]}},
    }
    monkeypatch.setattr(inventory.gate_speed,'config',lambda *args: {})
    monkeypatch.setattr(inventory.speed_method_results,'development_pairs',lambda: [])
    monkeypatch.setattr(inventory.speed_method_jobs,'inspect',lambda *args: ({'status':'ready'},{}))
    monkeypatch.setattr(inventory.atomic_speed,'comparison',lambda *args: baseline)
    monkeypatch.setattr(inventory.guided_recovery,'review',lambda *args: proposals)

    rider,=inventory.riders_for_video(tmp_path,tmp_path,row,None,state)
    assert rider['speeds']=={'original_box':10.5}
    assert rider['recovered_methods']==['original_box']
    assert rider['assisted_methods']==['pose']
    assert rider['missing_crossing']==['YOLO11n-Pose']
