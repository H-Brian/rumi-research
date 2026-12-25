"""Small deterministic checks for run timing, censoring, orientation."""
import unittest,numpy as np
from audit import first_run,outcome,rotate
class Tests(unittest.TestCase):
 def test_runs(self):
  self.assertEqual(first_run([0,1,1,0,1,1,1],3),6)
  self.assertEqual(first_run([1,1,1],3),2)
  self.assertIsNone(first_run([1,1],3))
 def test_future_not_current(self):
  self.assertEqual(outcome(np.array([0,1,1,1],bool),0,3),'pass')
  self.assertEqual(outcome(np.array([1,1,0,1],bool),0,3),'fail')
  self.assertEqual(outcome(np.array([1,1,1],bool),0,3),'unknown')
  self.assertEqual(outcome(np.array([1],bool),None,3),'no_trigger')
 def test_orientation(self):
  q=np.array([[1,0,0,0],[2**-.5,0,2**-.5,0],[2**-.5,0,0,2**-.5]])
  r=rotate(q,np.array([1.,0,0]))
  np.testing.assert_allclose(r,[[1,0,0],[0,0,-1],[0,1,0]],atol=1e-12)
  np.testing.assert_allclose(rotate(-q,np.array([1.,0,0])),r,atol=1e-12)
if __name__=='__main__':unittest.main()
