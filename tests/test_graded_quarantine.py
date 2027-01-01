import unittest
import numpy as np
from neuroimplant import graded_quarantine as g
from neuroimplant.multimodal_clock import clock_check,time_axis_check

class GradedTests(unittest.TestCase):
    def run_case(self,sd,eligible,segments,mode='graded_strict',fault=None,ratio=None,idx=None,qualified=True,slow=None):
        z=np.array(sd,float);n=len(z)
        slow=slow or [{'ordinary_units':[0] if qualified else [],'alert':[False]} for _ in z]
        return g.stream(np.repeat(z[:,None,None],5,axis=1),np.zeros((n,1)) if ratio is None else np.array(ratio)[:,None],
            np.zeros((n,1),bool) if fault is None else np.array(fault)[:,None],np.arange(n)*250 if idx is None else idx,
            segments,eligible,[{'full':{'median':1.,'q75':1.2,'high':3.}}],[qualified],[.35],slow,mode)
    def test_single_hard_masks_only_current(self):
        r,e=self.run_case([2,2,2],[False]*3,[0]*3,ratio=[.9,0,0])
        self.assertEqual([x['local'] for x in r],[False,True,True]);self.assertEqual(e,[])
    def test_severe_persistent(self):
        r,e=self.run_case([0,0,1],[False]*3,[0]*3,fault=[True,True,False])
        self.assertEqual(e[0]['cause'],'confirmed_severe');self.assertEqual(e[0]['sample'],500);self.assertFalse(r[2]['local'])
    def test_no_severe_across_gap(self):
        r,e=self.run_case([0,0,1],[False]*3,[0]*3,fault=[True,True,False],idx=[0,1000,1250])
        self.assertFalse(e);self.assertTrue(r[2]['local'])
    def test_no_severe_across_segment(self):
        r,e=self.run_case([0,0,1],[False]*3,[0,1,1],fault=[True,True,False])
        self.assertFalse(e);self.assertTrue(r[2]['local'])
    def test_spectral_confirmation(self):
        r,e=self.run_case([2]*5,[False]*5,[0]*5,ratio=[.9,0,.9,.9,0])
        self.assertEqual(e[0]['cause'],'confirmed_spectral');self.assertEqual(e[0]['sample'],1000);self.assertFalse(r[-1]['local'])
    def test_soft_watch_across_segments_not_current(self):
        r,e=self.run_case([2,2,2,2],[True,True,True,False],[0,0,1,1])
        self.assertTrue(r[0]['local']);self.assertTrue(r[2]['local']);self.assertFalse(r[3]['local'])
        self.assertEqual(e[0]['cause'],'confirmed_quiet')
    def test_quiet_reset_direction(self):
        r,e=self.run_case([2,.5,2,1,2],[True]*5,[0,1,2,3,4])
        self.assertEqual(e,[])
    def test_real_activation_alone(self):
        r,e=self.run_case([12,10,9,8],[False]*4,[0,1,2,3])
        self.assertTrue(all(x['local'] for x in r));self.assertFalse(e)
    def test_strict_vs_legacy(self):
        a=[2,2,1,1,1,1,1,1,1];el=[True]*len(a);seg=[0,1,2,2,3,3,4,4,5]
        rs,es=self.run_case(a,el,seg);rl,ee=self.run_case(a,el,seg,'graded_legacy')
        self.assertEqual([x['kind'] for x in es],['isolate','release']);self.assertEqual(len(es[-1]['support']),6)
        self.assertEqual(len(ee[-1]['support']),3);self.assertFalse(rs[7]['local']);self.assertTrue(rs[8]['local'])
        self.assertTrue(rl[5]['local'])
    def test_strict_refuses_out_of_band(self):
        a=[2,2]+[1.2]*12;r,e=self.run_case(a,[True]*len(a),list(range(len(a))))
        self.assertEqual(len(e),1);self.assertFalse(r[-1]['local'])
    def test_hard_resets_recovery(self):
        a=[2,2,1,1,1,1,1,1,1,1]
        r,e=self.run_case(a,[True]*len(a),list(range(len(a))),fault=[False]*6+[True]+[False]*3)
        self.assertEqual(len(e),1);self.assertFalse(r[-1]['local'])
    def test_no_override_slow(self):
        slow=[{'ordinary_units':[],'alert':[True]}]*4
        r,e=self.run_case([1]*4,[True]*4,[0,1,2,3],slow=slow)
        self.assertTrue(all(x['alert'][0] and not x['local'] for x in r))
    def test_unqualified(self):
        r,e=self.run_case([0,0,1],[True]*3,[0,1,2],fault=[True,True,False],qualified=False)
        self.assertFalse(e);self.assertFalse(any(x['local'] for x in r))
    def test_instant_no_persistent(self):
        r,e=self.run_case([0,0,1],[False]*3,[0]*3,mode='instant',fault=[True,True,False])
        self.assertFalse(e);self.assertTrue(r[-1]['local'])

class ClockTests(unittest.TestCase):
    def test_affine_and_late_drift(self):
        x=np.arange(8.)*10; y=1.0001*x+.3
        self.assertTrue(clock_check(y,x)['heldout_marker_pass'])
        y[-1]+=.1;self.assertFalse(clock_check(y,x)['heldout_marker_pass'])
    def test_no_equal_length_assumption(self):
        with self.assertRaises(ValueError):clock_check([0,1,2,3,4,5],[0,1,2,3,3,5])
        with self.assertRaises(ValueError):clock_check([0,1],[0,1])
    def test_axis_gap(self):
        t=np.array([0,.001,.002,.005]);a=time_axis_check(t,np.ones(4),1000)
        self.assertEqual(a['steps_outside_tolerance'],1)
