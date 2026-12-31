import unittest
import numpy as np
from neuroimplant import hierarchical as h,risk as r,ecog_states as ec

class HierarchicalTests(unittest.TestCase):
    def test_residual_projection(self):
        z=np.array([[2.,0.,0.],[2.,1.,0.],[-2,0,0],[-2,1,0],[0.,1,2.]])
        cat=np.array([0,0,2,2,3]);y=np.array([0,0,0,0,1])
        basis=h.residual_basis(z,cat,y);p=h.project(z,basis,1.)
        np.testing.assert_allclose(p@basis.T,0,atol=1e-10)
        np.testing.assert_allclose(h.project(z,basis,0),z)
        self.assertEqual(basis.shape[0],1)
    def test_drift_causality_and_reset(self):
        z=np.ones((10,2));z[:4]*=5
        a=h.drift_values(z,(0,5,10))
        self.assertEqual(a[5],1)
        w=z.copy();w[3:]*=99
        np.testing.assert_array_equal(a[:3],h.drift_values(w,(0,5,10))[:3])
    def test_class_specific_caps(self):
        # 1 error in rare class despite low overall error; cannot pass per-class cap.
        y=np.r_[1,np.zeros(200,int)];cat=np.r_[3,0,np.repeat(2,199)];tr=np.arange(len(y))
        cand=np.ones(len(y),int);sc=np.r_[.95,.96,np.zeros(199)]
        m=h.class_metrics(y,cat,tr,h.actions(cand,sc,[.95]))
        self.assertFalse(h.within(m,.01))
        self.assertTrue(h.within(m,.01,classes=False)==False) # explicit rest cap too
        th=h.class_threshold(y,cat,tr,cand,sc,(.01,),1)['0.01']
        self.assertEqual(th,[2.])
    def test_class_cap_other(self):
        y=np.r_[1,np.zeros(200,int)];cat=np.r_[3,2,np.repeat(0,199)];tr=np.arange(len(y))
        act=np.r_[1,1,np.zeros(199,int)];m=h.class_metrics(y,cat,tr,act)
        self.assertTrue(h.within(m,.01,False));self.assertFalse(h.within(m,.01,True))
    def test_direction_thresholds(self):
        y=np.array([1,2,0,0]);cat=np.array([3,4,0,2]);tr=np.arange(4)
        cand=np.array([1,2,1,2]);sc=np.array([.8,.9,.7,.85])
        th=h.class_threshold(y,cat,tr,cand,sc,(.01,),2)['0.01']
        np.testing.assert_array_equal(h.actions(cand,sc,th),[1,2,0,0])
    def test_mixed_trial_class_counts(self):
        y=np.array([0,1,0,0]);cat=np.array([1,3,2,5]);tr=np.array([0,0,1,2]);act=np.array([1,1,0,1])
        m=h.class_metrics(y,cat,tr,act)
        self.assertEqual(m['events']['any_error'],2)
        self.assertEqual(m['negative_classes']['1']['wrong_events'],1)
        self.assertEqual(m['negative_classes']['5']['wrong_events'],1)
    def test_external_label_merge_and_split(self):
        cat=np.repeat([0,2,3,5,0,2,3,5],3);d=r.Data(np.ones((24,2)),cat,np.repeat(np.arange(8),3),(0,24),'toy')
        a,b=h.stratified(d);self.assertFalse((a&b).any())
        self.assertEqual(set(cat[a]),{0,2,3,5})
        self.assertEqual(set(h.olddata(d).category),{0,2,3})
        np.testing.assert_array_equal(h.olddata(d).y,d.y)
if __name__=='__main__':unittest.main()
