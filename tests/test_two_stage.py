import unittest
import numpy as np
from neuroimplant import risk as r
from neuroimplant import two_stage as t
from neuroimplant import ecog_prepare as e

class TwoStageTests(unittest.TestCase):
    def test_state_labels(self):
        np.testing.assert_array_equal(t.state_labels(np.array([-1,0,1,2,3,4])),[-1,0,1,2,2,2])
    def test_causal_reset(self):
        p=np.array([[.94,.05,.01],[.92,.07,.01],[.2,.79,.01],[.25,.74,.01],[.2,.01,.79],[.94,.05,.01],[.2,.79,.01]])
        ex=1-p[:,0]
        out=t.adaptive(p,ex,(0,5,7),.3,.1)
        np.testing.assert_allclose(out[[0,1,2,4,5,6]],p[[0,1,2,4,5,6]])
        np.testing.assert_allclose(out[3],.75*p[3]+.25*p[2])
        changed=p.copy();changed[4:]=[.98,.01,.01]
        np.testing.assert_allclose(t.adaptive(changed,1-changed[:,0],(0,5,7),.3,.1)[:4],out[:4])
    def test_direct_does_not_force_no_command(self):
        p=np.array([[.7,.2,.1],[.1,.3,.6]])
        np.testing.assert_array_equal(t.policy(p,1-p[:,0],(0,2),t.BASE)[0],[0,2])
        np.testing.assert_array_equal(t.policy(p,1-p[:,0],(0,2),t.DIRECT)[0],[1,2])
    def test_masks_whole_disjoint_trials(self):
        cat=np.repeat([0,3,0,3,0,3,0,3],3)
        d=r.Data(np.ones((24,2)),cat,np.repeat(np.arange(8),3),(0,24),"toy")
        a,b=t.external_masks(d)
        self.assertFalse((a&b).any());self.assertTrue((a|b).all())
        self.assertEqual(set(d.y[a]),{0,1});self.assertEqual(set(d.y[b]),{0,1})
        self.assertEqual(set(d.trial[a])&set(d.trial[b]),set())
    def test_fit_stage_probabilities(self):
        rng=np.random.default_rng(3)
        cat=np.repeat([0,1,2,3,4],30)
        x=rng.uniform(0,.1,(len(cat),5))+np.eye(5)[cat]
        data=r.Data(x,cat,np.arange(len(cat)),(0,len(cat)),"toy")
        s=t.stages(data,data,np.ones(len(cat),bool),.5,False)
        p,ex,direction,state=t.factor(s,data)
        np.testing.assert_allclose(p.sum(1),1);np.testing.assert_allclose(p[:,1:],state[:,2,None]*direction[:,1:])
        self.assertTrue((p>=0).all())
        self.assertGreater((state.argmax(1)==t.state_labels(cat)).mean(),.9)
        self.assertGreater((direction[cat>=2].argmax(1)==data.y[cat>=2]).mean(),.9)
    def test_spectral_causal_and_band(self):
        x=np.column_stack([np.sin(2*np.pi*20*np.arange(1000)/500),np.sin(2*np.pi*100*np.arange(1000)/500)])
        a=e.spectral(x)
        self.assertEqual(a.shape,(10,4));self.assertTrue((a>=0).all())
        self.assertGreater(a[:,0].mean(),a[:,2].mean())
        self.assertGreater(a[:,3].mean(),a[:,1].mean())
        x[500:]=0;np.testing.assert_array_equal(e.spectral(x)[:5],a[:5])
    def test_even_sampling(self):
        self.assertEqual(e.evenly(list(range(10)),3),[0,4,9])
        self.assertFalse(e.intersects(1,2,[(2,3)]))
        self.assertTrue(e.intersects(1,2,[(1.5,3)]))
if __name__=="__main__":unittest.main()
