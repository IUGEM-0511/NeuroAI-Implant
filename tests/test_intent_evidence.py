import unittest
import numpy as np
from neuroimplant import intent_evidence as i,emg_evidence as e,risk as r

class IntentEvidenceTests(unittest.TestCase):
    def test_same_cue_balanced_weights(self):
        y=np.array([2,2,2,5,2,5,5,5,2]);g=[(1,1)]*4+[(2,2)]*4+[(3,3)]
        w,support=i.overlap_weights(y,g,2,5)
        self.assertEqual(support,[(1,1),(2,2)]);self.assertEqual(w[-1],0)
        self.assertAlmostEqual(w[:3].sum(),w[3]);self.assertAlmostEqual(w[4],w[5:8].sum())
        self.assertAlmostEqual(w[:4].sum(),w[4:8].sum())
    def test_historical_window_selection_and_missing_class(self):
        y=np.array([3,3,2,5]);p={100:np.array([.9,.8,.1,.2]),200:np.array([.8,.7,.1,.2])}
        chosen,rank=i.window_choice(y,p,[2,5]);self.assertEqual(chosen,100)
        chosen,rank=i.window_choice(y[:3],{k:v[:3] for k,v in p.items()},[2,5]);self.assertEqual(chosen,200)
        self.assertEqual(rank,{'100':None,'200':None})
    def test_risk_gate_no_target_no_success_claim(self):
        y=np.array([0,2,0,2,0,2]);sc={'test':np.linspace(.1,.9,6)}
        out=i.risk_eval(y,sc,np.arange(2),np.arange(2,4),np.arange(4,6),[0,2],.001)['test']
        self.assertFalse(out['gate']);self.assertEqual(out['test']['recall'],(0,0))
        self.assertGreater(out['evidence']['state_2']['zero_error_exposure_shortfall'],0)
        self.assertFalse(out['policy']['risk_recall_feasible'])
    def test_risk_threshold_audit_suffix_invariance(self):
        y=np.resize([3,0,2],30);x=np.linspace(.1,.95,30);a,b,c=np.arange(10),np.arange(10,20),np.arange(20,30)
        first=i.risk_eval(y,{'test':x},a,b,c,[0,2],.001)['test']
        changed=y.copy();changed[c]=0;xx=x.copy();xx[c]=.2
        second=i.risk_eval(changed,{'test':xx},a,b,c,[0,2],.001)['test']
        for k in ('policy','threshold','audit','audit_bounds','gate','evidence'):self.assertEqual(first[k],second[k])
    def test_emg_bouts_rearm_and_unknown_boundary(self):
        # Initial high activity is not a reliable onset at split boundary.
        q=np.r_[np.ones(10)*10,np.ones(20),np.ones(3)*10,np.ones(5)*3,np.ones(20),np.ones(3)*10,np.ones(25)]
        on,active,quiet=e.bouts(q,8,2)
        np.testing.assert_array_equal(on,[30*50,58*50])
        self.assertTrue(active[:10].all());self.assertFalse(active[10:30].any());self.assertTrue(active[30:38].all())
    def test_fixed_grid_target_unique_no_future_feature(self):
        q=np.r_[np.ones(25),np.ones(6)*10,np.ones(50),np.ones(6)*10,np.ones(30)]
        rows,on,_=e.plan(q,8,2)
        targets=[v for v in rows if v['category']==r.LEFT]
        self.assertEqual(len(set(v['onset'] for v in targets)),len(targets));self.assertEqual(len(targets),2)
        for v in targets:self.assertTrue(v['deadline']+150<=v['onset']<v['deadline']+350)
        self.assertTrue(all(b['deadline']-a['deadline']==200 for a,b in zip(rows,rows[1:])))
    def test_emg_threshold_source_only_and_qc(self):
        rng=np.random.default_rng(190);source=rng.normal(size=5000);shift=rng.normal(size=5000)*5+20
        p=e.emg_threshold(source);self.assertGreater(p['high'],p['low'])
        q=e.emg_qc(shift,p);self.assertGreater(q['rms_quantiles_10_50_90'][1],e.emg_qc(source,p)['rms_quantiles_10_50_90'][1])
        self.assertEqual(p,e.emg_threshold(source))
    def test_neural_features_window_independent(self):
        rng=np.random.default_rng(191);x=rng.normal(size=(1000,19));z=x.copy();z[500:]+=100
        np.testing.assert_array_equal(e.neural_features(x[300:500]),e.neural_features(z[300:500]))
        self.assertEqual(e.neural_features(x[300:500]).shape,(95,))

if __name__=='__main__':unittest.main()
