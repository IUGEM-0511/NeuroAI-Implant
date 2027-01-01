import unittest
import numpy as np
from neuroimplant.local_reference import LocalReference,stream,scalar_refs
from neuroimplant import way_physiology as w

def refs(n=2,views=('full','a','b')):
    return [{k:{'median':1.,'q75':1.2,'high':2.} for k in views} for j in range(n)]
def feat(v0=1.,v1=1.,views=('full','a','b')):
    return {k:np.tile(np.array([v0,v1],float),(4,5,1)) for k in views}
def consume(a,x,start,seg,good=None):
    return a.consume(x,[True]*4 if good is None else good,start,start+3*a.step,seg)
class LocalTests(unittest.TestCase):
    def test_local_alert_only_after_two_distinct_segments(self):
        a=LocalReference(refs(),[True,True])
        consume(a,feat(1.5),0,0);consume(a,feat(1.5),4096,0)
        self.assertEqual(a.alert.tolist(),[False,False])
        consume(a,feat(1.5),10240,1)
        self.assertEqual(a.alert.tolist(),[True,False])
    def test_unaffected_unit_retained(self):
        a=LocalReference(refs(),[True,True])
        consume(a,feat(1.5),0,0);consume(a,feat(1.5),6144,1)
        r=a.activity({k:v[0] for k,v in feat(3,3).items()})
        self.assertTrue(r['local']);self.assertFalse(r['global']);self.assertEqual(r['ordinary_units'],[1]);self.assertEqual(r['provisional_units'],[0])
    def test_affected_only_provisional(self):
        a=LocalReference(refs(),[False,True])
        r=a.activity({k:v[0] for k,v in feat(3,1).items()})
        self.assertTrue(r['fixed']);self.assertFalse(r['local']);self.assertTrue(r['provisional_only'])
    def test_view_conflict_not_alert_or_provisional(self):
        a=LocalReference(refs(),[False,True])
        f=feat(3);f['a'][:,:,0]=1
        self.assertEqual(consume(a,f,0,0)['events'][0],'ambiguous_view_conflict')
        self.assertFalse(a.activity({k:v[0] for k,v in f.items()})['provisional_only'])
    def test_missing_external_not_drift(self):
        a=LocalReference(refs(),[True,True])
        self.assertEqual(consume(a,feat(3),0,0,[True,False,False,False])['events'],['insufficient_external']*2)
    def test_expired_no_repeat(self):
        a=LocalReference(refs(),[True,True])
        consume(a,feat(1.5),0,0);consume(a,feat(1.5),a.age+4096,1)
        self.assertFalse(a.alert.any())
    def test_different_directions_no_repeat(self):
        a=LocalReference(refs(),[True,True])
        consume(a,feat(1.5),0,0);consume(a,feat(.5),6144,1)
        self.assertFalse(a.alert.any())
    def test_causal_and_no_instantaneous_force_leakage(self):
        ix=np.array([0,1024,2048,3072,6144,7168,8192,9216,10240])
        seg=[0]*4+[1]*5
        x={k:np.concatenate([v,v,v[:1]],axis=0) for k,v in feat(3,3).items()}
        x={k:np.where(np.arange(2)[None,None,:]==1,3,v) for k,v in x.items()}
        # Only the first unit is reference-valid; same-block external changes do not affect current decision.
        r,_=stream(x,ix,seg,[True]*9,refs(),[True,True],1024,2048)
        z,_=stream(x,ix,seg,[False]*9,refs(),[True,True],1024,2048)
        self.assertEqual(r[:8],z[:8]);self.assertFalse(r[-1]['local']);self.assertTrue(z[-1]['local'])
    def test_no_cross_segment_partial(self):
        ix=np.arange(6)*1024;x={k:np.ones((6,5,2)) for k in refs()[0]}
        r,b=stream(x,ix,[0]*3+[1]*3,[True]*6,refs(),[True,True],1024,2048)
        self.assertEqual([v['partial'] for v in b],[3,3]);self.assertEqual(len(r),6)
    def test_missing_anchor_and_nonfinite(self):
        a=LocalReference([None,refs()[0]],[True,True]);f=feat(3,3)
        f['full'][:,:,1]=np.nan
        self.assertFalse(a.activity({k:v[0] for k,v in f.items()})['fixed'])
    def test_duplicate_block_rejected(self):
        a=LocalReference(refs(),[True,True]);consume(a,feat(),0,0)
        with self.assertRaises(ValueError):consume(a,feat(),1024,0)
    def test_local_prefix_half_qualifies_individually(self):
        fixed={k:{'median':np.ones(2),'q75':np.ones(2)*1.2,'high':np.ones(2)*2} for k in refs()[0]}
        split={k:{'median':np.array([1.6,1.])} for k in fixed}
        _,q=scalar_refs(fixed,fixed,split,[10,10]);self.assertEqual(q,[False,True])
    def test_strong_never_outside_fixed(self):
        a=LocalReference(refs(),[False,True])
        for v in (0.1,1.2,2,3):
            r=a.activity({k:x[0] for k,x in feat(v,v).items()})
            self.assertTrue(not(r['local'] or r['provisional_only']) or r['fixed'])
class WayTests(unittest.TestCase):
    def row(self,phase,f,m):
        return {'phase':phase,'force':np.tile(f,(5,1)),'motion':np.full(4,m)}
    def test_distinct_multimodal_strata(self):
        offset=np.zeros(2);lim=np.ones(4)
        self.assertEqual(w.external(self.row('rest',[0,0],.5),offset,lim)[0],'rest_quiet')
        self.assertEqual(w.external(self.row('hold',[2,0],.5),offset,lim)[0],'stationary_force')
        self.assertEqual(w.external(self.row('reach',[0,0],3),offset,lim)[0],'motion_supported')
        self.assertEqual(w.external(self.row('lift',[2,0],3),offset,lim)[0],'force_and_motion')
        self.assertEqual(w.external(self.row('rest',[2,0],.5),offset,lim)[0],'rest_discordant')
    def test_no_calibration_if_insufficient(self):self.assertIsNone(w.fit([],100))
    def test_single_view_only(self):
        a=LocalReference(refs(2,('full',)),[False,True],250,500)
        r=a.activity({'full':feat(3,1)['full'][0]})
        self.assertTrue(r['provisional_only']);self.assertFalse(r['local'])
if __name__=='__main__':unittest.main()
