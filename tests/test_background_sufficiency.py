import unittest
import numpy as np
from neuroimplant import background_sufficiency as s,background_drift as b

def ref(med=1.):
    return {k:np.full(4,v*med) for k,v in [('median',1.),('q75',1.2),('q95',1.5),('high',2.)]}
def bundle(med=1.):
    return {k:ref(med) for k in s.VIEWS}
def qualified(med=1.,ok=True):
    return {'fixed':bundle(med),'first':bundle(med),'second':bundle(med),'qualified':ok}
def data(n=100,value=1.):
    # finite quiet reference with non-degenerate variation, deterministic
    x=np.tile(np.array([.8,.9,1.,1.1,1.3])[None,:,None]*value,(n,1,4))
    return {'features':{k:x.copy() for k in s.VIEWS},'force':np.array(['quiet']*n,dtype='U12'),'stable':np.ones(n,bool),'index':np.arange(n)*1024,'n':1024*n,'excluded':0}
class BackgroundSufficiencyTests(unittest.TestCase):
    def test_force_gate_requires_stable_and_both_views(self):
        x={k:np.ones((5,4)) for k in s.VIEWS}
        self.assertEqual(s.support('quiet',True,x,bundle()),'supported_quiet')
        self.assertEqual(s.support('quiet',False,x,bundle()),'ambiguous_force_quiet')
        self.assertEqual(s.support('weak',True,x,bundle()),'force_weak')
        x['a'][:,0]=1.6
        self.assertEqual(s.support('quiet',True,x,bundle()),'ambiguous_force_quiet')
        x['b'][:,0]=1.6
        self.assertEqual(s.support('quiet',True,x,bundle()),'sustained_discordance')
    def test_missing_reference(self):
        x={k:np.ones((5,4)) for k in s.VIEWS}
        self.assertEqual(s.support('quiet',True,x,None),'ambiguous_force_quiet')
    def test_insufficient_block(self):
        x=np.full((20,5,4),.96)
        sc,st=s.lower_step(ref(),np.ones(4),x,['supported_quiet']*9+['ambiguous_force_quiet']*11)
        np.testing.assert_equal(sc,np.ones(4));self.assertEqual(st,'insufficient_independent_support')
    def test_partial_block(self):
        sc,st=s.lower_step(ref(),np.ones(4),np.ones((19,5,4)),['supported_quiet']*19)
        np.testing.assert_equal(sc,np.ones(4));self.assertEqual(st,'partial')
    def test_bounded_step(self):
        sc,st=s.lower_step(ref(),np.ones(4),np.full((20,5,4),.91),['supported_quiet']*20)
        self.assertEqual(st,'updated');np.testing.assert_allclose(sc,.975)
        sc,st=s.lower_step(ref(),sc,np.full((20,5,4),1.4),['supported_quiet']*20)
        self.assertEqual(st,'anchor_excursion');np.testing.assert_allclose(sc,.975)
    def test_high_threshold_invariant(self):
        rng=np.random.default_rng(310)
        for w in rng.uniform(0,3,(150,5,4)):
            base=b.states(w,ref());new=s.candidate_states(w,ref(),np.array([.9,1.1,.95,1.05]))
            self.assertEqual([t in s.STRONG for t in base],[t in s.STRONG for t in new])
    def test_prefix_coverage(self):
        d=data();self.assertTrue(s.fit_local(d)['qualified'])
        d['force'][:15]='weak';self.assertEqual(s.fit_local(d)['reason'],'insufficient_half_coverage')
    def test_prefix_shift(self):
        d=data()
        d['features']['a'][20:40]*=2
        self.assertEqual(s.fit_local(d)['reason'],'prefix_state_shift')
    def test_transfer(self):
        src=qualified();target=qualified(1.04)
        self.assertEqual(s.choose_transfer(src,target)[1],'transfer_compatible')
        self.assertEqual(s.choose_transfer(src,qualified(1.5))[1],'local_incompatible')
        self.assertEqual(s.choose_transfer(src,qualified(ok=False))[1],'target_unqualified')
        self.assertEqual(s.choose_transfer(None,target)[1],'local_source_unqualified')
        self.assertIsNone(s.choose_transfer(src,None)[0])
    def test_half_specific_transfer(self):
        target=qualified();target['second']['b']=ref(1.5)
        self.assertEqual(s.choose_transfer(qualified(),target)[1],'local_incompatible')
    def test_causal_update(self):
        d=data(40,.95);mask=np.ones(40,bool);rows,up=s.gated_stream(d,mask,bundle())
        np.testing.assert_allclose([r['scale'] for r in rows[:20]],1)
        self.assertTrue(up.get('updated'))
        other=data(40,.95);other['features']['full'][20:]*=1.9
        rr,_=s.gated_stream(other,mask,bundle())
        self.assertEqual(rows[:20],rr[:20])
    def test_boundary_no_bridge(self):
        d=data(30,.95);d['index'][15:]+=1024
        rows,up=s.gated_stream(d,np.ones(30,bool),bundle())
        self.assertEqual(up,{'partial':2});np.testing.assert_allclose([r['scale'] for r in rows],1)
    def test_unqualified_abstains(self):
        d=data(40);rows,up=s.gated_stream(d,np.ones(40,bool),None)
        self.assertTrue(all(r['state']=='unqualified' for r in rows))
        self.assertEqual(up,{'unqualified':2})
if __name__=='__main__':unittest.main()
