import unittest
from analyze import order

class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.ids=list(range(64))
        self.distance={i:{j:(i^j).bit_count() for j in self.ids} for i in self.ids}
        self.risk={i:int(i%4 == 3) for i in self.ids}

    def test_budget_only_reveal(self):
        for method in ("random","coverage","risk","adaptive"):
            calls=[]
            def reveal(i):
                self.assertNotIn(i,calls)
                calls.append(i)
                return i%2
            result=order(method,self.ids,self.distance,self.risk,0,reveal,20)
            self.assertEqual(result,calls)
            self.assertEqual(len(calls),20)

    def test_identical_initial_coverage(self):
        a=order("adaptive",self.ids,self.distance,self.risk,4,lambda i:i%2)
        c=order("coverage",self.ids,self.distance,self.risk,4,lambda i:False)
        self.assertEqual(a[:8],c[:8])

    def test_nonadaptive_invariant_to_label_changes(self):
        for method in ("random","coverage","risk"):
            a=order(method,self.ids,self.distance,self.risk,7,lambda i:True)
            b=order(method,self.ids,self.distance,self.risk,7,lambda i:False)
            self.assertEqual(a,b)

    def test_adaptive_can_use_observed_labels(self):
        a=order("adaptive",self.ids,self.distance,self.risk,7,lambda i:i%2)
        b=order("adaptive",self.ids,self.distance,self.risk,7,lambda i:1-i%2)
        self.assertEqual(a[:8],b[:8])
        self.assertNotEqual(a[8:],b[8:])

    def test_risk_priority(self):
        a=order("risk",self.ids,self.distance,self.risk,0,lambda i:False)
        self.assertTrue(all(self.risk[i] for i in a[:16]))
        self.assertFalse(any(self.risk[i] for i in a[16:]))

if __name__ == "__main__":
    unittest.main()
