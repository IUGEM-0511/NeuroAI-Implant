import unittest
import numpy as np
from neuroimplant.window_recovery import WindowRecovery,candidate_stream
from neuroimplant.reference_recovery import ReversibleReference,paired_stream
from neuroimplant import gain_stress as g,force_adjustment as f
def refs(n=2):
    return [{'full':{'median':1.,'q75':1.2,'high':2.}} for _ in range(n)]
def feat(n=4,v=1.,other=1.):
    return {'full':np.tile(np.array([v,other],float),(n,5,1))}
def feed(a,i,v=1.,n=4,eligible=None,segment=None):
    start=i*8192;return a.consume(feat(n,v),np.ones(n,bool) if eligible is None else eligible,start,start+(n-1)*1024,i if segment is None else segment)
def alert(a):
    feed(a,0,1.5);feed(a,1,1.5)
class Recovery(unittest.TestCase):
    def test_sparse_windows_release_without_lowering_minimum(self):
        a=WindowRecovery(refs(),[True,True]);b=ReversibleReference(refs(),[True,True])
        alert(a);alert(b)
        for i in range(2,7):
            feed(a,i,eligible=[True,False,False,False]);feed(b,i,eligible=[True,False,False,False])
            self.assertTrue(a.alert[0])
        z=feed(a,7,eligible=[True,False,False,False]);feed(b,7,eligible=[True,False,False,False])
        self.assertFalse(a.alert[0]);self.assertTrue(b.alert[0]);self.assertEqual(len(z['recovery_used'][0]),6)
    def test_partial_support_no_partial_alert(self):
        a=WindowRecovery(refs(),[True,True])
        for i in range(2):feed(a,i,1.5,n=2)
        self.assertFalse(a.alert.any())
        feed(a,2,1.5);feed(a,3,1.5)
        for i in (4,5,6):z=feed(a,i,n=2)
        self.assertEqual(z['recovery_actions'][0],'released')
    def test_three_segments_required(self):
        a=WindowRecovery(refs(),[True,True]);alert(a)
        for i in (2,3,4):feed(a,i,segment=2)
        self.assertTrue(a.alert[0])
        feed(a,5,segment=3);self.assertTrue(a.alert[0])
        feed(a,6,segment=4);self.assertFalse(a.alert[0])
    def test_conflict_clears_support(self):
        a=WindowRecovery(refs(),[True,True]);alert(a);feed(a,2)
        z=feed(a,3,1.5,n=2)
        self.assertEqual(z['recovery_actions'][0],'window_contradiction');self.assertFalse(a.support[0])
    def test_persistent_gain_synthetic(self):
        a=WindowRecovery(refs(),[True,True]);alert(a)
        for i in range(2,10):feed(a,i,1.5)
        self.assertTrue(a.alert[0]);self.assertEqual(a.recovered[0],0)
    def test_initially_unqualified_not_promoted(self):
        a=WindowRecovery(refs(),[False,True]);alert(a)
        for i in (2,3,4):feed(a,i)
        self.assertTrue(a.alert[0]);self.assertFalse(a.qualified[0])
    def test_expiration_and_no_reuse(self):
        a=WindowRecovery(refs(),[True,True]);alert(a);feed(a,2,eligible=[True,False,False,False]);feed(a,40,n=2)
        self.assertEqual(len(a.support[0]),2)
        with self.assertRaises(ValueError):feed(a,40,n=2)
    def test_release_after_predictions(self):
        a=WindowRecovery(refs(),[True,True]);alert(a)
        for i in (2,3):feed(a,i,n=2)
        self.assertTrue(a.activity({'full':np.ones((5,2))*3})['alert'][0])
        feed(a,4,n=2)
        self.assertFalse(a.activity({'full':np.ones((5,2))*3})['alert'][0])
    def test_whole_block_contradiction(self):
        a=WindowRecovery(refs(),[True,True]);alert(a);feed(a,2)
        f=feat();f['full'][:3,:,0]=1.5
        z=a.consume(f,[True]*4,3*8192,3*8192+3072,3)
        self.assertEqual(z['recovery_actions'][0],'block_contradiction');self.assertEqual(len(a.support[0]),0)
    def test_target_only_exact_separability(self):
        n=28;idx=np.arange(n)*250+np.repeat(np.arange(7),4)*500;seg=np.repeat(np.arange(7),4)
        x=np.concatenate([feat()['full']*(1.5 if i<2 else 1.) for i in range(7)],axis=0)
        elig=np.ones(n,bool);gain=np.where(np.arange(n)<12,2.,1.)
        x[:, :, 0]*=gain[:,None]
        a,b,_,_=paired_stream({'full':x},idx,seg,elig,refs(),[True,True],250,500)
        c,_=candidate_stream({'full':x},idx,seg,elig,refs(),[True,True],250,500)
        target=g.target_stream(x[:,:,0],idx,seg,elig,refs()[0],np.ones(n))
        for k,full in zip(g.MODES,(a,b,c)):
            rr,_=target[k]
            self.assertEqual([z['alert'][0] for z in full],[z['alert'][0] for z in rr])
            self.assertEqual([0 in z['ordinary_units'] for z in full],[z['local'] for z in rr])
class Adjustment(unittest.TestCase):
    def row(self,i,grip=3.,load=-2.,motion=.5,trial=1,phase='hold'):
        return {'sample':i*250,'trial':trial,'phase':phase,'force':np.tile([grip,load],(5,1)),'motion':np.full(4,motion)}
    def label(self,rows):
        return f.evaluate(rows,{'offset':np.zeros(2),'limit':np.ones(4)},{'status':'qualified','limit':[2.]*4},{'status':'qualified','q95_N':[.1,.1]})[-1]['change_proxy']
    def test_stable_hold(self):self.assertEqual(self.label([self.row(i) for i in range(3)]),'within_envelope')
    def test_transient_return(self):self.assertEqual(self.label([self.row(0),self.row(1,4.),self.row(2)]),'transient_return')
    def test_force_adjustment_stable_posture(self):self.assertEqual(self.label([self.row(0),self.row(1,4.),self.row(2,4.)]),'sustained_change_stable_posture')
    def test_force_adjustment_with_motion(self):self.assertEqual(self.label([self.row(0),self.row(1,4.,motion=3),self.row(2,4.,motion=3)]),'sustained_change_motion')
    def test_gap_or_different_trial_no_prediction(self):
        self.assertEqual(self.label([self.row(0),self.row(1,4.),self.row(3,4.)]),'insufficient_contiguous_hold')
        self.assertEqual(self.label([self.row(0),self.row(1,4.),self.row(2,4.,trial=2)]),'insufficient_contiguous_hold')
    def test_sign_reversal_rejected(self):self.assertEqual(self.label([self.row(0),self.row(1,4.,load=2.),self.row(2,4.,load=2.)]),'unsupported_force_or_anchor')
    def test_opposite_changes_unresolved(self):self.assertEqual(self.label([self.row(0),self.row(1,4.),self.row(2,2.)]),'unresolved')
    def test_missing_reference(self):self.assertEqual(f.fit([],None,{'status':'unqualified'})['status'],'hold_reference_unavailable')
if __name__=='__main__':unittest.main()
