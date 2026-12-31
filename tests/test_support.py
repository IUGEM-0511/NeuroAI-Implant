import contextlib,io,unittest
import numpy as np
from neuroimplant import support as v,risk as r,fewshot as f
from test_active import day

class SupportTests(unittest.TestCase):
    def test_source_reserve_balance_and_no_fit_loss(self):
        cats=[{0}]*20+[{2}]*20+[{3}]*20
        ids=v.split_ids(cats,[0,2,3],30)
        self.assertEqual(len(ids),30);self.assertEqual(len(set(ids)),30)
        self.assertTrue(all(sum(k in cats[i] for i in ids)>=9 for k in (0,2,3)))
        self.assertEqual(v.split_ids(cats,[0,2,3],30),ids)
        few=[{0}]*3+[{2}]*5+[{3}]*10
        held=v.split_ids(few,[0,2,3],9)
        self.assertFalse(any(0 in few[i] for i in held))
        self.assertTrue(all(sum(k in cat for i,cat in enumerate(few) if i not in held)>=min(4,sum(k in cat for cat in few)) for k in (0,2,3)))
    def test_mixed_and_current_support_recovery(self):
        ev=v.evidence({3:[1.]*7},{3:[2.]*2},[3])[3]
        self.assertEqual(ev['mode'],'mixed_heuristic');self.assertEqual(ev['radius'],2)
        ev=v.evidence({3:[1.]*8},{3:[2.]},[3])[3]
        self.assertIsNone(ev['radius'])
        ev=v.evidence({3:[1.]*9},{3:[2.]*2},[3])[3]
        self.assertTrue(ev['support_failure']);self.assertEqual(ev['mode'],'failed')
        self.assertIsNone(ev['radius'])
        ev=v.evidence({3:[1.]*9},{3:[2.]*9},[3])[3]
        self.assertEqual(ev['mode'],'current');self.assertTrue(ev['support_failure'])
    def test_missing_class_does_not_pass(self):
        e=v.evidence({3:[1.]*9,0:[1.]*9},{3:[.5]*2,0:[.5]*2},[3,0,2])
        self.assertFalse(v.enough(e,[3,0,2],True))
        self.assertTrue(v.enough(e,[3,0],True))
    def test_dynamic_queries_only_prefix(self):
        calls=[]
        def oracle(i):calls.append(i);return {3:.5,0:.5}
        source={3:[1.]*9,0:[1.]*9}
        out,looks=v.acquire(source,oracle,[3,0],8,True)
        self.assertEqual(calls,[0,1]);self.assertTrue(looks[-1]['ready'])
        self.assertTrue(v.enough(out,[3,0],True))
        calls.clear()
        _,looks=v.acquire(source,oracle,[3,0,2],8,True)
        self.assertEqual(calls,list(range(8)));self.assertFalse(looks[-1]['ready'])
    def test_suffix_cannot_change_policy_or_query(self):
        ds=[day(str(i),n=120) for i in range(3)]
        d=ds[-1];pool,tune,audit,test=f.partition(d);n=len(d.x)-len(test.x)
        x=d.x.copy();cat=d.category.copy();x[n:]+=100;cat[n:]=0
        modified=r.Data(x,cat,d.trial,d.offsets,d.key)
        with contextlib.redirect_stdout(io.StringIO()):
            first=v.run_person(ds,'p',[1])
            second=v.run_person([*ds[:2],modified],'p',[1])
        self.assertEqual(first['splits'],second['splits'])
        a,b=first['dates'][0],second['dates'][0]
        self.assertEqual(a['looks'],b['looks']);self.assertEqual(a['drift'],b['drift'])
        for k in v.METHODS:
            self.assertEqual(a['methods'][k]['fingerprint'],b['methods'][k]['fingerprint'])
            self.assertEqual(a['methods'][k]['gate'],b['methods'][k]['gate'])
            self.assertFalse(a['methods'][k]['gate'])
            if 'evidence' in a['methods'][k]:self.assertFalse(a['methods'][k]['evidence_gate'])
if __name__=='__main__':unittest.main()
