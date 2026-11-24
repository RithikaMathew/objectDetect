from cyclescope.service.site_inventory import read_inventory


def test_supplied_inventory_preserves_sites_fields_and_scopes():
    data=read_inventory()
    assert data['status']=='available'
    assert data['record_count']==97
    assert data['named_sites']==96
    assert len(data['records'])==97
    assert len(data['fields'])==32
    assert data['count_years']=={'2019':26,'2021':26,'2022':12,'2023':19,'2024':11,'Unknown':2}
    sites={r['attributes']['ID']:r for r in data['sites']}
    pleasant=sites[26]
    assert pleasant['attributes']['Total_Bicy']==110
    assert pleasant['attributes']['Most_Recen']=='2019-11-12'
    assert abs(pleasant['coordinates']['latitude']-28.183561)<1e-6
    assert abs(pleasant['coordinates']['longitude']+81.439483)<1e-6
    assert sites[25]['attributes']['Total_Bicy']==210
    assert sites[81]['coordinates']!=sites[25]['coordinates']
    assert all(r['coordinates']['source_z']==0 for r in data['records'])
    assert all(len(s['sha256'])==64 for s in data['sources'])
    assert any('conflicts' in f for f in sites[84]['flags'])
    assert all(r['flags'] for r in data['sites'] if not r['attributes']['Most_Recen'])


def test_missing_bundle_is_explicit(tmp_path):
    assert read_inventory(tmp_path)['status']=='unavailable'
