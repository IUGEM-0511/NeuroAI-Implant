import contextlib,io,math,unittest
import numpy as np
from neuroimplant import sequential as s,risk as r
from neuroimplant.longitudinal_prepare import hand_category
class SequentialTests(unittest.TestCase):
    def test_bounds_edges(self):
        self.assertEqual(s.cs_upper(0,0,.05),1.)
        self.assertEqual(s.cs_lower(0,0,.05),0.)
        self.assertEqual(s.cs_upper(10,10,.05),1.)
        self.assertEqual(s.cs_lower(0,10,.05),0.)
        self.assertGreater(s.cs_upper(0,100,.05),s.cs_upper(0,1000,.05))
        for k,n in [(0,30),(1,30),(15,30),(29,30)]:
            u=s.cs_upper(k,n,.01)
            self.assertAlmostEqual(s.log_mixture(k,n,u),math.log(100),places=6)
            self.assertAlmostEqual(s.cs_lower(k,n,.01),1-s.cs_upper(n-k,n,.01))
    def test_epoch_budget(self):
        self.assertLess(sum(s.epoch_alpha(1,i) for i in range(10000)),.05)
        self.assertLess(s.epoch_alpha(4,2),s.epoch_alpha(4,1))
    def test_effective_sample(self):
        self.assertEqual(s.effective([(0,10)],[0],0),(10.,0.))
        self.assertAlmostEqual(s.effective([(0,10)],[0],.05)[0],10/1.45)
        a=s.effective([(0,10),(1,10)],[1,0],0)[0]
        self.assertLess(a,20)
        self.assertLess(s.effective([(0,10),(1,10)],[1,0],.1)[0],a)
        self.assertEqual(s.effective([(0,0)],[0],.05),(0.,None))
    def test_history_reset_missing(self):
        rows=[(1,{'all':(0,200),'state_0':(0,0),'recall':(30,40)}),(2,{'all':(0,10),'state_0':(0,0),'recall':(0,2)})]
        ev=s.evidence(rows,3,1,2,2)
        self.assertEqual(ev['all']['pooled'],[0,210])
        self.assertEqual(ev['all']['reset'],[0,10])
        self.assertLess(ev['all']['pooled_cs'],ev['all']['reset_cs'])
        self.assertEqual(ev['state_0']['reset_cs'],1.)
        self.assertFalse(s.passes(ev,{'risk_recall_feasible':True},'reset_cs'))
    def test_no_recall_cannot_pass(self):
        self.assertFalse(s.observed_pass({'all':(0,1000),'recall':(0,100)}))
        self.assertFalse(s.passes({'all':{'pooled_cs':0},'recall':{'pooled_cs':0}},{'risk_recall_feasible':True},'pooled_cs'))
        self.assertFalse(s.observed_pass({'all':(0,1000),'state_0':(0,0),'recall':(10,100)}))
    def test_event_mixed_trial(self):
        d=r.Data(np.zeros((6,2)),np.array([1,1,3,3,0,0]),np.array([0,0,0,0,1,1]),(0,4,6),'test')
        a=s.event_arrays(d,np.array([.9,.9,.9,.9,.0,.0]),.5,[0,1]);q=s.count(a)
        self.assertEqual(q['all'],(1,2));self.assertEqual(q['negative'],(0,1));self.assertEqual(q['state_1'],(1,1));self.assertEqual(q['recall'],(1,1))
    def test_nonzero_fallback(self):
        d=r.Data(np.zeros((4,1)),np.array([0,3,0,3]),np.arange(4),(0,1,2,3,4),'test')
        q=s.choose(d,np.array([.9,.8,.7,.5]),[0])
        self.assertTrue(q['diagnostic_fallback']);self.assertFalse(q['risk_recall_feasible'])
        self.assertGreater(q['tune']['recall'][0],0)
        self.assertEqual(s.choose(d,np.array([.9,.8,.7,.5]),[0],False)['threshold'],2.)
    def test_drift_and_alarm(self):
        ref=np.zeros((20,2));cur=np.ones((12,2))*10
        self.assertTrue(s.drift_test(ref,cur)['flag'])
        self.assertFalse(s.drift_test(ref,ref)['flag'])
        self.assertTrue(s.alarm({'all':(10,20)},1)['flag'])
        self.assertFalse(s.alarm({'all':(0,20)},1)['flag'])
    def test_future_suffix_not_used_in_gate(self):
        def day(i):
            cat=np.tile([0,3],20);x=np.column_stack([1+cat,2+(cat==0)]).astype(float)
            return r.Data(x,cat,np.arange(len(cat)),tuple(range(len(cat)+1)),str(i))
        ds=[day(i) for i in range(3)];d=ds[2]
        changed=d.x.copy();changed[10:]+=50
        with contextlib.redirect_stdout(io.StringIO()):
            a=s.run_person(ds,'p')
            b=s.run_person([*ds[:2],r.Data(changed,d.category,d.trial,d.offsets,d.key)],'p')
        self.assertEqual(a['policy'],b['policy'])
        self.assertEqual(a['dates'][0]['looks'],b['dates'][0]['looks'])
        self.assertEqual(a['dates'][0]['gate'],b['dates'][0]['gate'])
    def test_hand_labels(self):
        self.assertEqual(hand_category('a'),r.LEFT)
        self.assertEqual(hand_category('doNothing'),r.REST)
        self.assertEqual(hand_category('b'),r.OTHER)
        with self.assertRaises(ValueError):hand_category('unknown')
if __name__=='__main__':unittest.main()
