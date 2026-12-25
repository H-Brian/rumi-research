"""Unit checks plus integrity invariants against final outputs."""
import json,pathlib,unittest
import numpy as np
import pandas as pd
from audit import features, HORIZONS

class Checks(unittest.TestCase):
 def test_short_and_nonfinite_unknown(self):
  self.assertIsNone(features(np.zeros((59,6)),np.zeros((59,6)),60))
  x=np.zeros((60,6));x[40,2]=np.nan;self.assertIsNone(features(x,x,60))
 def test_future_cannot_change_features(self):
  rng=np.random.default_rng(11); s=rng.normal(size=(200,6));a=rng.normal(size=(200,6))
  for h in HORIZONS:
   q=features(s,a,h);self.assertEqual(q.shape,(126,));s1=s.copy();a1=a.copy();s1[h:]=np.nan;a1[h:]=rng.normal(0,1e6,size=a1[h:].shape);np.testing.assert_array_equal(q,features(s1,a1,h));np.testing.assert_array_equal(q,features(s[:h],a[:h],h))
 def test_results_consistent(self):
  p=pathlib.Path(__file__).parent/'results';r=json.loads((p/'results.json').read_text());self.assertEqual(r['metadata']['frames'],38718);self.assertEqual(r['metadata']['episodes'],184)
  pred=pd.read_csv(p/'predictions.csv' if (p/'predictions.csv').exists() else p/'predictions.csv.gz');f=pred[(pred.split=='logo')&(pred.horizon.astype(str)=='60')]
  self.assertEqual(len(f),184*6);self.assertFalse(f[['method','episode_index']].duplicated().any());self.assertTrue(f.score.notna().all())
  for m,g in f.groupby('method'):
   a=r['modes']['logo']['60'][m]['selective'];self.assertEqual(a['false_approvals'],int(((g.label=='fail')&(g.score<=.2)).sum()));self.assertEqual(a['correct_approvals'],int(((g.label=='success')&(g.score<=.2)).sum()));self.assertEqual(sum(a[k] for k in ['false_approvals','failure_review','failure_unknown']),31);self.assertEqual(sum(a[k] for k in ['correct_approvals','success_review','success_unknown']),149)
  e=json.loads((p/'event_reconciliation.json').read_text());self.assertEqual(e['unique_matches'],184);self.assertEqual(e['matching_event_id_equal'],180);self.assertEqual(len(e['direct_id_anomalies']),7);self.assertEqual({v['episode_index'] for v in e['label_record_disagreements']},{60,119})
if __name__=='__main__':unittest.main()
