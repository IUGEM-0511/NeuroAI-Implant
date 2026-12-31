import unittest
import numpy as np
from neuroimplant import onset_quality as o, motion_alignment as m, risk as r, intent_evidence as ie
class OnsetQualityTests(unittest.TestCase):
    def test_reference_is_past_only_and_has_warmup(self):
        q=np.arange(1.,101.)
        a=o.prior_reference(q,20,10);z=q.copy();z[60:]*=100
        b=o.prior_reference(z,20,10)
        self.assertTrue(np.isnan(a[:30]).all())
        np.testing.assert_array_equal(a[:70],b[:70])
        self.assertAlmostEqual(a[30],np.quantile(q[:20],.2))
    def test_local_rms_affine_invariance_and_constant(self):
        x=np.tile(np.arange(50.),600)*np.repeat(np.r_[np.ones(400),6*np.ones(200)],50)
        a=o.detect_ratio(o.local_rms(x),160,1.5,3.)
        b=o.detect_ratio(o.local_rms(x*7.5+200),160,1.5,3.)
        for p,q in zip(a,b):np.testing.assert_array_equal(p,q)
        self.assertTrue(np.all(o.local_rms(np.zeros(100))==0))
        self.assertTrue(np.all(o.detect_ratio(np.zeros(300),160,1.5,3.)[1]==-1))
    def test_consensus_bound_and_ambiguous_reject(self):
        g,u=o.consensus_onsets([[1000,2000],[1050,2100],[1000,2050]])
        self.assertEqual(g,[(1000,1100),(2000,2150)]);self.assertEqual(u,[0,0,0])
        self.assertEqual(o.consensus_onsets([[1000],[950,1050],[1000]])[0],[])
        self.assertEqual(o.consensus_onsets([[1000],[900],[1100]])[0],[])
    def test_slot_unknown_and_unique_targets(self):
        states=np.zeros(100,int);lo=np.ones(100,bool)
        rows,groups,_=o.consensus_slots(5000,[(np.array([1000]),states,lo)]*3)
        self.assertEqual(sum(v['category']==r.LEFT for v in rows),1)
        states2=states.copy();states2[:30]=-1
        rr,_,_=o.consensus_slots(5000,[(np.array([1000]),states,lo),(np.array([1000]),states2,lo),(np.array([1000]),states,lo)])
        self.assertEqual(sum(v['category']==r.LEFT for v in rr),0)
        self.assertTrue(any(v['category']==o.UNKNOWN for v in rr))
    def test_coverage_gate_no_target_or_low_coverage(self):
        base={'counts':{'3':5,'0':20,'2':20,'5':5}}
        self.assertTrue(o.coverage_gate([base]*5)['passed'])
        gap={'counts':{'3':0,'0':20,'2':20,'5':5}}
        self.assertFalse(o.coverage_gate([base,base,gap,base,base])['passed'])
        low={'counts':{'3':5,'0':20,'2':20,'5':100}}
        self.assertFalse(o.coverage_gate([low,base,base,base,base])['passed'])
    def test_unknown_commands_are_wrong_not_ignored(self):
        from neuroimplant import fewshot as f,temporal as t
        y=np.array([r.LEFT,r.REST,r.OTHER,o.UNKNOWN]);p=np.ones(len(y))
        z,_=f.evaluate(t.one_data(y,'test'),p,.5,list(o.CLASSES))
        self.assertEqual(z['all'],(3,4))
        self.assertEqual(z['state_5'],(1,1))
        self.assertEqual(z['recall'],(1,1))
    def test_speed_uses_measured_intervals_and_gaps(self):
        t=np.arange(0.,1.,.01);x=np.c_[100*t,np.zeros((len(t),2))]
        q=m.speed_bins(t,x,0,1000)
        np.testing.assert_allclose(q[np.isfinite(q)],100)
        keep=(t<.2)|(t>.8);bad=m.speed_bins(t[keep],x[keep],0,1000)
        self.assertTrue(np.isnan(bad[5:15]).all())
    def test_speed_unknown_resets_rearm(self):
        v=np.r_[np.zeros(15),np.full(5,100.),np.nan,np.full(50,100.),np.zeros(12),np.full(5,100.)]
        on,states,_=m.detect_speed(v,20.,80.)
        self.assertEqual(on.tolist(),[750,4150])
        self.assertTrue(np.all(states[20:71]==-1))
    def test_manifest_selection_distinct_and_size_order(self):
        a=[{'size':n,'path':p+'_ieeg.eeg'} for n,p in [(5,'sub-02/a'),(2,'sub-01/x'),(1,'sub-01/y'),(4,'sub-03/z')]]
        self.assertEqual(m.run_selection(a),['sub-01/y','sub-03/z'])
if __name__=='__main__':unittest.main()
