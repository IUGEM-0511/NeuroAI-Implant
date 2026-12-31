import unittest
import numpy as np
from neuroimplant import force_reengagement as q, force_phases as p

class ForceReengagement(unittest.TestCase):
    def test_no_initial_tonic_or_gap_imputation(self):
        x=np.r_[np.ones(30)*.3,np.zeros(12),np.ones(40)*.3,np.nan,np.ones(30)*.3]
        e,a=q.engagement(x)
        self.assertEqual(a.tolist(),[42])
        self.assertTrue((e[:42]<0).all())
        self.assertTrue((e[82:]<0).all())
    def test_low_plateau_recovered_without_targets(self):
        x=np.r_[np.zeros(30),np.full(100,.3),np.zeros(30)]
        old=p.phase_rows(x,x)
        rows,ev=q.annotate(x[:,None],x[:,None],old)
        self.assertGreater(sum(v['level']=='low' for v in rows),0)
        self.assertEqual(sum(v['category']==q.TARGET for v in rows),sum(v['category']==q.TARGET for v in old['recovered_rows']))
        self.assertEqual(len(ev),0)
    def test_continuous_rising_falling_and_no_initial_target(self):
        x=np.r_[np.zeros(30),np.full(45,.30),np.full(45,.60),np.full(45,.30),np.zeros(30)]
        e=q.paired_engagement(x,x)
        ev=q.change_candidates(x,x,e,lambda a,b:True,[])
        self.assertEqual([d for i,d in ev],[1,-1])
        self.assertTrue(all(e[i]>=0 for i,d in ev))
        old=p.phase_rows(x,x);rows,ev=q.annotate(x[:,None],x[:,None],old)
        self.assertTrue(all(v['category']==q.UNKNOWN for v in rows if v['change']))
    def test_missing_view_and_hand_ambiguity(self):
        x=np.r_[np.zeros(30),np.full(100,.3),np.zeros(30)]
        old=p.phase_rows(x,x)
        z=x.copy();z[40:80]=np.nan
        rows,_=q.annotate(x[:,None],z[:,None],old)
        self.assertFalse(any(v['level'] for v in rows if 2500<=v['deadline']<=4000))
        rows,_=q.annotate(np.c_[x,x],np.c_[x,x],old)
        self.assertFalse(any(v['level'] for v in rows))
    def test_opposing_change_cannot_match(self):
        x=np.r_[np.zeros(30),np.full(45,.3),np.full(45,.6)]
        z=np.r_[np.zeros(30),np.full(45,.6),np.full(45,.3)]
        self.assertFalse(q.change_candidates(x,z,q.paired_engagement(x,z),lambda a,b:True,[]))
    def test_event_risk_includes_target_blocks_and_unknown_changes(self):
        y=np.array([q.TARGET,q.HOLD,q.HOLD,q.UNKNOWN,q.CHANGE,q.REST,q.RELEASE])
        g,short=q.blocks([y[:5],y[5:]])
        v=q.measure(y,g,np.ones(7),.5)
        self.assertEqual(v['slot_all'],(6,7))
        self.assertEqual(v['event_all'],(2,2))
        self.assertEqual(v['event_hold'],(1,1))
        self.assertEqual(v['event_unknown'],(1,1))
        self.assertEqual(v['event_change'],(1,1))
        self.assertEqual(v['event_recall'],(1,1))
        self.assertEqual(short,1)
    def test_blocks_do_not_cross_record_partition(self):
        g,short=q.blocks([[0,0],[0,0,0,0,0,0]])
        self.assertEqual(g.tolist(),[0,0,1,1,1,1,1,2])
        self.assertEqual(short,2)
    def test_event_budget_stricter_and_reject_all_is_infeasible(self):
        y=np.array([q.TARGET]+[q.HOLD]*499)
        g,_=q.blocks([y])
        sc=np.r_[.6,.9,np.zeros(len(y)-2)]
        self.assertTrue(q.tune(y,g,sc,False)['feasible']) # 1/99 or 1/100? hold appears in 100 blocks
        self.assertFalse(q.tune(y,g,np.zeros(len(y)),True)['feasible'])
        # two wrong accepts, same 1 second block: slot rate small, event rate larger (50 blocks)
        y=np.array([q.TARGET]+[q.HOLD]*249);g,_=q.blocks([y]);sc=np.r_[.6,.9,np.zeros(len(y)-2)]
        self.assertTrue(q.tune(y,g,sc,False)['feasible'])
        self.assertFalse(q.tune(y,g,sc,True)['feasible'])
if __name__=='__main__':unittest.main()
