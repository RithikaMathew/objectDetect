import json
from cyclescope.service import location_results as results


def test_only_completed_location_reviews_and_refresh(tmp_path, monkeypatch):
    def write(id, **extra):
        p=tmp_path/id/'state.json';p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(dict(id=id,name=id,camera_view_name='Pleasant Hill',status='ready',meta={'fps':30},tracks=[],**extra)))
        return p
    p=write('done',review_completion={'classes':['cyclist','person']})
    write('pending');write('research',research_label_only=True,review_completion={'classes':['cyclist']})
    monkeypatch.setattr(results.quality,'scorecard',lambda *args: {})
    monkeypatch.setattr(results.current_speed_comparison,'summarize',lambda root,state: {'speed_sample':len(state['tracks'])})
    report=results.collect(tmp_path,tmp_path,'Pleasant Hill')
    assert report['reviewed']==1 and report['ready']==2
    assert report['videos'][0]['counts']=={'cyclist':0}
    state=json.loads(p.read_text());state['tracks']=[{'id':1,'cls':'cyclist','source':'repository','boxes':[]},{'id':2,'cls':'person','deleted':True}];p.write_text(json.dumps(state))
    updated=results.collect(tmp_path,tmp_path,'Pleasant Hill')
    assert updated['videos'][0]['counts']=={'cyclist':1}
    assert json.loads(p.read_text())==state


def test_light_location_results_skip_quality_and_method_inventory(tmp_path, monkeypatch):
    p=tmp_path/'done'/'state.json';p.parent.mkdir()
    p.write_text(json.dumps(dict(id='done',name='Pleasant Hill · hour',camera_view_name='Pleasant Hill',
        status='ready',tracks=[],review_completion={'classes':['cyclist','person']})))
    other=tmp_path/'other'/'state.json';other.parent.mkdir()
    other.write_text(json.dumps(dict(id='other',name='Rinehart Path · hour',camera_view_name='Rinehart Path',
        status='ready',tracks=[{'id':i,'cls':'cyclist'} for i in range(1000)])))
    monkeypatch.setattr(results.quality,'scorecard',lambda *args: (_ for _ in ()).throw(AssertionError('quality loaded')))
    monkeypatch.setattr(results.current_speed_comparison,'summarize',lambda root,state:{'speed_sample':0,'measurements':[]})
    monkeypatch.setattr(results,'gis_sites',lambda *args:[])
    monkeypatch.setattr(results,'references',lambda *args:[])
    monkeypatch.setattr(results,'aggregate',lambda rows:{'included_ids':['done'],'videos':1,'hours':1})
    def inventory(*args,**kwargs):
        raise AssertionError('speed method inventory loaded')
    monkeypatch.setattr('cyclescope.service.location_speed_inventory.collect',inventory)
    remembered=[]
    remember=results.library.remember
    def remember_target(path,state):
        remembered.append(state['id'])
        return remember(path,state)
    monkeypatch.setattr(results.library,'remember',remember_target)

    report=results.collect(tmp_path,tmp_path,'Pleasant Hill',include_quality=False,
                           include_speed_inventory=False)

    assert report['cyclist_agreement'] is None
    assert report['speed_inventory'] is None
    assert report['videos'][0]['quality'] is None
    assert remembered==['done']


def test_cached_overview_is_labeled_with_changed_video_ids(tmp_path, monkeypatch):
    cache=tmp_path/'reports/location_review_results';cache.mkdir(parents=True)
    path=cache/'pleasant_hill_20261130.json'
    path.write_text(json.dumps(dict(location='Pleasant Hill Path',aggregate={'included_ids':['changed']},videos=[])))
    state=tmp_path/'cyclescope/data/jobs/changed/state.json';state.parent.mkdir(parents=True)
    state.write_text('{}')
    monkeypatch.setattr(results,'video_result',lambda *args,**kwargs: (_ for _ in ()).throw(AssertionError('live detail loaded')))

    report=results.collect(tmp_path,tmp_path,'Pleasant Hill Path',include_quality=False,
        include_speed_inventory=False,prefer_cached_overview=True)

    assert report['cached_snapshot']['changed_video_ids']==['changed']
    assert report['speed_inventory'] is None


def result_row(id,start,count,mph):
    return dict(id=id,excel=dict(comparable=True,interval_start=start,interval_minutes=60,expected_cyclists=3),
                counts={'cyclist':count,'person':1},speeds=dict(measurements=[{'mph':v} for v in mph],without_speed=0,sources={'automatic_gate':len(mph)}))


def test_aggregate_weights_individual_speeds_and_matches_intervals():
    rows=[result_row('a','2019-11-12T00:00:00',2,[10]),result_row('b','2019-11-12T01:00:00',4,[20,30])]
    out=results.aggregate(rows)
    assert out['cyclists']==6 and out['excel_cyclists']==6 and out['count_difference']==0
    assert out['mean_mph']==20 and out['speed_sample']==3 and out['hours']==2


def test_overlapping_and_unmatched_clips_excluded():
    rows=[result_row('a','2019-11-12T00:00:00',2,[10]),result_row('b','2019-11-12T00:30:00',4,[20]),
          dict(id='unmatched',excel={'comparable':False})]
    out=results.aggregate(rows)
    assert out['included_ids']==[] and len(out['excluded'])==3
    assert out['cyclists'] is None and out['mean_mph'] is None


def test_reference_uses_existing_exact_unit_workbook_records(tmp_path):
    path=tmp_path/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    path.parent.mkdir(parents=True)
    path.write_text('street,recomputed_mph\nPleasant Hill,10\nPleasant Hill,20\nBaxter,40\n')
    out=results.references(tmp_path,'Pleasant Hill Path')
    assert len(out)==1 and out[0]['mean_mph']==15 and out[0]['sample']==2
    assert out[0]['mapping']=='candidate_alias_not_verified'


def test_aggregate_retains_coverage_warning_and_actual_exclusion_reason():
    row=result_row('short','2019-11-12T00:00:00',2,[10])
    row['excel']['coverage_warning']='Video is 1.435 seconds short.'
    excluded=dict(id='long-gap',excel=dict(comparable=False,reason='Excel count available; video coverage is 400 seconds short.'))
    out=results.aggregate([row,excluded])
    assert out['included_ids']==['short']
    assert out['coverage_warnings'][0]['message']==row['excel']['coverage_warning']
    assert out['excluded'][0]['reason']==excluded['excel']['reason']


def test_manual_coverage_uses_one_complete_pair_per_cyclist(tmp_path):
    from cyclescope.service.speed_methods import manual_timing_pair

    lines = [[[0,0],[0,10]],[[10,0],[10,10]]]
    gate = dict(lines=lines, distance_feet=22,
                additional_pairs=[dict(id='other', lines=lines, distance_feet=44)])
    state = dict(id='fixture', meta=dict(fps=30))
    first = {'0_crossing':dict(frame=0, point=[0,5])}
    last = {'1_crossing':dict(frame=90, point=[10,5])}
    both = {**first, **last}

    def measure(primary, secondary):
        track = dict(id=1, speed_contacts=primary, timing_pair_contacts={'other':secondary})
        return manual_timing_pair(state, track, gate, tmp_path)

    pair, rider, mph = measure(first, both)
    assert pair['pair_id'] == 'other' and rider['speed_contacts'] == both
    assert mph == 10
    assert measure(both, both)[2] == 5
    assert measure(first, last)[2] is None
    assert measure({}, first)[1]['speed_contacts'] == first
