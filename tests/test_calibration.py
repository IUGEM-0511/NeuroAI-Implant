import unittest
import numpy as np
from neuroimplant import calibration as c,risk as r
from neuroimplant.miller_prepare import features
class CalibrationTests(unittest.TestCase):
    def test_zero_event_bound(self):
        self.assertEqual(c.zero_needed(.01),299)
        self.assertGreater(c.upper(0,298),.01)
        self.assertLessEqual(c.upper(0,299),.01)
        self.assertEqual(c.upper(0,0),1.)
        self.assertEqual(c.upper(4,4),1.)
        self.assertEqual(c.lower(0,10),0.)
        self.assertGreater(c.upper(1,100),c.upper(0,100))
    def test_family_and_missing(self):
        u=c.uncertainty({'a':(0,300,.01),'b':(0,0,.01)})
        self.assertGreater(u['a']['family_ucb95'],u['a']['ucb95'])
        self.assertFalse(c.certificate(u))
        self.assertEqual(u['b']['family_ucb95'],1.)
        self.assertTrue(c.certificate(c.uncertainty({'one':(0,299,.01)})))
    def test_causal_alignment(self):
        z=np.random.default_rng(8).normal(size=(40,3));changed=z.copy();changed[30:]+=100
        self.assertTrue(np.array_equal(c.align(z,.5)[:30],c.align(changed,.5)[:30]))
        self.assertTrue(np.array_equal(c.align(z,.5)[:20],z[:20]))
        self.assertTrue(np.array_equal(c.align(z,0),z))
        self.assertTrue(np.isfinite(c.align(changed,.5)).all())
    def test_trial_split(self):
        tr=np.repeat(np.arange(12),3);cat=np.repeat([0,3,2,0,3,2,0,3,2,0,3,2],3)
        d=r.Data(np.zeros((36,2)),cat,tr,(0,36),'synthetic')
        a,b=c.split_audit(d,np.ones(36,bool))
        self.assertTrue(np.all(a^b))
        self.assertFalse(set(tr[a])&set(tr[b]))
        self.assertEqual(len(set(tr[a])),6)
    def test_background_and_dynamic_caps(self):
        y=np.array([0,0,0,1,1]);cat=np.array([0,2,2,3,3]);tr=np.arange(5);dg=np.array([False,True,False,True,False])
        a=np.array([0,1,0,1,0]);e=c.endpoints(y,cat,tr,a,dg,[0,2,5],True,.01)
        self.assertEqual(e['state_2'],(1,2,.01))
        self.assertEqual(e['state_5'],(0,0,.01))
        self.assertEqual(e['degraded_negative'],(1,1,.005))
        self.assertFalse(c.ok(y,cat,tr,a,dg,[0,2],True,.01))
    def test_threshold_cannot_loosen_quality(self):
        y=np.array([0,0,1,1]);cat=np.array([0,2,3,3]);tr=np.arange(4);cand=np.ones(4,int);s=np.array([.9,.85,.95,.97]);dg=np.array([True,False,False,True])
        th=c.tune(y,cat,tr,cand,s,dg,[0,2],True,.01)
        self.assertGreaterEqual(th[1],th[0])
        a=c.act(cand,s,dg,th)
        self.assertTrue(c.ok(y,cat,tr,a,dg,[0,2],True,.01))
        self.assertEqual(a.tolist(),[0,0,1,1])
    def test_no_degraded_calibration_rejects(self):
        y=np.array([0,1]);cat=np.array([0,3]);tr=np.arange(2);ca=np.ones(2,int);s=np.array([.4,.9]);dg=np.zeros(2,bool)
        th=c.tune(y,cat,tr,ca,s,dg,[0],True,.01)
        self.assertEqual(th[1],2.)
    def test_miller_features(self):
        t=np.arange(200)/1000;seg=np.column_stack([np.sin(2*np.pi*15*t),np.sin(2*np.pi*90*t)])
        x=features(seg);self.assertEqual(x.shape,(4,));self.assertGreater(x[0],x[2]);self.assertGreater(x[3],x[1])
if __name__=='__main__':unittest.main()
