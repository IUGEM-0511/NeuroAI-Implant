import contextlib,io,unittest
import numpy as np
from neuroimplant import coverage as v,active as a,risk as r,contrastive as c
from test_active import day
class CoverageTests(unittest.TestCase):
    def test_equal_budget_nested_and_full(self):
        keys=[0,2,3];af=np.eye(3)[[0,0,0,0,2,1,1,2]];hard=np.zeros(8);labels=[0,0,0,0,3,2,2,3]
        oracle=lambda i:[labels[i]]
        prev={}
        for B in (2,4,8):
            out=v.orders(keys,af,hard,oracle,140,B)
            for m,ix in out.items():
                self.assertEqual(len(ix),B);self.assertEqual(len(set(ix)),B)
                if m in prev:self.assertEqual(prev[m],ix[:len(prev[m])])
                if B==8:self.assertEqual(sorted(ix),list(range(8)))
            prev=out
    def test_minimum_background_first(self):
        keys=[0,2,3];af=np.eye(3)[[0,0,0,2,1,1]];hard=np.array([0,0,0,100,0,0]);calls=[];labels=[0,0,0,3,2,2]
        def oracle(i):calls.append(i);return [labels[i]]
        z=v.constrained_order(keys,af,hard,4,oracle)
        self.assertEqual(z,calls);self.assertEqual(sorted(labels[i] for i in z),[0,0,2,2])
    def test_unqueried_labels_not_used(self):
        keys=[0,2,3];af=np.eye(3)[[0,0,0,2,1,1]];hard=np.zeros(6);labels=[0,0,0,3,2,2]
        z=v.constrained_order(keys,af,hard,3,lambda i:[labels[i]])
        change=[labels[i] if i in z else 3 for i in range(6)]
        self.assertEqual(z,v.constrained_order(keys,af,hard,3,lambda i:[change[i]]))
    def test_stratification_no_labels(self):
        keys=[0,2,3];af=np.eye(3)[[0,0,2,1,1]]
        self.assertEqual(v.stratified_order(keys,af),[0,3,2,1,4])
    def test_uncertainty_estimates_and_target_freeze(self):
        d=day();m=r.fit(d);ref=np.zeros(3);src=a.source_centers(m,1.,d,ref);disp={0:1.,2:1.}
        x=r.Data(np.array([[1.,1.],[5.,5.],[3.,3.]]),np.array([0,0,3]),np.arange(3),(0,1,2,3),'p')
        upd,stats,_=v.uncertain_update(m,1.,x,ref,src,disp)
        self.assertGreater(stats[0]['rms_se'],0);self.assertGreater(stats[0]['loo_max_rms'],0)
        self.assertGreater(stats[0]['weight'],0);self.assertLess(stats[0]['weight'],.2)
        self.assertEqual(stats[2]['weight'],0);self.assertIsNone(stats[2]['rms_se'])
        np.testing.assert_array_equal(upd[3],src[3]);np.testing.assert_array_equal(upd[2],src[2])
    def test_radius_small_samples_and_no_target_support(self):
        self.assertIsNone(v.radius(np.arange(8)));self.assertEqual(v.radius(np.arange(9)),8.)
        src={0:np.array([0.]),3:np.array([1.])};x=np.array([[0.],[1.],[10.]])
        support={0:{'radius':.1},3:{'radius':.1}}
        self.assertEqual(v.supported(x,src,support).tolist(),[True,True,False])
        self.assertEqual(v.supported(x,src,support,(0,)).tolist(),[False,True,False])
        support[3]['radius']=None
        self.assertFalse(v.supported(x,src,support).any())
    def test_minimum_coverage_fail_closed(self):
        cov={'recall':0,'state_0':2,'state_2':1};stats={0:{'weight':.1},2:{'weight':.1}}
        self.assertFalse(v.coverage_ok(cov,[0,2],stats))
        cov['state_2']=2
        self.assertTrue(v.coverage_ok(cov,[0,2],stats))
        self.assertFalse(v.coverage_ok(cov,[0,2,1],stats))
        stats[2]['weight']=0;self.assertFalse(v.coverage_ok(cov,[0,2],stats))
    def test_policy_gate_independent_suffix_and_missing(self):
        ds=[day(str(i)) for i in range(3)];d=ds[2];x=d.x.copy();cat=d.category.copy();x[25:]+=100;cat[25:]=0
        with contextlib.redirect_stdout(io.StringIO()):
            u=v.run_person(ds,'p',[1]);w=v.run_person([*ds[:2],r.Data(x,cat,d.trial,d.offsets,d.key)],'p',[1])
        self.assertEqual(u['source_support'],w['source_support'])
        a0=u['dates'][0];b0=w['dates'][0]
        self.assertEqual(a0['selection'],b0['selection'])
        for k in v.METHODS:
            self.assertEqual(a0['methods'][k]['fingerprint'],b0['methods'][k]['fingerprint'])
            self.assertFalse(a0['methods'][k]['gate'])
        self.assertEqual(a0['methods'][v.PRIMARY]['fingerprint'],a0['methods']['proto_novel']['fingerprint'])
        self.assertEqual(len(v.METHODS),34)
    def test_source_support_independent_of_future_data(self):
        d=day(n=120);m=r.fit(d);ref=np.zeros(3);src=a.source_centers(m,1.,d,ref)
        sup=v.support_fit(m,d,src);self.assertEqual(set(sup),{0,2,3})
        self.assertTrue(all(q['n']==40 and q['radius'] is not None for q in sup.values()))
        self.assertEqual(v.supported(np.full((1,2),100.),src,sup).tolist(),[False])
if __name__=='__main__':unittest.main()
