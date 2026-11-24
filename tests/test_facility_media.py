import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.audit_facility_media import audit, carry_labels, coverage, representatives, sha
from tools.prepare_facility_windows import windows


class FacilityMediaTests(unittest.TestCase):
    def test_missing_windows_preserve_gaps_and_cover_only_needed_samples(self):
        rider=dict(source_clip='clip',remote_review_video='/remote/clip.mp4',site='Site',encounter_id='candidate',
                   samples=[dict(review_offset_s=t,local_media=[] if t!=50 else [dict(clip_id='already_here')]) for t in (10,11,50,100)])
        rows=windows([rider],4)
        self.assertEqual(len(rows),2)
        self.assertEqual((rows[0]['start_s'],rows[0]['end_s']),(6,15))
        self.assertEqual((rows[1]['start_s'],rows[1]['end_s']),(96,104))
        self.assertTrue(all(r['encounter_ids']==['candidate'] for r in rows))
        self.assertTrue(all(not r['start_s']<=50<=r['end_s'] for r in rows))
    def test_carry_labels_preserves_original_evidence_and_excludes_other_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);source=base/'old/labels/primary';source.mkdir(parents=True)
            event=dict(encounter_id='one',source_inventory_sha256='original',facility_status='unknown')
            (source/'a.json').write_text(json.dumps(event))
            (source/'b.json').write_text(json.dumps(dict(event,encounter_id='other')))
            result=carry_labels(base/'old',base/'new',{'one'})
            self.assertEqual(len(result),1)
            self.assertEqual((source/'a.json').read_bytes(),(base/'new/labels/primary/a.json').read_bytes())
            self.assertFalse((base/'new/labels/primary/b.json').exists())
    def test_offsets_use_measured_duration_and_end_exclusive(self):
        clips = [dict(clip_id='a', start_s=100, end_s=130)]
        samples = [dict(review_offset_s=t) for t in (99, 100, 109.9, 110, 125)]
        rows = coverage(samples, clips, {'a': 10})
        self.assertEqual([bool(r['local_media']) for r in rows], [False, True, True, False, False])
        self.assertEqual(rows[1]['local_media'][0]['excerpt_offset_s'], 0)

    def test_representatives_preserve_real_points(self):
        points = [dict(review_offset_s=t) for t in (8, 2, 4, 6)]
        self.assertEqual([p['review_offset_s'] for p in representatives(points)], [2, 6, 8])
        self.assertEqual(representatives([]), [])

    def test_audit_retains_missing_speed_and_rejects_unverified_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run, clips = root / 'run', root / 'clips_run'
            run.mkdir(); (clips / 'clips').mkdir(parents=True)
            (root / 'manual/analysis').mkdir(parents=True)
            data = dict(tables=dict(Manifest=[dict(clip_key='k', reference_groups=[dict(facility='Path')], review_video_path='/remote/k.mp4')],
                Speeds=[dict(clip_key='k', encounter_id='k__c01', stream='manual', site='Site',
                    estimator='historical_manual_path_distance_over_time', speed_mph=None)]))
            (run / 'data.json').write_text(json.dumps(data))
            (root / 'manual/analysis/normalized_observations.json').write_text(json.dumps(dict(observations=[
                dict(encounter_id='k__c01', seconds=12, x=30, y=40)])))
            (clips / 'requests.json').write_text(json.dumps([dict(clip_id='c', source_clip='k', start_s=10, end_s=20)]))
            video = clips / 'clips/c.mp4'; video.write_bytes(b'fixture')
            (clips / '_SUCCESS').write_text(json.dumps(dict(hashes={'c.mp4': sha(video)})))
            with patch('tools.audit_facility_media.subprocess.check_output', return_value='{"streams":[{"duration":"10"}]}'):
                result = audit(root, run, clips, root / 'out1')
            self.assertEqual(result['status'], 'ready_for_human_review')
            self.assertEqual(result['riders'][0]['facility_status'], 'unknown')
            self.assertFalse(result['riders'][0]['has_usable_saved_speed'])
            self.assertEqual(result['human_labels'], 0)
            video.write_bytes(b'mutated')
            result = audit(root, run, clips, root / 'out2')
            self.assertEqual(result['status'], 'blocked_missing_media')
            self.assertTrue((root / 'out2/_FAILED').exists())
            with self.assertRaises(FileExistsError):
                audit(root, run, clips, root / 'out2')


if __name__ == '__main__':
    unittest.main()
