from pathlib import Path
from cyclescope.service.timing_evidence import inventory


def test_visibility_and_direction_specific_lengths_preserve_source_scope():
    data=inventory(Path(__file__).resolve().parents[2]);sites={r['site']:r for r in data['sites']}
    assert len(sites)==14
    assert sum(r['visibility']=='visible' for r in sites.values())==7
    assert sites['Silver Star']['visibility']=='not_observed'
    assert sites['Pleasant Hill']['visibility']=='visible'
    assert sites['Daniels']['visibility']=='one_line_observed'
    assert {n for d in sites['Pleasant Hill']['distances'] for n in d['feet']}=={25.}
    assert next(d['feet'] for d in sites['Baxter']['distances'] if d['direction']=='West')==[48.]
    assert next(d['feet'] for d in sites['Baxter']['distances'] if d['direction']=='East')==[25.]
    assert 'not independently surveyed' in data['distance_basis']


def test_absent_review_is_explicit(tmp_path):
    assert inventory(tmp_path)['sites']==[]
