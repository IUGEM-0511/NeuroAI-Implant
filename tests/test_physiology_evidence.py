import unittest,numpy as np
from neuroimplant.physiology_evidence import force_fit,force_state,side_state,emg_state,shared_waveform,force_windows
class PhysiologyEvidenceTests(unittest.TestCase):
    def test_side_states(self):
        self.assertEqual(side_state([1]*5,2,5),'quiet')
        self.assertEqual(side_state([3]*5,2,5),'low_sustained')
        self.assertEqual(side_state([6]*5,2,5),'high_sustained')
        self.assertEqual(side_state([1,6,1,6,1],2,5),'burst')
        self.assertEqual(side_state([1,1,1,1,6],2,5),'unknown')
    def test_no_missing_quiet(self):
        self.assertEqual(side_state([1,1,1,np.nan,1],2,5),'unknown')
        self.assertEqual(force_state([0,0,None,0,0],{'baseline':0,'q95':1,'q99':2,'scale':100}),'unknown')
    def test_common_waveform(self):
        rng=np.random.default_rng(1);x=rng.normal(size=150)
        self.assertTrue(shared_waveform(np.c_[x,2*x]))
        self.assertTrue(shared_waveform(np.c_[x,-2*x]))
        self.assertFalse(shared_waveform(np.c_[x,rng.normal(size=150)]))
        self.assertFalse(shared_waveform(np.c_[x,np.ones(150)]))
    def test_emg_unilateral_and_both(self):
        rng=np.random.default_rng(2);x=rng.normal(size=150)
        ref=(np.array([.25,.25]),np.array([.5,.5]),np.array([.75,.75]))
        self.assertEqual(emg_state(np.c_[2*x,.05*x],ref)[0],'left')
        self.assertEqual(emg_state(np.c_[2*x,2*x],ref)[0],'common_waveform')
        self.assertEqual(emg_state(np.c_[2*x,2*rng.normal(size=150)],ref)[0],'bilateral_unresolved')
        self.assertEqual(emg_state(np.full((150,2),np.nan),ref)[0],'unknown')
    def test_force_state(self):
        r={'baseline':50,'q95':1,'q99':2,'scale':100}
        self.assertEqual(force_state([60]*5,r),'weak')
        self.assertEqual(force_state([50]*5,r),'quiet')
        self.assertEqual(force_state([85]*5,r),'stronger')
        self.assertEqual(force_state([60,40,60,60,60],r),'unknown')
    def test_reference_does_not_use_eval(self):
        def row(k,code,fold,a,b):return {'period':k,'code':code,'fold':fold,'raw':[a]*5,'log':[b]*5}
        rows=[row(i//3,3660,'fit',10,20) for i in range(9)]+[row(5+i//3,4500,'fit',110,220) for i in range(9)]
        r=force_fit(rows);self.assertEqual(r['refs']['raw']['scale'],100)
        self.assertEqual(r,force_fit(rows+[row(20,3660,'eval',10000,10000)]))
        self.assertIsNone(force_fit(rows[:3])['refs'])
    def test_no_interpolation(self):
        t=np.arange(0,10,.05);a=np.ones(20000);d=np.ones(len(t))
        rows,cut=force_windows(a,t,d,[{'onset':'0','duration':'5','value':'3660'},{'onset':'5','duration':'5','value':'4500'}])
        self.assertTrue(rows);self.assertTrue(all(len(r['raw'])==5 for r in rows))
        rows,_=force_windows(a,t[:1],d[:1],[{'onset':'0','duration':'5','value':'3660'}])
        self.assertTrue(all(v is None for r in rows for v in r['log']))
if __name__=='__main__':unittest.main()
