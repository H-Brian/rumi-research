import unittest

import numpy as np

from run import SIZE, detect, failure_first, fill
from score import audit, compare


class Study(unittest.TestCase):
    def test_no_target(self):
        im = np.full((SIZE, SIZE, 3), 110, dtype=np.uint8)
        self.assertIsNone(detect(im))
        im[:2, 0, :] = [255, 0, 0]
        self.assertIsNone(detect(im))

    def test_center_and_axes(self):
        im = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
        im[62:66, 62:66, 0] = 200
        self.assertTrue(np.allclose(detect(im), [0.25, 0]))
        self.assertTrue(
            np.allclose(
                detect(np.roll(im, (-3, 7), (0, 1))), [0.25 + 7 * 0.68 / SIZE, 3 * 0.68 / SIZE]
            )
        )

    def test_cap_and_ablation(self):
        pool = {i: i / 10 for i in range(160, 396)}
        start = [180, 221, 245, 246, 262, 325, 336, 350]
        probes = [(s, 0) for s in [160, 238, 317, 395]]
        chosen = failure_first(pool, start, probes)
        self.assertEqual(chosen[:2], [160, 238])
        self.assertEqual(len(set(chosen + start)), 12)
        self.assertEqual(
            failure_first(pool, start, [(s, 1) for s, _ in probes]), fill(pool, start, 4)
        )

    def test_block_bootstrap(self):
        a = np.array([[True, False], [False, True]])
        b = np.full_like(a, False)
        self.assertEqual(compare(a, b)["ci95"], [50, 50])

    def test_logs(self):
        result = audit()
        self.assertEqual(result["probes"], 96)
        self.assertEqual(result["stress"]["paired"], 192)
        for method, n in result["min_steps_1"]["successes"].items():
            self.assertGreaterEqual(n, result["min_steps_10"]["successes"][method])


if __name__ == "__main__":
    unittest.main()
