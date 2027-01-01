import unittest
from pathlib import Path
import numpy as np
from neuroimplant import force_view_alignment as f,force_fluctuation as v

def old(ids,c=None):
    c=[f.UNKNOWN]*len(ids) if c is None else c
    rows=[{'deadline':int(i)*50,'category':int(k),'interval':[int(i)*50+150,int(i)*50+200] if k==f.TARGET else None} for i,k in zip(ids,c)]
    return {k:rows for k in ('raw_rows','clean_rows','recovered_rows')}|{k:[] for k in ('raw_intervals','clean_intervals','release_intervals')}
class TestScale(unittest.TestCase):
    def test_bounded_gain_and_qualification(self):
        z=np.tile(np.linspace(.25,.6,40),6);x=1.3*z
        a=f.fit_scale(x,z);self.assertEqual(a['status'],'qualified');self.assertAlmostEqual(a['gain'],1.3)
        self.assertLess(a['after'][0],a['before'][0])
        x[len(x)//2:]=.65*z[len(x)//2:]
        self.assertEqual(f.fit_scale(x,z)['gain'],1.)
        self.assertEqual(f.fit_scale(np.full(40,.3),np.full(40,.2))['status'],'insufficient')
    def test_zero_no_reconstruction_and_loss(self):
        x=np.array([.25,.3,.4,.7,np.nan]);z=np.array([0,.1,.3,.2,.2]);a=f.low_bins(x,z)
        self.assertEqual(a['raw_low'],3);self.assertEqual(a['raw_low_clean_below12'],2);self.assertEqual(a['raw_low_clean_zero'],1)
        self.assertEqual(f.low_bins(x,z*1.5)['raw_low_clean_zero'],1)
    def test_unilateral_guard_and_immutable(self):
        x=np.c_[np.full(90,.3),np.full(90,.11)];z=x.copy();z[:,1]=.08
        rr,_,d=f.annotate(x,z,x,old([40]),[(.005,.005)]*2)
        self.assertEqual(rr[0]['category'],f.UNKNOWN);self.assertEqual(d['one_active_other_not_quiet'],1)
        x[:,1]=0;z[:,1]=0;rr,_,_=f.annotate(x,z,z,old([40,44,48],[f.REST,f.TARGET,f.RELEASE]),[(.005,.005)]*2)
        self.assertEqual([r['category'] for r in rr],[f.REST,f.TARGET,f.RELEASE]);self.assertEqual(rr[1]['interval'],[2350,2400])
    def test_bilateral_common_is_unknown(self):
        r=.3+.01*np.sin(np.arange(120)*1.1);x=np.c_[r,r];rr,_,d=f.annotate(x,x,x,old([40]),[(.005,.005)]*2)
        self.assertEqual(rr[0]['category'],f.UNKNOWN);self.assertEqual(d['bilateral_paired_ongoing'],1);self.assertEqual(d['common_mode_suspect'],1)
    def test_bilateral_uncorrelated(self):
        a=.3+.01*np.sin(np.arange(120)*1.1);b=.3+.01*np.sin(np.arange(120)*2.2);x=np.c_[a,b]
        rr,_,d=f.annotate(x,x,x,old([40]),[(.005,.005)]*2)
        self.assertEqual(rr[0]['category'],f.UNKNOWN);self.assertEqual(d['bilateral_unresolved'],1)
    def test_emg_evidence_and_no_crosstalk_subtraction(self):
        rng=np.random.default_rng(9);a=rng.normal(0,5,150);b=rng.normal(0,5,150);ref=(np.ones(2)*2,np.ones(2)*3)
        self.assertEqual(f.emg_decision(np.c_[a,a],ref)[0],'common_mode')
        self.assertEqual(f.emg_decision(np.c_[a,b],ref)[0],'bilateral')
        self.assertEqual(f.emg_decision(np.c_[a,b*.05],ref)[0],'left')
        self.assertEqual(f.emg_decision(np.c_[a*.05,b*.05],ref)[0],'quiet')
        self.assertEqual(f.emg_decision(np.c_[a,b],None)[0],'unknown')
    def test_trigger_dedup_boundary_and_encoding(self):
        z=np.zeros(1000);z[[10,100,110,220,450,980]]=1
        a,b,c=f.triggers(z);self.assertEqual(a,[220,450]);self.assertEqual(b,6);self.assertEqual(c,2)
        self.assertIsNone(f.triggers(np.ones(500))[0])
    def test_baseline_rest_prefix_only(self):
        rng=np.random.default_rng(4);a=rng.normal(size=(6000,2));ref,n=f.emg_ref(a);b=a.copy();b[n:]*=100
        ref2,n2=f.emg_ref(b);self.assertEqual(n,n2);np.testing.assert_array_equal(ref[0],ref2[0]);np.testing.assert_array_equal(ref[1],ref2[1])
if __name__=='__main__':unittest.main()
