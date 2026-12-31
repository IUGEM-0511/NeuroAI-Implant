import unittest
import numpy as np
from neuroimplant import force_phases as p, sequential as s, risk as r

class ForcePhases(unittest.TestCase):
    def test_four_phases_and_preserve_targets(self):
        x=np.r_[np.zeros(60),np.ones(60),np.zeros(60),np.ones(60),np.zeros(240)]
        q=p.phase_rows(x,x)
        c=p.tally(q['strict_rows'])
        for k in p.KNOWN:self.assertGreater(c[str(k)],0)
        for a,b,d in zip(q['rows'],q['strict_rows'],q['recovered_rows']):
            self.assertEqual(a['category']==p.TARGET,b['category']==p.TARGET)
            self.assertEqual(b['category']==p.TARGET,d['category']==p.TARGET)
            if b['category']!=d['category']:
                self.assertEqual(b['category'],p.UNKNOWN)
                self.assertIn(d['category'],(p.REST,p.HOLD))
    def test_missing_evidence_cannot_create_target(self):
        x=np.r_[np.zeros(80),np.ones(80),np.zeros(80)]
        q=p.phase_rows(x,np.full_like(x,np.nan))
        self.assertEqual(p.tally(q['recovered_rows'])[str(p.TARGET)],0)
        self.assertEqual(p.tally(q['recovered_rows'])[str(p.HOLD)],0)
    def test_release_no_gap(self):
        active=np.r_[np.zeros(10),np.ones(20),np.zeros(20)].astype(int)
        quiet=active==0
        self.assertEqual(p.releases((np.array([500]),active,quiet)).tolist(),[1500])
        active[25]=-1
        self.assertEqual(len(p.releases((np.array([500]),active,quiet))),0)
    def test_no_ambiguous_join(self):
        self.assertEqual(p.join_groups([(100,150)],[(150,200)]),[(100,200)])
        self.assertEqual(p.join_groups([(100,150)],[(100,150),(150,200)]),[])
    def test_no_hold_as_target_on_initial_tonic(self):
        x=np.ones(300);q=p.phase_rows(x,x)
        self.assertEqual(p.tally(q['recovered_rows'])[str(p.TARGET)],0)
    def test_threshold_ties_and_unknown_errors(self):
        y=np.array([p.TARGET,p.HOLD,p.RELEASE,p.UNKNOWN,p.REST,p.TARGET])
        sc=np.array([.8,.2,.3,.8,.1,.9])
        q=p.observations(y,sc,.8)
        self.assertEqual(q['all'],(1,6));self.assertEqual(q['recall'],(2,2))
        self.assertEqual(q['state_'+str(p.UNKNOWN)],(1,1))
        q=p.choose_fast(y,sc)
        self.assertEqual(q['threshold'],.9)
        self.assertTrue(q['risk_recall_feasible'])
    def test_gate_requires_release(self):
        rows=[{'category':k} for k in (p.REST,p.HOLD,p.TARGET) for _ in range(20)]
        self.assertFalse(p.phase_gate([rows]*5)['passed'])
        rows +=[{'category':p.RELEASE}]*5
        self.assertTrue(p.phase_gate([rows]*5)['passed'])
    def test_reject_all_is_not_recall_success(self):
        y=np.array([p.TARGET,p.HOLD,p.UNKNOWN,p.REST,p.RELEASE])
        q=p.choose_fast(y,np.zeros(len(y)))
        self.assertFalse(q['risk_recall_feasible'])
        self.assertEqual(q['threshold'],2.)
if __name__=='__main__':unittest.main()
