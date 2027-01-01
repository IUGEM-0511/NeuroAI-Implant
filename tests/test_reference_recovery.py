import unittest
import numpy as np
from neuroimplant.reference_recovery import ReversibleReference,paired_stream
from neuroimplant import loaded_hold as h

def refs(n=2,views=('full','a','b')):
    return [{k:{'median':1.,'q75':1.2,'high':2.} for k in views} for _ in range(n)]
def feat(v0=1.,v1=1.,views=('full','a','b')):
    return {k:np.tile(np.array([v0,v1],float),(4,5,1)) for k in views}
def block(a,x,i,seg=None,good=None):
    return a.consume(x,[True]*4 if good is None else good,i*4096,i*4096+3072,i if seg is None else seg)
def alert(a):
    block(a,feat(1.5),0);block(a,feat(1.5),1)

class RecoveryTests(unittest.TestCase):
    def test_transient_excursion_releases_locally(self):
        a=ReversibleReference(refs(),[True,True]);alert(a)
        self.assertEqual(a.alert.tolist(),[True,False])
        for i in (2,3):self.assertEqual(block(a,feat(),i)['recovery_actions'][0],'supported_buffered')
        z=block(a,feat(),4)
        self.assertEqual(z['recovery_actions'],['released','not_alerted'])
        self.assertEqual(len(z['recovery_used'][0]),3);self.assertEqual(a.alert.tolist(),[False,False])
        self.assertEqual(a.recovered.tolist(),[1,0]);self.assertEqual(a.refs,refs())
    def test_persistent_step_never_releases(self):
        a=ReversibleReference(refs(),[True,True]);alert(a)
        for i in range(2,12):block(a,feat(1.5),i)
        self.assertTrue(a.alert[0]);self.assertEqual(a.recovered[0],0)
    def test_observational_equivalence(self):
        a=ReversibleReference(refs(),[True,True]);b=ReversibleReference(refs(),[True,True])
        for i in range(5):self.assertEqual(block(a,feat(1.5),i),block(b,feat(1.5),i))
    def test_three_segments_needed(self):
        a=ReversibleReference(refs(),[True,True]);alert(a)
        for i in (2,3,4):block(a,feat(),i,2)
        self.assertTrue(a.alert[0])
        block(a,feat(),5,3);self.assertTrue(a.alert[0]);block(a,feat(),6,4);self.assertFalse(a.alert[0])
    def test_insufficient_and_missing_evidence(self):
        a=ReversibleReference(refs(),[True,True]);alert(a)
        for i in range(2,6):self.assertEqual(block(a,feat(),i,good=[True,False,False,False])['recovery_actions'][0],'insufficient_external')
        self.assertTrue(a.alert[0]);self.assertEqual(len(a.support[0]),0)
    def test_high_transient_clears_buffer(self):
        a=ReversibleReference(refs(),[True,True]);alert(a);block(a,feat(),2)
        f=feat();f['a'][0,0,0]=3
        self.assertEqual(block(a,f,3)['recovery_actions'][0],'contradiction')
        self.assertEqual(len(a.support[0]),0)
    def test_inconsistent_support_clears_buffer(self):
        a=ReversibleReference(refs(),[True,True]);alert(a);block(a,feat(.8),2)
        self.assertEqual(block(a,feat(1.1),3)['recovery_actions'][0],'inconsistent_blocks')
        self.assertEqual(len(a.support[0]),0)
    def test_old_evidence_expires(self):
        a=ReversibleReference(refs(),[True,True]);alert(a);block(a,feat(),2);block(a,feat(),3)
        block(a,feat(),70,70)
        self.assertTrue(a.alert[0]);self.assertEqual(len(a.support[0]),1)
    def test_no_upgrade_initial_unqualified(self):
        a=ReversibleReference(refs(),[False,True]);alert(a)
        for i in (2,3,4):block(a,feat(),i)
        self.assertFalse(a.qualified[0]);self.assertTrue(a.alert[0]);self.assertEqual(a.recovered[0],0)
    def test_realert_requires_fresh_segments_and_history(self):
        a=ReversibleReference(refs(),[True,True]);alert(a)
        for i in (2,3,4):block(a,feat(),i)
        self.assertEqual(a.history[0],[])
        block(a,feat(1.5),5);self.assertFalse(a.alert[0])
        block(a,feat(1.5),6);self.assertTrue(a.alert[0])
    def test_causal_release_does_not_change_earlier_rows(self):
        vals=[1.5,1.5,1.,1.,1.,3.]
        f={k:np.concatenate([feat(v)[k] for v in vals]) for k in refs()[0]}
        idx=np.concatenate([np.arange(4)*1024+i*8192 for i in range(len(vals))])
        seg=np.repeat(np.arange(len(vals)),4)
        a,z,b,c=paired_stream(f,idx,seg,[True]*len(idx),refs(),[True,True],1024,2048)
        self.assertTrue(z[19]['alert'][0]);self.assertFalse(z[20]['alert'][0])
        self.assertFalse(a[-1]['local']);self.assertTrue(z[-1]['local']);self.assertEqual(a[-1]['fixed'],z[-1]['fixed'])
    def test_partial_no_support(self):
        f={k:np.ones((6,5,2)) for k in refs()[0]}
        _,_,_,b=paired_stream(f,np.arange(6)*1024,[0]*3+[1]*3,[True]*6,refs(),[True,True],1024,2048)
        self.assertEqual([x['partial'] for x in b],[3,3])
class HoldTests(unittest.TestCase):
    def row(self,phase='hold',f=(2.,-1.),motion=.5,trial=1,sample=0):
        return {'phase':phase,'force':np.tile(f,(5,1)),'motion':np.full(4,motion),'trial':trial,'sample':sample}
    def test_force_rule_requires_all_bins_both_modalities(self):
        self.assertTrue(h.force_stable(self.row()['force'],np.zeros(2)))
        for col in (0,1):
            x=self.row()['force'];x[0,col]=0
            self.assertFalse(h.force_stable(x,np.zeros(2)))
        x=self.row()['force'];x[0,1]=1
        self.assertFalse(h.force_stable(x,np.zeros(2)))
    def test_force_step_between_windows_secondary(self):
        rows=[self.row(sample=0,f=(2.,-1.)),self.row(sample=250,f=(4.,-2.))]
        result=h.evaluate(rows,{'offset':np.zeros(2),'limit':np.ones(4)},{'status':'qualified','limit':[1.]*4})
        self.assertFalse(result[0]['loaded_hold']);self.assertTrue(result[1]['loaded_hold']);self.assertFalse(result[1]['loaded_pair_stable'])
    def test_no_cross_trial_or_sample_gap(self):
        base={'offset':np.zeros(2),'limit':np.ones(4)};cal={'status':'qualified','limit':[1.]*4}
        for rows in ([self.row(sample=0),self.row(sample=250,trial=2)],[self.row(sample=0),self.row(sample=500)]):
            self.assertFalse(h.evaluate(rows,base,cal)[1]['loaded_hold'])
    def test_insufficient_calibration_never_promotes(self):
        base={'offset':np.zeros(2),'limit':np.ones(4)}
        self.assertEqual(h.fit([self.row()],base,20)['status'],'insufficient_loaded_hold')
        res=h.evaluate([self.row(),self.row(sample=250)],base,{'status':'insufficient_loaded_hold'})
        self.assertFalse(res[1]['loaded_hold']);self.assertTrue(res[1]['rest_sustained'])
    def test_motion_reference_calibration_and_cap(self):
        rows=[]
        for i in range(10):
            rows.extend([self.row(trial=i,sample=1000*i,motion=5.),self.row(trial=i,sample=1000*i+250,motion=5.),self.row('reach',trial=i,sample=1000*i+500,motion=3.)])
        res=h.fit(rows,{'offset':np.zeros(2),'limit':np.ones(4)},20)
        self.assertEqual(res['status'],'qualified');self.assertEqual(res['limit'],[3.]*4)
    def test_hold_without_motion_support_never_promotes(self):
        base={'offset':np.zeros(2),'limit':np.ones(4)};cal={'status':'qualified','limit':[2.]*4}
        res=h.evaluate([self.row(motion=3),self.row(sample=250,motion=3)],base,cal)
        self.assertTrue(res[1]['force_stable']);self.assertFalse(res[1]['loaded_hold'])
if __name__=='__main__':unittest.main()
