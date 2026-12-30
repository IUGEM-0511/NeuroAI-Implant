import unittest
import numpy as np
from neuroimplant.risk_prepare import pack_segment,REST,DELAY,OTHER,LEFT,RIGHT
from neuroimplant.risk import (Data,split_person,split_cal,fit,logits,temp_fit,policy,decisions,quality_flags,
    causal_mean,fit_threshold,metrics,corruption,calibration_metrics,BASE,QUALITY,PRIMARY)

class RiskTests(unittest.TestCase):
    def test_full_window_label_containment(self):
        x=np.ones((50,2))
        f,c,t=pack_segment(x,0,50,[(1,20,DELAY,0),(25,50,LEFT,1)])
        np.testing.assert_array_equal(c,[-1,DELAY,-1,LEFT,LEFT])
        np.testing.assert_array_equal(t,[-1,0,-1,1,1])
        np.testing.assert_array_equal(f,np.ones((5,2)))
        with self.assertRaises(ValueError):pack_segment(x,0,50,[(0,20,REST,0),(10,30,LEFT,1)])

    def test_disjoint_chronological_trials(self):
        x=np.ones((40,3));c=np.tile([REST,LEFT,RIGHT,OTHER,DELAY],8)
        d=Data(x,c,np.repeat(np.arange(20),2),(0,10,20,30,40),"toy")
        tr,cal,te,n=split_person(d)
        self.assertEqual(n,(2,1,1))
        self.assertFalse(np.intersect1d(tr.trial,te.trial).size)
        a,b=split_cal(cal)
        self.assertFalse((a&b).any());self.assertTrue((a|b).all())
        self.assertFalse(np.intersect1d(cal.trial[a],cal.trial[b]).size)

    def test_causal_accumulation_resets(self):
        p=np.array([[.5,.5],[.2,.8],[.1,.9],[.9,.1]])
        z=causal_mean(p,(0,2,4),3)
        np.testing.assert_allclose(z,[[.5,.5],[.35,.65],[.1,.9],[.5,.5]])
        q=p.copy();q[3]=[0,1]
        np.testing.assert_array_equal(z[:3],causal_mean(q,(0,2,4),3)[:3])

    def test_quality_detector_causal_and_reset(self):
        x=np.ones((50,3));x[20:35,0]=0;x[20:35,1]=50
        f=quality_flags(x,(0,35,50),np.ones(3),np.ones(3)*.3)
        self.assertFalse(f[:21].any());self.assertTrue(f[30,0] and f[30,1])
        self.assertFalse(f[35:45].any())
        xx=x.copy();xx[32:]=999
        np.testing.assert_array_equal(f[:33],quality_flags(xx,(0,35,50),np.ones(3),np.ones(3)*.3)[:33])

    def test_threshold_rejects_tied_false_command(self):
        y=np.array([1,0,0,2]);cat=np.array([LEFT,REST,OTHER,RIGHT])
        cand=np.array([1,1,0,2]);s=np.array([.8,.8,.1,.9])
        t=fit_threshold(y,cat,cand,s,PRIMARY)
        self.assertEqual(t,.9);np.testing.assert_array_equal(decisions(cand,s,t),[0,0,0,2])
        self.assertEqual(fit_threshold(y,cat,np.zeros(4,int),s,PRIMARY),2.)

    def test_error_counts_and_denominators(self):
        y=np.array([0,0,0,1,2,1]);c=np.array([REST,DELAY,OTHER,LEFT,RIGHT,LEFT])
        a=np.array([1,0,2,2,2,0]);tr=np.arange(6)
        m=metrics(y,c,tr,a)
        self.assertEqual((m['wrong'],m['false'],m['wrong_side'],m['correct']),(3,2,1,1))
        self.assertAlmostEqual(m['error_rate'],.5)
        self.assertAlmostEqual(m['negative_false_rate'],2/3)
        self.assertAlmostEqual(m['recall'],1/3)
        self.assertEqual(m['rest']['false_rate'],1.)
        self.assertEqual(m['events']['any_error'],3)

    def test_temperature_and_reject(self):
        z=np.array([[10.,0.],[8.,0.],[10.,0.],[0.,10.]])
        y=np.array([0,1,0,1]);t=temp_fit(z,y)
        from scipy.special import softmax
        self.assertLessEqual(calibration_metrics(softmax(z/t,1),y)['nll'],calibration_metrics(softmax(z,1),y)['nll'])
        c,s=policy(np.array([[.1,.9],[.2,.8]]),np.array([.4,0.]),(0,2),QUALITY)
        np.testing.assert_array_equal(decisions(c,s,.5),[0,1])

    def test_deterministic_faults_without_label_mutation(self):
        rng=np.random.default_rng(8)
        x=rng.poisson(.5,(100,10)).astype(np.float32)
        c=np.tile([REST,DELAY,OTHER,LEFT,RIGHT],20);d=Data(x,c,np.arange(len(x)),(0,100),"toy")
        m=fit(d)
        for name in ("loss","noise","mixed"):
            a,n=corruption(d,m,name,.5,41);b,j=corruption(d,m,name,.5,41)
            self.assertEqual(n,5);self.assertEqual(j,5);np.testing.assert_array_equal(a.x,b.x)
            np.testing.assert_array_equal(a.category,c);np.testing.assert_array_equal(d.x,x)
        a,_=logits(m,d);self.assertEqual(a.shape,(100,3))

if __name__=="__main__":unittest.main()
