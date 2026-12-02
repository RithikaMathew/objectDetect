import copy
import numpy as np
from cyclescope.service import interaction_review as r, pixel_interactions as p
from test_pixel_interactions import rows, ZONE


def event(a,b):
    ttc,pet=p.evaluate_pair(a,b,ZONE,2.)
    return dict(cyclist_id=1,other_id=2,time_s=pet.get('time_s',0),metrics=dict(ttc=ttc,pet=pet))


def test_overlap_preserves_raw_zero_and_marks_unknown_boundaries():
    a=rows([(40+i,50) for i in range(8)]);e=event(a,a);original=copy.deepcopy(e['metrics'])
    summary=r.annotate([e],[({'id':1,'cls':'cyclist'},a),({'id':2,'cls':'car'},a)],ZONE,2.)
    assert e['metrics']==original
    assert e['metrics']['pet']['value_s']==0
    d=e['review_diagnostics']['pet']
    assert d['kind']=='simultaneous_image_overlap' and not d['sequential_pet_applicable']
    assert d['episodes'][0]['boundary_status']=='truncated_or_missing'
    assert d['episodes'][0]['duration_bounds_s'] is None
    assert summary['pet_categories']=={'simultaneous_image_overlap':1}


def test_supported_overlap_duration_at_selected_cell():
    a=rows([(0,50),(0,50),(50,50),(50,50),(50,50),(90,50),(90,50)])
    d=r.overlap_diagnostic(a,a,{'cell':[25,25],'time_s':.1},2.,ZONE)
    span=d['episodes'][0]
    assert span['boundary_status']=='observed_brackets'
    assert span['observed_span_s']>0
    assert span['duration_bounds_s'][1]>span['observed_span_s']


def test_sequential_pet_is_not_recoded_as_overlap():
    a=rows([(10+5*i,50) for i in range(15)]);b=rows([(10+5*i,50) for i in range(15)],start=40)
    e=event(a,b);original=copy.deepcopy(e['metrics'])
    r.annotate([e],[({'id':1,'cls':'cyclist'},a),({'id':2,'cls':'car'},b)],ZONE,2.)
    assert e['metrics']==original
    assert e['review_diagnostics']['pet']['kind']=='sequential_pet'


def test_fragment_flags_preserve_ids_and_require_same_class_proximity():
    a=rows([(10,10)]);b=rows([(11,10)],start=2);far=rows([(90,90)],start=2)
    items=[({'id':1,'cls':'car'},a),({'id':2,'cls':'car'},b),({'id':3,'cls':'person'},b),({'id':4,'cls':'car'},far)]
    original=copy.deepcopy(items)
    flags=r.fragmentation_flags(items)
    assert flags[1][0]['ids']==[1,2] and not flags.get(3) and not flags.get(4)
    assert [t for t,_ in items]==[t for t,_ in original]
    assert len(items)==4


def test_fragmentation_does_not_bridge_long_gaps_or_overlap_tracks():
    a=rows([(10,10),(10,10)]);b=rows([(10,10)],start=40)
    assert not r.fragmentation_flags([({'id':1,'cls':'car'},a),({'id':2,'cls':'car'},b)])


def test_stationary_requires_observed_continuity_and_enough_time():
    a=rows([(20,20)]*30)
    assert r.stationary_flag(a,.7)['code']=='low_image_motion_vehicle'
    assert r.stationary_flag(a[:3],.1) is None
    a[15]['run']=1
    assert r.stationary_flag(a,.7) is None


def test_multiple_vehicle_flags_are_not_identity_merges():
    a=rows([(40+i,50) for i in range(8)]);events=[];items=[({'id':1,'cls':'cyclist'},a)]
    for tid in (2,3,4):
        e=event(a,a);e['other_id']=tid;events.append(e);items.append(({'id':tid,'cls':'car'},a))
    r.annotate(events,items,ZONE,2.)
    assert len(events)==3 and [e['other_id'] for e in events]==[2,3,4]
    assert all(not e['review_diagnostics']['identities_merged'] for e in events)
    assert all(any(f['code']=='multiple_vehicle_neighborhood' for f in e['review_diagnostics']['flags']) for e in events)


def test_duplicate_flag_needs_sustained_shared_observed_proxy_overlap():
    a=rows([(20+i,20) for i in range(8)])
    assert r.duplicate_flag(1,2,a,a)['shared_observed_frames']==8
    assert r.duplicate_flag(1,2,a,a[:2]) is None
    assert r.duplicate_flag(1,2,a,rows([(80+i,20) for i in range(8)])) is None
    assert r.duplicate_flag(1,2,a,rows([(20+i,20) for i in range(8)],start=20)) is None
