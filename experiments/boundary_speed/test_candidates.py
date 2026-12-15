import unittest
import numpy as np

if __package__:
    from . import boundary
    import sys

    sys.modules.setdefault("boundary", boundary)
    from .candidates import generate, classify
else:
    from candidates import generate, classify


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.boxes = {i: [i * 5, 30, i * 5 + 40, 80] for i in range(20, 31)}

    def fit(self, x):
        return generate(
            self.boxes, np.arange(100) / 30, [0, 0, 500, 100], [[x, 0], [x, 100]]
        )

    def test_reverse_keeps_front_of_bike(self):
        c = self.fit(111)
        self.assertEqual(c["kind"], "reverse")
        self.assertAlmostEqual(c["frame"], 15)

    def test_long(self):
        c = self.fit(386)
        self.assertAlmostEqual(c["frame"], 70)
        self.assertEqual(classify(c), "low")

    def test_no_support(self):
        self.boxes = {20: self.boxes[20]}
        self.assertNotIn("frame", self.fit(111))

    def test_no_time_outside_clip(self):
        self.assertNotIn("frame", self.fit(600))

    def test_bracket(self):
        self.assertEqual(self.fit(161)["kind"], "interpolation")

    def test_stationary(self):
        self.boxes = {20: self.boxes[20], 30: self.boxes[20]}
        self.assertNotIn("frame", self.fit(111))
