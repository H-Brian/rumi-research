import copy
import json
import unittest
from pathlib import Path

import replay
from verify import verify


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.report = replay.replay()
        self.dev, self.check = replay.read()

    def test_check_starts_and_starters_are_disjoint(self):
        for key in ('starter', 'seed'):
            self.assertFalse({r[key] for r in self.dev} & {r[key] for r in self.check})

    def test_counterfactual_cost_limit(self):
        choice, motions, trace = replay.propose(self.dev, 95)
        self.assertEqual((choice, motions), ('even', 4))
        self.assertEqual(set(trace), {'before', 'random', 'even', 'gap'})
        self.assertEqual(trace['random'], 456)  # Exactly 95% of 480.

    def test_abstention(self):
        row = self.report['targets'][-1]
        self.assertEqual((row['choice'], row['check_lifts'], row['verdict']),
                         (None, None, 'abstain'))

    def test_threshold_granularity(self):
        self.assertEqual([r['check_sets_meeting_target'] for r in self.report['targets']],
                         [8, 12, 5, None])

    def test_report(self):
        published = json.loads(Path(__file__).with_name('results.json').read_text())
        self.assertEqual(self.report, published)
        verify(replay.SOURCE, published)

    def test_verifier_rejects_changed_count(self):
        changed = copy.deepcopy(self.report)
        changed['targets'][1]['check_lifts'] += 1
        with self.assertRaises(ValueError):
            verify(replay.SOURCE, changed)


if __name__ == '__main__':
    unittest.main()
