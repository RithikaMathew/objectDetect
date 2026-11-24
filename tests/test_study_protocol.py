import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cyclescope.service import study
from tools.build_facility_report import clusters, reference_stats, surprise
from tools.gate_agreement import summarize


class ProtocolTests(unittest.TestCase):
    def meta(self):return dict(width=100,height=100,pts_s=[i/10 for i in range(21)])
    def gate(self):
        return dict(site='site',camera_session='unknown',facility='Path',lane='unknown',direction='unknown',gate_id='g',
            lines=[dict(id='L1',points=[[20,0],[20,99]]),dict(id='L2',points=[[80,0],[80,99]])],
            distances=[dict(feet=10,source='workbook',entry_status='entry_confirmed_by_source',measurement_status='method_undocumented')])
    def passage(self):
        return dict(passage_id='p',rider_cluster='c',reference_point='front',crossings=[
            dict(line='L1',frame_before=1,frame_after=2,contact_xy_before=[10,50],contact_xy_after=[30,50]),
            dict(line='L2',frame_before=8,frame_after=9,contact_xy_before=[70,50],contact_xy_after=[90,50])])
    def test_interpolation_and_asserted_distance_remain_separate(self):
        g=study.gate(self.gate(),self.meta()); p=study.passage(self.passage(),g,self.meta())
        self.assertAlmostEqual(p['crossings'][0]['t_cross'],.15)
        self.assertAlmostEqual(p['segments'][0]['delta_s'],.7)
        self.assertEqual(p['segments'][0]['speed_basis'],'conditional_on_asserted_distance')
        self.assertTrue(p['primary_eligible'])
        v=self.passage();v['saw_draft']=True
        self.assertFalse(study.passage(v,g,self.meta())['primary_eligible'])
    def test_coarse_occluded_and_invalid_contacts(self):
        g=study.gate(self.gate(),self.meta());v=self.passage();v['crossings'][0]['frame_after']=3
        p=study.passage(v,g,self.meta());self.assertFalse(p['primary_eligible']);self.assertEqual(p['crossings'][0]['quality'],'coarse')
        v=self.passage();v['status']='occluded';v['crossings']=[]
        self.assertFalse(study.passage(v,g,self.meta())['primary_eligible'])
        for point in ([15,50],[200,50],[float('nan'),0]):
            v=self.passage();v['crossings'][0]['contact_xy_after']=point
            with self.assertRaises(ValueError):study.passage(v,g,self.meta())
        v=self.passage();v['crossings'][1].update(frame_before=0,frame_after=1)
        with self.assertRaises(ValueError):study.passage(v,g,self.meta())
    def test_measured_distance_requires_method_and_keeps_uncertainty(self):
        g=self.gate();g['distances'][0]['measurement_status']='independently_measured_by_us'
        with self.assertRaises(ValueError):study.gate(g,self.meta())
        g['distances'][0].update(method='Tape between identified endpoints',uncertainty_ft=.2)
        saved=study.gate(g,self.meta());self.assertEqual(saved['distances'][0]['uncertainty_ft'],.2)
    def test_append_only_sessions_and_locked_used_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);body=dict(annotator='Fixture',blind_to_reference_speeds=True,kind='gate',value=self.gate())
            study.protocol_save(root,'run','clip','primary',body,self.meta(),'sha')
            p=self.passage();p['gate_id']='g';body.update(kind='passage',value=p)
            study.protocol_save(root,'run','clip','primary',body,self.meta(),'sha')
            self.assertEqual(len(study.protocol_read(root,'run','clip','primary')['passages']),1)
            self.assertEqual(study.protocol_read(root,'run','clip','second')['passages'],{})
            body.update(kind='gate',value=self.gate())
            with self.assertRaises(ValueError):study.protocol_save(root,'run','clip','primary',body,self.meta(),'sha')
            self.assertEqual(len(list((root/'reports/timing_lines/protocol/run/clip/primary').glob('*.json'))),2)
    def test_simplified_review_preserves_unknown_exposure_and_seconds_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            g=self.gate();g['distances']=[{}]
            body=dict(annotator='owner_identity_unrecorded',value_source='simplified_human_review',
                      reference_speeds_hidden_in_interface=True,kind='gate',value=g)
            result=study.protocol_save(Path(tmp),'run','clip','simple',body,self.meta(),'sha')
            self.assertIsNone(result['blind_to_reference_speeds'])
            p=self.passage();p.update(gate_id='g',saw_draft=False)
            body.update(kind='passage',value=p)
            with self.assertRaises(ValueError):study.protocol_save(Path(tmp),'run','clip','simple',body,self.meta(),'sha')
            p['saw_draft']=True
            result=study.protocol_save(Path(tmp),'run','clip','simple',body,self.meta(),'sha')
            self.assertFalse(result['value']['primary_eligible'])
            self.assertIsNone(result['value']['segments'][0]['speed_mph'])

    def test_workbook_assumption_matches_facility_and_handles_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);dest=root/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
            dest.parent.mkdir(parents=True)
            dest.write_text('street,facility,direction,zone_length_feet\nPleasant Hill,Path,,25\nEdgewater,Bike Lane,,24\nEdgewater,Bike Lane,,43\n')
            g=self.gate();g['site']='Pleasant Hill'
            self.assertEqual(study.workbook_distance(root,g)['feet'],25)
            g.update(site='Edgewater',facility='Bike Lane')
            self.assertEqual(study.workbook_distance(root,g)['status'],'ambiguous_distance')
            self.assertNotIn('feet',study.workbook_distance(root,g))
            g.update(site='Pleasant Hill',facility='Sidewalk')
            self.assertEqual(study.workbook_distance(root,g)['status'],'no_matching_reference')

    def test_clock_samples_never_prove_continuity(self):
        self.assertEqual(study.continuity([])['status'],'unverified')
        a=dict(pts_s=0,camera_clock='2019-01-01T12:00:00');b=dict(pts_s=10,camera_clock='2019-01-01T12:00:10')
        self.assertEqual(study.continuity([a,b])['status'],'sampled_clock_consistent_not_proof_of_continuity')
        b['camera_clock']='2019-01-01T12:05:00'
        self.assertEqual(study.continuity([a,b])['status'],'jump_flagged')
    def test_cluster_overlap_is_transitive_and_site_not_frame_unit(self):
        rows=[dict(clip_key='clip',window_start='2019-01-01T12:00:0'+str(a),window_end='2019-01-01T12:00:0'+str(b)) for a,b in [(0,2),(1,4),(3,5),(7,8)]]
        clusters(rows);self.assertEqual(rows[0]['rider_cluster_id'],rows[2]['rider_cluster_id']);self.assertNotEqual(rows[0]['rider_cluster_id'],rows[3]['rider_cluster_id'])
        stats=reference_stats([dict(source_mph=v) for v in (2,4,6)])
        self.assertEqual(stats['reference_N'],3);self.assertEqual(stats['reference_SD_mph'],2)
        # Prediction-limit comparisons must produce native ints for the report's
        # strict JSON export; NumPy scalar limits previously leaked int64 counts.
        json.dumps(dict(stats,above_prediction_limit=sum(v>stats['reference_prediction_upper_95_mph'] for v in (10,20))),allow_nan=False)
        a=surprise([20,21],[2,3,4],100,123);self.assertEqual(a,surprise([20,21],[2,3,4],100,123))
        self.assertGreater(a['permutation_p_two_sided'],0);self.assertEqual(a['reference_bootstrap_means_at_least_our_mean'],0)
    def test_method_agreement_requires_both_matches_and_clusters_pairs(self):
        base=dict(gate_id='g',method='legacy',distance_status='asserted_by_source',
                  rider_matching='full',measurement_window_matching='full',gate_mph='10')
        rows=[dict(base,cluster_id=c,mapping_mph=v) for c,v in [('a','11'),('a','13'),('b','10')]]
        rows.append(dict(base,cluster_id='c',mapping_mph='30',rider_matching='none'))
        result=summarize(rows);self.assertEqual(len(result['excluded']),1)
        self.assertEqual(result['agreement'][0]['rider_clusters'],2)
        self.assertEqual(result['agreement'][0]['cluster_mean_difference_mph'],1)
        self.assertFalse(result['scale_correction'])
    def test_facility_catalog_hides_speeds_and_repeats_do_not_reveal_primary(self):
        root=Path(__file__).resolve().parents[1]
        catalog=study.facility_catalog(root)
        self.assertEqual(len(catalog['riders']),62)
        for row in catalog['riders']:
            self.assertNotIn('speed_mph',row);self.assertNotIn('has_usable_saved_speed',row)
        repeat=study.facility_catalog(root,session='unit_test_repeat')
        self.assertEqual(len(repeat['riders']),13)
        self.assertTrue(all(r['label'] is None for r in repeat['riders']))
        rider=catalog['riders'][0]
        value=dict(encounter_id=rider['encounter_id'],annotator='Fixture',blind_to_speed=True,
                   in_timed_facility='yes',actual_facility=rider['reference_facilities'][0],reason='fixture',viewed_samples=[0])
        with self.assertRaises(ValueError):study.save_facility(root,catalog['run_id'],'primary',value)
    def test_facility_save_without_repeated_blinding_declaration(self):
        root=Path(__file__).resolve().parents[1];catalog=study.facility_catalog(root);rider=catalog['riders'][0]
        value=dict(encounter_id=rider['encounter_id'],annotator='Fixture',in_timed_facility='yes',
                   actual_facility=rider['reference_facilities'][0],reason='Fixture, not persisted',
                   viewed_samples=list(range(len(rider['samples']))))
        with patch.object(study,'event',side_effect=lambda folder,value:value):
            saved=study.save_facility(root,catalog['run_id'],'primary',value)
        self.assertEqual(saved['facility_status'],'matched')
        self.assertIsNone(saved['blind_to_speed'])
        self.assertTrue(saved['speeds_hidden_in_interface'])
    def test_autosave_retains_incomplete_draft_without_counting_it_as_matched(self):
        root=Path(__file__).resolve().parents[1];catalog=study.facility_catalog(root);rider=catalog['riders'][0]
        value=dict(encounter_id=rider['encounter_id'],annotator='',allow_draft=True,
                   in_timed_facility='',actual_facility=rider['reference_facilities'][0],viewed_samples=[0])
        with patch.object(study,'event',side_effect=lambda folder,value:value):
            saved=study.save_facility(root,catalog['run_id'],'primary',value)
        self.assertEqual(saved['record_status'],'draft');self.assertEqual(saved['facility_status'],'unknown')
        self.assertEqual(saved['in_timed_facility'],'');self.assertTrue(saved['completion_requirements'])
        self.assertEqual(saved['reason'],'')
        value.update(in_timed_facility='yes')
        with patch.object(study,'event',side_effect=lambda folder,value:value):
            completed=study.save_facility(root,catalog['run_id'],'primary',value)
        self.assertEqual(completed['record_status'],'complete');self.assertEqual(completed['facility_status'],'matched');self.assertEqual(completed['annotator'],'');self.assertEqual(completed['review_coverage'],'partial_or_unrecorded')


if __name__=='__main__':unittest.main()
