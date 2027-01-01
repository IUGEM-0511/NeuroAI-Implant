import unittest
import numpy as np
from neuroimplant import local_force_baseline as f
from neuroimplant import force_fluctuation as v

def old(ids,c=None):
    c=[f.UNKNOWN]*len(ids) if c is None else c
    rows=[{'deadline':int(i)*50,'category':int(k),'interval':[int(i)*50+150,int(i)*50+200] if k==f.TARGET else None} for i,k in zip(ids,c)]
    return {k:rows for k in ('raw_rows','clean_rows','recovered_rows')}|{k:[] for k in ('raw_intervals','clean_intervals','release_intervals')}
def annotate(x,z,ids,baseline=None,name='adaptive17',o=None):
    x=np.asarray(x,float);z=np.asarray(z,float)
    if x.ndim==1:x=x[:,None];z=z[:,None]
    b=[f.fit_baseline(np.zeros((80,2)))[0]]*x.shape[1] if baseline is None else baseline
    return f.annotate(x,z,old(ids) if o is None else o,[(.005,.005)]*x.shape[1],b,name)
class TestLocalForceBaseline(unittest.TestCase):
    def test_fit_baseline_coverage_and_uncertainty(self):
        r,n=f.fit_baseline(np.zeros((60,2)));self.assertEqual(n,3);np.testing.assert_array_equal(r[1],[0,0])
        self.assertIsNone(f.fit_baseline(np.zeros((40,2)))[0])
        self.assertIsNone(f.fit_baseline(np.full((100,2),.14))[0])
        x=np.zeros((100,2));x[20:80,1]=np.nan
        self.assertIsNone(f.fit_baseline(x)[0])
    def test_low_force_recovery_fixed_control(self):
        x=np.r_[np.full(80,.02),np.full(80,.15)]
        fixed,_,_=annotate(x,x,[110],name='fixed17')
        adaptive,_,d=annotate(x,x,[110])
        self.assertEqual(fixed[0]['category'],f.UNKNOWN);self.assertEqual(adaptive[0]['category'],f.HOLD)
        self.assertEqual(adaptive[0]['level'],'low');self.assertEqual(d['hold_reference'],{'2':1})
    def test_missing_fit_reject_and_disagree(self):
        x=np.r_[np.zeros(80),np.full(80,.15)]
        for a,b,base in [(x,x,[None]),(x,np.r_[np.zeros(80),np.full(80,.35)],None)]:
            self.assertEqual(annotate(a,b,[110],base)[0][0]['category'],f.UNKNOWN)
    def test_no_future_leak_and_recent_shift_guard(self):
        fit,_=f.fit_baseline(np.zeros((80,2)))
        x=np.zeros((240,2));x[80:]=.18
        u,st=f.local_refs(x,np.array([110]),10,fit)
        y=x.copy();y[100:]=.90
        z,st2=f.local_refs(y,np.array([110]),10,fit)
        np.testing.assert_array_equal(u,z);np.testing.assert_array_equal(st,st2)
        x[40:80]=.075
        u,st=f.local_refs(x,np.array([110]),10,fit)
        self.assertEqual(st[0],3);self.assertTrue(np.isnan(u).all())
    def test_gap_forces_fallback_and_stale_reference(self):
        fit,_=f.fit_baseline(np.zeros((80,2)))
        x=np.full((400,2),.2);x[:80]=0;x[85]=np.nan
        u,st=f.local_refs(x,np.array([110,350]),10,fit)
        np.testing.assert_array_equal(st,[1,1]);np.testing.assert_allclose(u,.02)
    def test_immutable_and_ambiguous(self):
        x=np.r_[np.zeros(80),np.full(80,.15)]
        rr,ep,_=annotate(x,x,[100,104,108],o=old([100,104,108],[f.REST,f.TARGET,f.RELEASE]))
        self.assertEqual([r['category'] for r in rr],[f.REST,f.TARGET,f.RELEASE]);self.assertEqual(rr[1]['interval'],[5350,5400]);self.assertFalse(ep)
        y=x.copy();y[109]=np.nan;self.assertEqual(annotate(y,y,[110])[0][0]['category'],f.UNKNOWN)
        y=x.copy();y[109]=.9;self.assertEqual(annotate(y,y,[110])[0][0]['category'],f.UNKNOWN)
        self.assertEqual(annotate(np.c_[x,x],np.c_[x,x],[110])[0][0]['category'],f.UNKNOWN)
    def test_ramp_is_never_target(self):
        x=np.r_[np.zeros(80),np.full(20,.2),np.linspace(.2,.55,17),np.full(50,.55)]
        rr,ep,_=annotate(x,x,[110])
        self.assertEqual(rr[0]['category'],f.UNKNOWN);self.assertTrue(rr[0]['change']);self.assertEqual(len(ep),1)
    def test_length_factor_and_fixed_equivalence(self):
        x=np.r_[np.zeros(60),np.full(100,.30)]
        a,_,_=annotate(x,x,[76],name='fixed17')
        b,_,_=annotate(x,x,[76],name='fixed27')
        self.assertEqual(a[0]['category'],f.HOLD);self.assertNotEqual(b[0]['category'],f.HOLD)
        rng=np.random.default_rng(5);z=np.maximum(0,.3+rng.normal(0,.02,len(x)));idx=np.arange(20,len(z)-7,4)
        a=f.metrics(z,idx,.005,10);b=v.window_stats(z,idx,.005)
        for k in a:np.testing.assert_array_equal(a[k],b[k])
if __name__=='__main__':unittest.main()
