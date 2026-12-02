"""Estimator-specific invariance checks. No production thresholds are modified.

Tolerances: 1e-6 s for pixel float32 intersection; 1e-9 s for metric float64.
Consistent scaling transforms footprints and grid, not just centre positions.
"""
import copy
import numpy as np
import pytest
from cyclescope.service import pixel_interactions as p, repository
from clearance_metrics import collision_ttc, pet_cells
from test_pixel_interactions import rows, ZONE

FACTORS=[.5,.75,1.25,1.5]


def transform(rr,factor):
    out=copy.deepcopy(rr)
    for r in out:r['xy']*=factor;r['half']*=factor
    return out


def fixtures(name):
    if name=='crossing':return rows([(10+2*i,50) for i in range(6)]),rows([(50,10+2*i) for i in range(6)])
    if name=='parallel':return rows([(10+i,20) for i in range(8)]),rows([(10+i,70) for i in range(8)])
    if name=='sequential':return rows([(10+5*i,50) for i in range(15)]),rows([(10+5*i,50) for i in range(15)],start=40)
    if name=='overlap':
        a=rows([(40+i,50) for i in range(8)]);return a,copy.deepcopy(a)
    if name=='missing':
        a=rows([(10+i,20) for i in range(8)]);b=rows([(10+i,70) for i in range(8)])
        for rr in (a,b):
            for i,r in enumerate(rr):r['frame']*=3;r['run']=i
        return a,b
    return rows([(10-i,20) for i in range(6)]),rows([(80+i,70) for i in range(6)])


@pytest.mark.parametrize('factor',FACTORS)
@pytest.mark.parametrize('name',['crossing','parallel','sequential','overlap','missing','no_conflict'])
def test_pixel_consistent_uniform_scaling_preserves_status_times_and_eligibility(name,factor):
    a,b=fixtures(name)
    before=p.evaluate_pair(a,b,ZONE,2.)
    after=p.evaluate_pair(transform(a,factor),transform(b,factor),ZONE*factor,2.*factor)
    for x,y in zip(before,after):
        assert x['status']==y['status']
        assert x['eligibility']['eligible']==y['eligibility']['eligible']
        assert x['value_s']==pytest.approx(y['value_s'],abs=1e-6) if x['value_s'] is not None else y['value_s'] is None
        assert x.get('simultaneous_occupancy')==y.get('simultaneous_occupancy')


@pytest.mark.parametrize('factors',[(.8,1.),(1.2,1.),(1.,.8),(1.,1.2)])
def test_axis_scaled_full_rectangles_preserve_ideal_ttc(factors):
    a,b=fixtures('crossing');am=p.motion(a);bm=p.motion(b);frame=max(am)
    before=p.swept(am[frame],bm[frame],1.,ZONE)
    scale=np.array(factors)
    aa=copy.deepcopy(am[frame]);bb=copy.deepcopy(bm[frame])
    for r in (aa,bb):
        for key in ('xy','velocity','half'):r[key]*=scale
    assert p.swept(aa,bb,1.,np.asarray(ZONE*scale,np.float32))==pytest.approx(before,abs=1e-6)


@pytest.mark.parametrize('factor',FACTORS)
def test_calibrated_geometric_ttc_and_scaled_grid_pet(factor):
    rel=np.array([10.,2.]);vel=np.array([-2.,-.4]);half=np.array([2.,1.])
    assert collision_ttc(rel*factor,vel*factor,half*factor)==pytest.approx(collision_ttc(rel,vel,half),abs=1e-9)
    a,b=fixtures('sequential');convert=lambda rr,f:{r['frame']:{'t':r['t'],'xy':r['xy']*f} for r in rr}
    before=pet_cells(convert(a,1),convert(b,1),((4.,4.),(4.,4.)),np.eye(2),cell=2.)
    after=pet_cells(convert(a,factor),convert(b,factor),((4*factor,4*factor),(4*factor,4*factor)),np.eye(2),cell=2.*factor)
    assert before==pytest.approx(after,abs=1e-9)


def test_mapping_only_scale_with_fixed_physical_footprints_is_not_invariant():
    # Existing metre-footprint assumptions stay fixed when only the map is scaled.
    rel=np.array([10.,0.]);vel=np.array([-2.,0.]);half=np.array([2.,1.])
    assert collision_ttc(rel*.5,vel*.5,half)!=collision_ttc(rel,vel,half)


def test_fixed_pixel_grid_changes_occupancy_under_mapping_only_scale():
    a=rows([(2.1,2.1)]);b=rows([(3.9,2.1)])
    # Narrow observed proxies occupy one common 8px cell initially, but not after scaling.
    for r in a+b:r['half']=np.array([.01,.01])
    count=lambda aa,bb:bool(p.occupancy(aa,8.,ZONE).keys()&p.occupancy(bb,8.,ZONE).keys())
    assert count(a,b)
    assert not count(transform(a,3),transform(b,3))


@pytest.mark.parametrize('factor',FACTORS)
def test_full_calibrated_estimator_mapping_scale_sensitivity_with_fixed_assumptions(factor):
    from clearance_metrics import pair_metrics
    def path(vehicle=False):
        return [dict(frame=i,t=i*.05,xy=np.array([10-i*.1 if vehicle else i*.1,0.]),
                     pixel=np.array([10-i*.1 if vehicle else i*.1,0.]),inside=True,box_w=1.) for i in range(20)]
    a,b=path(),path(True)
    before=pair_metrics(a,b,'car',np.array([1.,0.]),np.eye(3))
    after=pair_metrics(a,b,'car',np.array([1.,0.]),np.eye(3),scale=factor)
    assert before is not None and after is not None
    assert before['simultaneous_samples']==after['simultaneous_samples']
    assert before['min_collision_ttc_s']!=pytest.approx(after['min_collision_ttc_s'],abs=1e-9)
    # Fixed dimensions/grid are intentional here: this tests current-model sensitivity,
    # not the ideal consistently scaled-footprint invariance tested separately above.
