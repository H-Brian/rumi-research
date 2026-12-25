import unittest,numpy as np
from simulate import first_run,after_seen,rollout,assess
class Tests(unittest.TestCase):
 def test_causal_window(self):
  self.assertEqual(first_run([0,1,1,0,1,1,1],3),6)
  self.assertIsNone(first_run([0,1,1],3))
  np.testing.assert_array_equal(after_seen([0,1,0,0]),[0,1,1,1])
 def test_physics_and_release(self):
  p,_=rollout(1,'nominal');a=assess(p)
  self.assertTrue(a['lifted'] and a['target_support'] and a['in_footprint'])
  self.assertEqual(a['actual'],'pass')
  self.assertIsNotNone(a['triggers']['release_pose5'])
  p,_=rollout(1,'no_release');a=assess(p)
  self.assertEqual(a['actual'],'fail')
  self.assertIsNone(a['triggers']['release_pose5'])
 def test_blinded_future_cutoff(self):
  p,_=rollout(1,'nominal');a=assess(p)
  # Alter future evidence only; causal triggers must remain identical, outcome must change.
  for x in p[-30:]: x['footprint']=0
  b=assess(p)
  self.assertEqual(a['triggers'],b['triggers'])
  self.assertEqual(b['actual'],'fail')
if __name__=='__main__':unittest.main()
