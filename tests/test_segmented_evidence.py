import unittest,json
import numpy as np
from neuroimplant import segmented_evidence as s,background_drift as b

def ref(m=1.):
    return {k:np.full(4,v*m) for k,v in [('median',1.),('q75',1.2),('q95',1.5),('high',2.)]}
def anchor():
    return {k:ref() for k in s.VIEWS}
def feat(n=4,v=.96):
    return {k:np.full((n,5,4),v) for k in s.VIEWS}
def supported(v=.96,n=4):
    return {'reason':'support','stable':n,'supported':n,'ratios':np.full((3,4),v).tolist()}
def streams(n=16,v=.96):
    ix=np.arange(n)*1024
    ix[8:]+=2048 # real discontinuity
    return {'index':ix,'features':feat(n,v),'force':np.array(['quiet']*n,dtype='U12'),'stable':np.ones(n,bool)}
def feed(acc,i,segment,v=.96,n=4):
    return acc.consume(supported(v,n),i,i+3*1024,segment)
class SegmentedEvidenceTests(unittest.TestCase):
    def test_partial_blocks_fail(self):
        q=s.block_evidence(feat(3),['quiet']*3,[True]*3,anchor())
        self.assertEqual(q['reason'],'partial')
    def test_external_missing_not_drift(self):
        r=s.block_evidence(feat(v=1.5),['unknown']*4,[False]*4,anchor())
        self.assertEqual(r['reason'],'insufficient_external')
    def test_view_conflict(self):
        x=feat();x['a'][:]=1.5
        self.assertEqual(s.block_evidence(x,['quiet']*4,[True]*4,anchor())['reason'],'ambiguous_view_conflict')
    def test_true_synthetic_shift_corroborated(self):
        q=s.block_evidence(feat(v=1.4),['quiet']*4,[True]*4,anchor())
        self.assertEqual(q['reason'],'excursion')
        self.assertEqual(q['directions'],[[0,1],[1,1],[2,1],[3,1]])
        a=s.Accumulator(anchor(),True)
        a.consume(q,0,3072,0)
        r=a.consume(q,6144,9216,1)
        self.assertEqual(r['event'],'repeated_discrepancy');self.assertEqual(a.status,'suspended')
    def test_activation_and_shift_not_identifiable(self):
        # Equal measured amplitudes and low force can be actual activation OR synthetic gain shift.
        z=feat(v=1.5)
        a=s.block_evidence(z,['quiet']*4,[True]*4,anchor())
        b=s.block_evidence(z,['quiet']*4,[True]*4,anchor())
        self.assertEqual(a,b);self.assertEqual(a['reason'],'excursion')
    def test_cross_segment_recovery(self):
        a=s.Accumulator(anchor(),False)
        feed(a,0,0);feed(a,4096,0)
        self.assertEqual(a.status,'unqualified')
        q=feed(a,10240,1)
        self.assertTrue(q['promotion']);self.assertEqual(a.status,'recovered_lower')
        self.assertEqual(q['event'],'accepted_changed');np.testing.assert_allclose(a.scale,.975)
        self.assertEqual(len(q['used']),3);self.assertEqual(len(a.buffer),0)
    def test_require_two_segments_and_eight_windows(self):
        a=s.Accumulator(anchor(),False)
        for i in range(3):feed(a,i*4096,0,n=2)
        self.assertEqual(a.status,'unqualified')
        r=feed(a,16384,1,n=2)
        self.assertTrue(r['promotion']);self.assertEqual(sum(x['supported'] for x in r['used']),8)
    def test_conflicting_blocks_not_combined(self):
        a=s.Accumulator(anchor(),True)
        feed(a,0,0,.76);r=feed(a,4096,1,1.24)
        self.assertEqual(r['event'],'conflicting_blocks');self.assertEqual(len(a.buffer),0)
        np.testing.assert_allclose(a.scale,1.)
    def test_expiry(self):
        a=s.Accumulator(anchor(),False)
        feed(a,0,0);feed(a,4096,0)
        r=feed(a,s.MAX_AGE+8192,1)
        self.assertEqual(r['expired'],2);self.assertEqual(a.status,'unqualified')
    def test_no_reuse_or_out_of_order(self):
        a=s.Accumulator(anchor(),True);feed(a,0,0)
        with self.assertRaises(ValueError):feed(a,2048,1)
        with self.assertRaises(ValueError):a.consume(supported(),4096,4096,1)
    def test_no_boundary_bridge(self):
        d=streams(10)
        d['index']=np.arange(10)*1024
        d['index'][3:]+=2048
        d['index'][6:]+=2048
        r,bl=s.segmented_stream(d,np.ones(10,bool),anchor(),False)
        self.assertEqual(len(r),10)
        self.assertEqual(sum(x['event']=='partial' for x in bl),2)
        json.dumps(bl,allow_nan=False)
        for x in bl:
            if x['event']!='partial':self.assertEqual(x['end']-x['start'],3072)
    def test_causal_force_gate(self):
        d=streams();rows,blocks=s.segmented_stream(d,np.ones(16,bool),anchor(),False)
        self.assertTrue(any(x['promotion'] for x in blocks))
        self.assertTrue(all(z['reference']=='unqualified' for z in rows[:12]))
        self.assertEqual(rows[12]['reference'],'recovered_lower')
        d['force'][12:]='stronger';d['stable'][12:]=False
        rr,_=s.segmented_stream(d,np.ones(16,bool),anchor(),False)
        self.assertEqual([z['state'] for z in rows[:16]],[z['state'] for z in rr[:16]])
    def test_provisional_is_not_normal(self):
        z={k:np.full((5,4),3.) for k in s.VIEWS}
        self.assertEqual(s.classify(z,anchor(),'unqualified',np.ones(4)),'provisional_strong')
        self.assertEqual(s.classify(z,anchor(),'qualified',np.ones(4)),'strong_or_burst')
        z['b'][:]=.9
        self.assertEqual(s.classify(z,anchor(),'recovered_lower',np.ones(4)),'unqualified')
        self.assertEqual(s.classify(z,None,'qualified',np.ones(4)),'unqualified')
    def test_high_boundary_safe_on_qualified(self):
        rng=np.random.default_rng(320)
        for w in rng.uniform(0,3,(100,5,4)):
            f={k:w for k in s.VIEWS}
            q=s.classify(f,anchor(),'qualified',np.array([.9,1.1,1.,.95]))
            fixed=b.peripheral_state(b.states(w,anchor()['full']))
            self.assertEqual(q=='strong_or_burst',fixed=='strong_or_burst')
    def test_same_array_consensus_required(self):
        z={k:np.full((5,4),.9) for k in s.VIEWS}
        z['full'][:,0]=3;z['a'][:,0]=3;z['b'][:,1]=3
        self.assertFalse(s.strong_consensus(z,anchor()))
    def test_no_anchor_and_force_active_no_update(self):
        d=streams();d['force'][:]='weak';d['stable'][:]=False
        rr,bb=s.segmented_stream(d,np.ones(16,bool),None,False)
        self.assertTrue(all(x['state']=='unqualified' for x in rr))
        self.assertTrue(all(x['event']=='no_anchor' for x in bb))
        rr,bb=s.segmented_stream(d,np.ones(16,bool),anchor(),False)
        self.assertFalse(any(x['promotion'] for x in bb))
if __name__=='__main__':unittest.main()
