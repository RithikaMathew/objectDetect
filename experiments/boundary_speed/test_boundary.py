import unittest
import numpy as np
if __package__:
    from .boundary import estimate
else:
    from boundary import estimate


class BoundaryTest(unittest.TestCase):
    def setUp(self):
        self.times = np.arange(50) / 30
        self.boxes = {i: [20 + 5 * i, 20, min(60 + 5 * i, 100), 80] for i in range(12)}

    def predict(self, x, rebuild=True, forecast=True):
        return estimate(
            self.boxes,
            self.times,
            [0, 0, 100, 100],
            [[x, 0], [x, 100]],
            rebuild,
            forecast,
        )

    def test_unbounded(self):
        for rebuild, label in [
            (False, "extrapolated"),
            (True, "reconstructed_extrapolated"),
        ]:
            f, kind = self.predict(121, rebuild)
            self.assertAlmostEqual(f, 13)
            self.assertEqual(kind, label)
        self.assertIsNone(self.predict(121, True, False)[0])

    def test_reconstruction(self):
        f, kind = self.predict(106, True, False)
        self.assertAlmostEqual(f, 10)
        self.assertEqual(kind, "dimension_reconstructed")

    def test_reject(self):
        self.assertEqual(self.predict(160)[1], "horizon")
        self.assertEqual(self.predict(70)[1], "already past gate")
        self.boxes[4][0] += 20
        self.assertEqual(self.predict(110)[1], "unstable dimensions")

    def test_return(self):
        self.boxes[12] = [50, 20, 90, 80]
        self.assertEqual(self.predict(110)[1], "no terminal clipping")

    def test_left(self):
        self.boxes = {
            i: [100 - u, y, 100 - x, v] for i, (x, y, u, v) in self.boxes.items()
        }
        self.assertAlmostEqual(self.predict(-21)[0], 13)

    def test_vertical(self):
        boxes = {i: [y, x, v, u] for i, (x, y, u, v) in self.boxes.items()}
        f, label = estimate(
            boxes, self.times, [0, 0, 100, 100], [[0, 134], [100, 134]], True, False
        )
        self.assertEqual(label, "dimension_reconstructed")
        self.assertAlmostEqual(f, 10)
