import unittest
import numpy as np
from neuroimplant import event_risk as e, risk as r

class EventRiskTests(unittest.TestCase):
    def test_event_mixed_truth(self):
        y=np.array([0,1,1,0,0,2]);cat=np.array([1,3,3,0,2,4]);tr=np.array([0,0,0,1,1,2]);act=np.array([1,1,0,0,1,1])
        m=e.event_metrics(y,cat,tr,act)
        self.assertEqual((m['scored'],m['target'],m['correct'],m['any_error'],m['negative_error'],m['wrong_side']),(3,2,1,3,1,1))
    def test_threshold_ties_atomic_and_unique_trials(self):
        y=np.array([1,1,0,0,0,0]);cat=np.array([3,3,0,0,0,0]);tr=np.array([0,0,1,1,2,2]);cand=np.ones(6,int)
        score=np.array([.95,.9,.9,.8,.7,.6])
        th=e.threshold(y,cat,tr,cand,score,.01)
        self.assertEqual(th,.95)
        act=r.decisions(cand,score,th)
        self.assertEqual(e.event_metrics(y,cat,tr,act)['any_error'],0)
        self.assertEqual(e.threshold(y,cat,tr,cand,np.ones(6)*.9,.01),2.)
    def test_threshold_against_exhaustive(self):
        rng=np.random.default_rng(7)
        for _ in range(15):
            y=np.repeat(np.r_[np.ones(5,int),np.zeros(50,int)],3)
            cat=np.where(y==1,3,2);tr=np.repeat(np.arange(55),3);cand=np.ones(len(y),int)
            sc=np.round(rng.uniform(0,1,len(y)),1)
            th=e.threshold(y,cat,tr,cand,sc,.05)
            opts=[]
            for x in np.unique(sc):
                m=e.metrics(y,cat,tr,r.decisions(cand,sc,x));v=m['events']
                if m['error_rate']<=.05 and m['negative_false_rate']<=.05 and v['any_error_rate']<=.05 and v['negative_error_rate']<=.05 and v['correct']:
                    opts.append((-v['correct'],-m['correct'],v['any_error'],m['wrong'],-x))
            self.assertEqual(th,-min(opts)[-1] if opts else 2.)
    def test_quality_causal_segment(self):
        x=np.ones((8,2));x[0:4,0]=0;x[6,1]=20
        d=r.Data(x,np.zeros(8,int),np.arange(8),(0,4,8),'toy')
        z,f=e.quality(d,np.ones(2),np.ones(2))
        np.testing.assert_allclose(f,[0,0,.5,.5,0,0,.5,0])
        d.x[6:]=0
        zz,ff=e.quality(d,np.ones(2),np.ones(2))
        np.testing.assert_array_equal(z[:6],zz[:6]);np.testing.assert_array_equal(f[:6],ff[:6])
    def test_state_labels_and_temporal(self):
        cat=np.array([-1,0,1,2,3,4])
        np.testing.assert_array_equal(e.labels(cat,False),[-1,0,1,2,3,3])
        p=np.array([[.9,.1],[.1,.9],[.3,.7],[.9,.1]])
        a=e.temporal(p,p[:,1],(0,3,4),'hybrid')
        np.testing.assert_allclose(a.sum(1),1);np.testing.assert_allclose(a[-1],p[-1])
    def test_stratification(self):
        cat=np.repeat([0,2,3,0,2,3],3);d=r.Data(np.ones((18,2)),cat,np.repeat(np.arange(6),3),(0,18),'toy')
        a,b=e.stratified(d);self.assertFalse((a&b).any());self.assertEqual(set(cat[a]),{0,2,3});self.assertEqual(set(cat[b]),{0,2,3})
    def test_proto_and_hard_training(self):
        rng=np.random.default_rng(2);y=np.repeat(np.arange(4),[30,30,30,10])
        z=np.eye(4)[y]+rng.normal(0,.2,(len(y),4))
        m=e.train(z,y,True);p=e.raw(m,z,True)
        self.assertEqual(p.shape,(100,4));self.assertGreater((p.argmax(1)==y).mean(),.8)
if __name__=='__main__':unittest.main()
