import unittest
import numpy as np
from neuroimplant import fast_quarantine as f

class FastQuarantineTests(unittest.TestCase):
    def setUp(self):
        self.ref={'full':{'median':1.,'q75':1.1,'high':3.}}
    def run_case(self,sd,eligible,segments,mode='combined',fault=None,ratio=None,qualified=True,slow=None):
        z=np.asarray(sd,float);n=len(z)
        x=np.repeat(z[:,None,None],5,axis=1)
        slow=slow or [{'ordinary_units':[0] if qualified else [],'alert':[False]} for _ in z]
        return f.stream(x,np.zeros((n,1)) if ratio is None else np.asarray(ratio)[:,None],
            np.zeros((n,1),bool) if fault is None else np.asarray(fault)[:,None],
            np.arange(n)*250,segments,eligible,[self.ref],[qualified],[.35],slow,mode)
    def test_soft_gate_only_next_window(self):
        rows,ev=self.run_case([2,2,1],[True,False,False],[0,0,1])
        self.assertTrue(rows[0]['local']);self.assertFalse(rows[1]['local']);self.assertEqual(ev[0]['sample'],250)
    def test_actual_high_amplitude_without_quiet_not_trigger(self):
        rows,ev=self.run_case([12,10],[False,False],[0,1])
        self.assertTrue(all(x['local'] for x in rows));self.assertEqual(ev,[])
    def test_hard_current_window(self):
        rows,ev=self.run_case([2,1],[False,False],[0,1],fault=[True,False])
        self.assertFalse(rows[0]['local']);self.assertEqual(ev[0]['cause'],'hard')
    def test_line_requires_amplitude(self):
        rows,ev=self.run_case([1,2],[False,False],[0,1],ratio=[.9,.9])
        self.assertTrue(rows[0]['local']);self.assertFalse(rows[1]['local'])
    def test_release_after_distinct_segments(self):
        rows,ev=self.run_case([2,1,1,1,1],[True]*5,[0,0,0,1,1])
        self.assertFalse(rows[3]['local']);self.assertTrue(rows[4]['local'])
        self.assertEqual([e['kind'] for e in ev],['isolate','release']);self.assertEqual(len(ev[1]['support']),3)
    def test_no_release_same_segment(self):
        rows,ev=self.run_case([2,1,1,1,1],[True]*5,[0]*5)
        self.assertFalse(rows[-1]['local'])
    def test_contradiction_resets(self):
        rows,ev=self.run_case([2,1,1.4,1,1,1],[True]*6,[0,0,1,1,2,2])
        self.assertFalse(rows[-1]['local']);self.assertEqual(ev[-1]['kind'],'release')
    def test_unqualified_never_promoted(self):
        rows,ev=self.run_case([2,1,1,1],[True]*4,[0,1,2,3],qualified=False)
        self.assertFalse(any(x['local'] for x in rows));self.assertEqual(ev,[])
    def test_slow_protection_not_overridden(self):
        rows,ev=self.run_case([2,1,1,1,1],[True]*5,[0,0,0,1,1],slow=[{'ordinary_units':[],'alert':[True]}]*5)
        self.assertFalse(any(x['local'] for x in rows));self.assertTrue(all(x['alert'][0] for x in rows))
    def test_ablation(self):
        rows,_=self.run_case([2,2],[True,False],[0,1],mode='hard')
        self.assertTrue(rows[1]['local'])
        rows,_=self.run_case([2,2],[False,False],[0,1],mode='soft',fault=[True,True])
        self.assertTrue(rows[1]['local'])
    def test_waveform(self):
        t=np.arange(250)/500
        x=np.stack([np.sin(2*np.pi*50*t),np.ones(250),np.sin(2*np.pi*90*t)],1)[None]
        sd,rat,fault=f.waveform(x)
        self.assertGreater(rat[0,0],.95);self.assertTrue(fault[0,1]);self.assertLess(rat[0,2],.01)
        self.assertEqual(sd.shape,(1,5,3))
    def test_nonfinite(self):
        x=np.ones((1,250,1));x[0,0,0]=np.nan
        sd,_,fault=f.waveform(x);self.assertTrue(fault[0,0]);self.assertTrue(np.isnan(sd).all())
    def test_perturbation_repeat_and_horizon(self):
        x=np.ones((10,250,1));idx=np.arange(10)*250
        a,m=f.perturb(x,idx,5,'broadband_transient',1,42)
        b,n=f.perturb(x,idx,5,'broadband_transient',1,42)
        self.assertTrue(np.array_equal(a,b));self.assertTrue(np.array_equal(m,n))
        self.assertEqual(np.flatnonzero(m).tolist(),[2,3,4]);self.assertTrue(np.array_equal(a[~m],x[~m]))
    def test_expiry_and_duplicate(self):
        sd=np.ones((4,5,1));sd[0]=2
        args=(sd,np.zeros((4,1)),np.zeros((4,1),bool))
        slow=[{'ordinary_units':[0],'alert':[False]}]*4
        r,_=f.stream(*args,[0,250,60500,60750],[0,0,1,2],[True]*4,[self.ref],[True],[.35],slow,'combined')
        self.assertTrue(r[-1]['fast_after'][0])
        with self.assertRaises(ValueError):
            f.stream(*args,[0,0,60500,60750],[0,0,1,2],[True]*4,[self.ref],[True],[.35],slow,'combined')
