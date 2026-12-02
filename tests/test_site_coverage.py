import hashlib
from pathlib import Path
from cyclescope.service import coverage,repository

ROOT=Path(__file__).resolve().parents[1]


def test_crosswalk_preserves_all_entries_without_inventing_camera_verification():
    data=repository.dashboard()['coverage_audit'];assert data['status']=='available'
    x=data['crosswalk'];assert len(x['entries'])==180 and len(x['sites'])==96
    assert sum(r['videos'] or 0 for r in x['entries'])==9085
    assert len({r['entry_id']for r in x['entries']})==180
    assert not any(r['verified_physical_match']for r in x['entries'])
    assert x['summary']['archive_entries']==179
    assert x['summary']['site_statuses']=={'single_candidate_archive_group':83,'ambiguous_or_weak_archive_only':10,'no_saved_candidate':3}
    tenth=[r for r in x['entries']if r['location']=='10th St']
    assert all([g['id']for g in r['gis_candidates']]==[71,72]for r in tenth)
    assert all(r['association_status']=='ambiguous_candidates'for r in tenth)
    assert next(r for r in x['entries']if r['location']=='New folder')['association_status']=='unmatched'
    assert next(r for r in x['sites']if r['gis_id']==68)['status']=='no_saved_candidate'


def test_lakemont_original_channels_hourly_totals_complete_and_sources_unchanged():
    path=ROOT/coverage.WORKBOOK;before=hashlib.sha256(path.read_bytes()).hexdigest()
    data=coverage.lakemont(ROOT)
    assert len(data['hours'])==48
    assert len(data['bicycle_intervals']['intervals'])==192
    assert len(data['pedestrian_intervals']['intervals'])==192
    assert data['totals']=={'bicycles':238,'pedestrians':179,'bicycle_southbound':137,'bicycle_northbound':101,'bicycle_lane':113,'bicycle_sidewalk':125,'bicycle_lane_with':108,'bicycle_lane_facing':5}
    assert data['duplicate_sheet_same_timed_count_rows']
    assert data['original_channel_cached_totals_match']
    assert data['hours'][0]['start']=='2019-05-01T00:00:00'
    assert data['hours'][-1]['end']=='2019-05-03T00:00:00'
    assert data['video_hours_listed']==48
    assert not data['physical_camera_match_verified']
    assert all(len(h['listed_paths'])==1 and h['clock_alignment']=='filename_inferred_not_verified' for h in data['hours'])
    assert len({h['listed_paths'][0] for h in data['hours']})==48
    assert all(h['camera_match']=='uncertain_saved_mapping_score_0.50' for h in data['hours'])
    assert before==hashlib.sha256(path.read_bytes()).hexdigest()


def test_other_sites_do_not_double_count_embedded_channels_or_mix_dates_as_truth():
    data=repository.dashboard()['coverage_audit'];rows={r['gis_id']:r for r in data['comparisons']}
    assert len(rows)==26
    assert all(w['csv_matches_original']for r in rows.values()for w in r['workbooks'])
    alafaya=next(w for w in rows[2]['workbooks']if w['embedded_other_site_bicycles'])
    assert alafaya['bicycles']==251 and alafaya['embedded_other_site_bicycles']==245
    assert alafaya['all_declared_channels_bicycles']==496
    assert rows[2]['scope']=='multiple_start_dates_not_one_matched_period'
    assert rows[2]['same_start_date_bicycles']==251
    assert rows[13]['scope']=='different_start_date'
    assert rows[4]['gis_minus_all_workbooks']==52
    assert rows[23]['gis_minus_all_workbooks']==-2
    assert rows[26]['workbooks'][0]['hours']==30.25


def test_missing_gis_is_explicit():
    assert coverage.build([],{'status':'unavailable'},[])['status']=='unavailable'
