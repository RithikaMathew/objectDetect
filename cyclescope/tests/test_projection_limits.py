from experiments.projection_limits.geometry import fit, validate, project
import pytest
import numpy as np
from cyclescope.service.projective_view import records,limit_data


def test_custom_coordinates():
    corners=validate([[10,20],[10,120],[210,20],[210,120]])
    assert np.allclose(project(corners,[[110,70]]),[[.5,.5]])
    with pytest.raises(ValueError):
        validate([[10,20],[10,120],[210,120],[210,20]])


def test_spatial_replay():
    snapshots,pose,_=limit_data()
    for row in snapshots['rows']:
        r=records()[row['video'],row['track']]
        for name in ['inside','across50','edge_strip','full_frame']:
            result=fit(r,name,detail=True)
            assert result.get('mph')==pytest.approx(row[name])
            assert result['n']==sum(p['used'] for p in result.get('points',[]))
        assert row['homography']==r['frozen']
