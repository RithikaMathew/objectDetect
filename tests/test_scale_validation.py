import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from pipeline.scale_validation import phase_a
from pipeline.scale_validation.estimators import ara
from pipeline.scale_validation.timebase import audit

class ScaleValidationTests(unittest.TestCase):
    def test_manifest_matches_18_originals_and_does_not_assert_truth(self):
        rows,excluded=phase_a.manifest(phase_a.ROOT)
        self.assertEqual(len(rows),18);self.assertEqual(len({r['camera'] for r in rows}),9)
        for r in rows:
            self.assertFalse(r['individual_speed_accuracy_available']);self.assertEqual(r['rider_matching'],'none')
            self.assertEqual(r['session_correspondence'],'not_established');self.assertGreater(r['reference_N'],0)
        self.assertEqual(len(excluded),9)

    def test_saved_speed_totals_and_ara_are_not_fabricated(self):
        rows,_=phase_a.manifest(phase_a.ROOT);speeds=phase_a.speeds(phase_a.ROOT,rows)
        manual=[r for r in speeds if r['estimator']=='historical_manual_path_distance_over_time']
        automatic=[r for r in speeds if r['estimator']=='saved_automatic_partial_track_estimate']
        self.assertEqual(len(manual),30);self.assertEqual(sum(r['speed_mph'] is not None for r in manual),29)
        self.assertEqual(len(automatic),32)
        self.assertTrue(all(r['speed_mph'] is None for r in speeds if r['estimator']=='ARA'))
        for site in phase_a.read(phase_a.ROOT/phase_a.COMPARISON):
            v=[r['speed_mph'] for r in automatic if r['site']==site['location']]
            self.assertAlmostEqual(np.mean(v),float(site['automatic_mean_mph']),places=2)

    def test_single_observation_does_not_get_a_bootstrap_interval(self):
        rows,_=phase_a.manifest(phase_a.ROOT)
        speeds=phase_a.speeds(phase_a.ROOT,rows)
        groups,_=phase_a.agreement(phase_a.ROOT,rows,speeds,iterations=40)
        single=[r for r in groups if r['n']==1]
        self.assertTrue(single)
        for row in single:
            self.assertIsNone(row['our_only_ci_low_mph'])
            self.assertIsNone(row['conditional_difference_low_mph'])
            self.assertEqual(row['our_ci_status'],'unavailable_single_observation')

    def test_ara_constant_velocity_and_missing_axis(self):
        H=np.eye(3);hull=np.array([[-1,-1],[20,-1],[20,20],[-1,20]],np.float32)
        samples=[dict(pts_s=i/10,pixel=[i/5,3]) for i in range(31)]
        r=ara(samples,H,hull,[1,0],'synthetic measured axis')
        self.assertAlmostEqual(r['speed_mph'],2*2.2369362921)
        self.assertEqual(ara(samples,H,hull,None,'')['reason'],'missing_shared_road_axis_with_provenance')
        self.assertIsNone(ara(samples[:5],H,hull,[1,0],'synthetic')['speed_mph'])
        outside=ara(samples,H,hull+100,[1,0],'synthetic')
        self.assertIsNone(outside['speed_mph'])

    def test_timebase_distinguishes_static_similarity_from_duplicate_proof(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'fixture.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=gray:s=160x120:r=30:d=2','-c:v','libx264',str(path)],check=True)
            r=audit(path,sample_stride=10)
            self.assertEqual(r['frames'],60);self.assertEqual(r['nonpositive_pts_intervals'],0)
            self.assertEqual(r['sampled_near_duplicate_fraction'],1)
            self.assertIn('not proof',r['duplicate_note'])

if __name__=='__main__':unittest.main()
