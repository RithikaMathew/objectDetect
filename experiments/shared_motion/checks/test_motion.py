import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluate import crossing, propagate, series_hit, near_gate, acceptable


class MotionTest(unittest.TestCase):
    def setUp(self):
        self.times = [i / 30 for i in range(120)]
        self.boxes = {i: [3 * i - 15, 0, 3 * i + 15, 40] for i in range(30, 61)}
        self.a = [[60, 0], [60, 100]]
        self.b = [[240, 0], [240, 100]]

    def test_forward_reverse(self):
        for line, kind, f in [(self.a, "reverse", 20), (self.b, "forward", 80)]:
            hit = crossing(self.boxes, line, self.times)
            self.assertEqual(hit[1], kind)
            self.assertAlmostEqual(hit[0], f)

    def test_contact_moves_with_own_prediction(self):
        for other in (17, 20, 23):
            f, _ = propagate(other, self.a, self.b, self.boxes, self.times)
            self.assertAlmostEqual(f, other + 60)

    def test_no_signal_no_prediction(self):
        self.assertIsNone(series_hit("resnet18", {}, self.times))
        self.assertIsNone(
            series_hit("logistic", {"logistic": [(1, 0.1), (2, 0.1)]}, self.times)
        )

    def test_reject_impossible(self):
        self.assertFalse(near_gate(10, self.boxes, self.b, self.times))
        self.assertFalse(
            acceptable(
                19,
                "2",
                {"1": 25},
                1,
                dict(frames=120, fps=30),
                dict(distance_feet=30),
                self.times,
            )
        )

    def test_single_point(self):
        self.assertIsNone(crossing({30: self.boxes[30]}, self.a, self.times))

    def test_pose(self):
        self.assertAlmostEqual(
            series_hit("pose", dict(pose=[[10, -2], [11, 2]], neutral=10), self.times)[
                0
            ],
            10.5,
        )
