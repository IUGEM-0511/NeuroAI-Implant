import unittest
import numpy as np
from neuroimplant import force_fluctuation as f

class ForceFluctuation(unittest.TestCase):
    def test_natural_fluctuation_and_adjustment_proxy(self):
        v=f.synthetic()
        self.assertEqual(v['low']['category'],f.HOLD)
        self.assertEqual(v['low']['level'],'low')
        self.assertTrue(v['low']['fluctuating'])
        self.assertEqual(v['high']['category'],f.HOLD)
        self.assertTrue(v['ramp']['change'])
        self.assertEqual(v['ramp']['category'],f.UNKNOWN)
        for name in ('step','quiet','missing','burst','disagreement','both_hands'):
            self.assertEqual(v[name]['category'],f.UNKNOWN)
            self.assertFalse(v[name]['change'])
        self.assertFalse(any(q['category']==f.TARGET for q in v.values()))
    def test_missing_or_noisy_reference_cannot_recover(self):
        x=np.full(70,.3);idx=np.array([25])
        for ref in (None,.05):
            self.assertFalse(f.window_stats(x,idx,ref)['stable'][0])
        self.assertTrue(f.window_stats(x,idx,.005)['stable'][0])
        self.assertIsNone(f.noise_fit(x))
        self.assertEqual(f.noise_fit(np.zeros(40)),.005)
    def test_local_noise_is_not_permissive(self):
        x=np.tile([.2,.4],35)
        self.assertFalse(f.window_stats(x,np.array([25]),.005)['valid'][0])
    def test_boundaries_no_interpolation(self):
        x=np.full(30,.3);x[12]=np.nan
        q=f.window_stats(x,np.array([9,15,25]),.005)
        self.assertFalse(q['valid'].any())
    def test_target_rest_release_remain_exact(self):
        x=np.full((100,1),.3);cat=[f.REST,f.TARGET,f.RELEASE];rows=[{'category':c,'deadline':2000+200*i,'interval':[2200,2250] if c==f.TARGET else None} for i,c in enumerate(cat)]
        old={k:rows for k in ('raw_rows','clean_rows','recovered_rows')}|{k:[] for k in ('raw_intervals','clean_intervals','release_intervals')}
        a,e=f.annotate(x,x,old,[(.005,.005)])
        self.assertEqual([v['category'] for v in a],cat);self.assertEqual(a[1]['interval'],[2200,2250]);self.assertFalse(e)
    def test_block_counts_no_merge_and_unknown_error(self):
        y=np.array([f.TARGET,f.HOLD,f.UNKNOWN,f.CHANGE,f.HOLD,f.HOLD,f.REST,f.RELEASE]);parts=[y[:6],y[6:]]
        d,short=f.multis(y,parts,np.ones(len(y)),.5)
        self.assertEqual(d['slot_all'],(7,8));self.assertEqual(d['block1s_all'],(3,3))
        self.assertEqual(d['block2s_all'],(2,2));self.assertEqual(d['block5s_all'],(2,2))
        self.assertEqual(d['slot_recall'],(1,1));self.assertEqual(d['block1s_change'],(1,1));self.assertEqual(short['1'],2)
    def test_constant_error_no_ess(self):
        p=[[{'category':f.REST}]*125]
        self.assertIsNone(f.dependence(p,np.zeros(125),.5)['ess_diagnostic'])
        score=np.repeat(np.r_[np.zeros(10),np.ones(15)],5)
        d=f.dependence(p,score,.5)
        self.assertEqual(d['eligible_blocks'],25);self.assertLess(d['ess_diagnostic'],25)
    def test_discontinuous_trial_markers(self):
        e=[{'sample':v,'onset':v/1000,'trial_type':k} for v,k in [(0,'trial_start'),(1500,'trial_stop'),(1500,'trial_start'),(3000,'trial_stop'),(3000,'trial_start')]]
        ids,n,u=f.trial_bins(e,80);self.assertEqual((n,u),(2,1));self.assertTrue(np.all(ids[29:31]<0));self.assertTrue(np.all(ids[60:]<0))
if __name__=='__main__':unittest.main()
