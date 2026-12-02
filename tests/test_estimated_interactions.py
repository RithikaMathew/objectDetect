import copy
import numpy as np
from cyclescope.service import estimated_interactions as e,pixel_interactions as p,repository
from tests.test_pixel_interactions import state


def test_two_samples_can_supply_a_separate_estimated_velocity():
    rows=[dict(frame=f,t=f*.02,xy=np.array([f*2.,0]),run=0) for f in (0,1)]
    assert not p.motion(rows)
    assert e.secant_motion(rows)[0]['velocity'][0]==100


def test_estimates_do_not_replace_original_tracks_metrics_or_speeds(tmp_path):
    s=state();before=copy.deepcopy(s)
    events,info=p.analyze(tmp_path,s);out=dict(events=copy.deepcopy(events),speeds={'1':{'mph':4}})
    old=copy.deepcopy(out)
    e.attach(tmp_path,s,out)
    assert s==before and out['speeds']==old['speeds']
    for event in old['events']:
        new=next(x for x in out['events'] if x['key']==event['key'])
        assert new['metrics']==event['metrics']
    assert out['assisted_paths'] and out['estimated_interactions']['status']=='evaluated'
    for event in out['events']:
        if 'estimated_metrics' in event:assert event['estimated_metrics']['estimate_provenance']['independently_validated'] is False


def test_real_cyclist11_car14_estimated_metrics_leave_state_unchanged():
    import json
    from pathlib import Path
    path=Path('cyclescope/data/jobs/aa375a3a2d/state.json')
    if not path.exists():return # Local saved-video integration fixture, not distributed.
    raw=path.read_bytes();s=json.loads(raw)
    events,_=e.analyze(repository.ROOT,s);pair=next(x for x in events if x['key']=='11-14')
    assert pair['metrics']['ttc']['status']=='calculated'
    assert pair['metrics']['ttc']['value_s']>=0
    assert pair['metrics']['pet']['simultaneous_occupancy'] is True
    assert path.read_bytes()==raw


def test_sparse_crossing_parallel_and_sequential_paths_have_distinct_results(tmp_path):
    def manual(tid,cls,first,last,start,end):
        return dict(id=tid,cls=cls,source='manual',keys={str(start):first,str(end):last},boxes=[[start,*first],[end,*last]],deleted=False)
    def scene(a,b):
        return dict(id='synthetic',meta={'width':100,'height':100,'fps':20,'frame_timestamps_s':[i*.05 for i in range(100)]},tracks=[a,b],decisions={})
    a=manual(1,'cyclist',[5,48,15,52],[85,48,95,52],0,20)
    b=manual(2,'car',[45,8,55,12],[45,88,55,92],0,20)
    crossing,_=e.analyze(tmp_path,scene(a,b))
    assert crossing and crossing[0]['metrics']['ttc']['status']=='calculated'
    parallel=manual(2,'car',[5,78,15,82],[85,78,95,82],0,20)
    events,info=e.analyze(tmp_path,scene(a,parallel))
    assert not events and info['pairs_evaluated']==1
    following=manual(2,'car',[5,48,15,52],[85,48,95,52],40,60)
    events,_=e.analyze(tmp_path,scene(a,following));pet=events[0]['metrics']['pet']
    assert pet['status']=='calculated' and pet['value_s']>0 and not pet['simultaneous_occupancy']


def test_less_than_two_anchors_and_discontinuous_tracks_are_not_filled(tmp_path):
    s=state()
    for t in s['tracks']:
        t.update(source='manual',keys={'0':[10,10,20,20]},boxes=[[0,10,10,20,20]])
    events,info=e.analyze(tmp_path,s)
    assert not events
    assert all(v['status']=='insufficient_anchors' for v in info['tracks'].values())
