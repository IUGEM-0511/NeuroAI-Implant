import unittest
import numpy as np
from neuroimplant.robust import (
    RawDay, PREFIX, SCENARIOS, corrupt, flags, weighted, detector_stats,
    detection_summary, candidates, target_fit, source_fit, features, compute, config_id
)

class TestRobust(unittest.TestCase):
    def test_corruption_reproducible_and_prefix_intact(self):
        x=np.ones((PREFIX+1000,20))
        for kind,v,seed in SCENARIOS:
            a,m,ids=corrupt(x,kind,v,seed)
            b,n,j=corrupt(x,kind,v,seed)
            np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(m,n);np.testing.assert_array_equal(ids,j)
            np.testing.assert_array_equal(a[:PREFIX],x[:PREFIX])
            self.assertFalse(m[:PREFIX].any())
            np.testing.assert_array_equal(a[~m],x[~m])
            self.assertEqual(len(ids),int(np.floor(v*20+.5)))
            if kind=="loss":self.assertTrue((a[m]==0).all())
            if kind=="intermittent":
                self.assertFalse(m[PREFIX+250:PREFIX+500].any())
                self.assertTrue(m[PREFIX+500:PREFIX+750].any())
        np.testing.assert_array_equal(x,np.ones_like(x))

    def test_detector_loss_noise_and_causality(self):
        x=np.ones((400,3));x[200:,0]=0;x[200:,1]=20
        args=((0,400),np.ones(3),np.zeros(3),50,4,3)
        a=flags(x,*args)
        self.assertFalse(a[:200].any())
        self.assertTrue(a[250:,0].all() and a[250:,1].all())
        self.assertFalse(a[:,2].any())
        changed=x.copy();changed[300:]=100
        b=flags(changed,*args)
        np.testing.assert_array_equal(a[:301],b[:301])

    def test_detector_segment_reset_and_sparse_channels(self):
        x=np.ones((200,2));x[:,1]=0;x[100:,0]=0
        a=flags(x,(0,100,200),np.array([1.,.001]),np.zeros(2),50,4,3)
        self.assertFalse(a[100:150].any())
        self.assertTrue(a[150:,0].all());self.assertFalse(a[:,1].any())

    def test_quality_mapping_and_detection(self):
        a=np.array([[4.,20.],[6.,8.]])
        center=np.array([2.,4.]);f=np.array([[False,True],[True,False]])
        np.testing.assert_array_equal(weighted(a,center,f,0),[[4,4],[2,8]])
        np.testing.assert_allclose(weighted(a,center,f,.15),[[4,6.4],[2.6,8]])
        self.assertEqual(detection_summary([detector_stats(f,f)])["f1"],1.)
        np.testing.assert_array_equal(weighted(a,center,np.zeros_like(f),0),a)

    def test_config_grid_and_nonfinite_rejected(self):
        self.assertEqual(len(set(map(config_id,candidates()))),16)
        with self.assertRaises(ValueError):
            flags(np.array([[float("nan")]]),(0,1),np.ones(1),np.ones(1),50,4,3)

    def test_suffix_labels_do_not_affect_fit_or_features(self):
        rng=np.random.default_rng(4)
        x=rng.poisson(.4,(PREFIX+300,5)).astype(float)
        y=x[:,:2]+rng.normal(size=(len(x),2))
        v=np.ones(len(x),bool);off=(0,len(x))
        d=RawDay("A",x,y,v,off);src=source_fit([d]);t=target_fit(d,src)
        y2=y.copy();y2[PREFIX:]*=99
        t2=target_fit(RawDay("A",x,y2,v,off),src)
        np.testing.assert_array_equal(t.w,t2.w);np.testing.assert_array_equal(t.b,t2.b)
        np.testing.assert_array_equal(features(t,x),features(t2,x))
        r,ds=compute(t,x,np.zeros_like(x,dtype=bool),[{"window":0}])
        self.assertEqual(r["plain"],r[config_id({"window":0})])
        self.assertEqual(r["plain"],r["oracle"])

if __name__=="__main__":unittest.main()
