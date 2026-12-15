import unittest
from cyclescope.service import live_speed

GATE = {'lines': [[[1, 0], [1, 10]], [[3, 0], [3, 10]]]}


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.track = dict(source='manual', keys={'0': [-1, 0, 1, 5]},
                          boxes=[[0,-1,0,1,5], [1,1,0,3,5], [2,3,0,5,5]])

    def test_followed_path_and_detector_baseline(self):
        hits, _, _ = live_speed.estimate(self.track, {'fps':30}, GATE, [], allow_gap=True)
        self.assertEqual([hits[i]['frame'] for i in (0,1)], [0.5,1.5])
        self.assertEqual(live_speed.anchors(self.track, corrections=False), [])
        self.assertTrue(live_speed.corrected(self.track))

    def test_merged_only_uses_assisted_frames(self):
        self.track.update(source='merged', manual_display_frames=[1])
        self.assertEqual([f for f,_ in live_speed.anchors(self.track)], [0,1])
        self.assertFalse(live_speed.corrected({'source':'repository'}))

    def test_manual_beats_inferred_and_recovered(self):
        self.track['keys']['1'] = [3,0,5,5]
        positions = dict(live_speed.anchors(self.track, recovered_boxes={1:[6,0,8,5]}))
        self.assertEqual(positions[1][0], 4)


if __name__ == '__main__':
    unittest.main()
