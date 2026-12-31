import contextlib,io,unittest
from unittest.mock import patch
import numpy as np
from neuroimplant import contrastive as c,fewshot as f,risk as r,sequential as s
from neuroimplant.typing_prepare import trial_plan,sentence
def day(key='day',n=72):
    cat=np.resize([0,2,3],n);x=np.column_stack([1.+cat,2.+(cat==0)])
    return r.Data(x,cat,np.arange(n),tuple(range(n+1)),key)
class ContrastiveTests(unittest.TestCase):
    def test_weights_and_hard_labels(self):
        cat=np.array([0]*4+[2]*4+[3]*4);scores=np.array([.1,.2,.3,.8,.1,.2,.3,.9,.2,.3,.4,.5])
        w,hard=c.phase_weights(cat,scores,True)
        self.assertEqual(np.where(hard)[0].tolist(),[3,7])
        self.assertAlmostEqual(w[cat==3].sum(),.5)
        for k in [0,2]:self.assertAlmostEqual(w[cat==k].sum(),.25)
        self.assertGreater(w[3],w[2]);self.assertGreater(w[7],w[6])
        v,no=c.phase_weights(cat,scores,False);self.assertFalse(no.any());self.assertAlmostEqual(v[0],v[3])
    def test_phase_rows_mixed_event(self):
        d=r.Data(np.array([[1.,1.],[2.,2.],[4.,4.],[1.,2.],[4.,3.],[1.,1.]]),np.array([1,3,3,0,3,0]),np.array([0,0,0,1,1,1]),(0,3,6),'d')
        m=r.fit(d);x,z,cats,h=c.phase_rows(m,1.,d,np.zeros(3))
        self.assertEqual(cats.tolist(),[1,3,0,3]);self.assertEqual(x.shape,(4,3))
        self.assertEqual(c.coverage(d,[0,1,2]),{'recall':2,'state_0':1,'state_1':1,'state_2':0})
        self.assertTrue(np.all((h>=0)&(h<=1)))
    def test_fit_is_deterministic(self):
        d=day();m=r.fit(d);z=np.zeros(3)
        a,i=c.fit_delta(m,1.,d,z,True);b,j=c.fit_delta(m,1.,d,z,True)
        self.assertTrue(i['updated']);self.assertGreater(i['hard'],0);self.assertEqual(i,j);np.testing.assert_array_equal(a,b)
        self.assertGreater(np.linalg.norm(a),0)
        q=r.subset(d,0,2);a,i=c.fit_delta(m,1.,q,z,True)
        self.assertFalse(i['updated']);np.testing.assert_array_equal(a,z)
    def test_coverage_prevents_updates(self):
        d=day();m=r.fit(d);a,t,_,_=f.partition(d);z=np.zeros(3);classes=[0,2,5]
        base=c.operating(t,f.score(m,1.,t,z,False),classes)
        with patch.object(c,'fit_delta',side_effect=AssertionError('must not fit')):
            delta,p,th,info=c.select_update(m,1.,a,t,z,classes,base)
        self.assertEqual(info['reason'],'insufficient class coverage');self.assertFalse(info['accepted']);np.testing.assert_array_equal(delta,z)
    def test_trust_requires_strict_gain_and_no_increased_risk(self):
        base={'all':(0,1000),'negative':(0,900),'state_0':(0,600),'recall':(20,100)}
        self.assertFalse(c.trust_eligible(base,base))
        self.assertTrue(c.trust_eligible(base|{'recall':(30,100)},base))
        self.assertFalse(c.trust_eligible(base|{'all':(1,1000),'recall':(30,100)},base))
        self.assertFalse(c.trust_eligible(base|{'state_0':(0,0),'recall':(30,100)},base))
    def test_logit_shift_and_fallback(self):
        d=day();m=r.fit(d);a,t,_,_=f.partition(d);z=np.zeros(3);classes=[0,2]
        base=c.operating(t,f.score(m,1.,t,z,False),classes)
        with patch.object(c,'fit_delta',return_value=(np.array([0.,0.,100.]),{'updated':True})):
            delta,p,th,info=c.select_update(m,1.,a,t,z,classes,base)
        self.assertFalse(info['accepted']);self.assertEqual(len(info['candidates']),3)
        self.assertTrue(all(q['reason']=='logit shift' for q in info['candidates']));np.testing.assert_array_equal(delta,z)
    def test_accepted_scale_is_smallest_tie(self):
        d=day();m=r.fit(d);a,t,_,_=f.partition(d);z=np.zeros(3);classes=[0,2]
        q={'all':(0,1000),'negative':(0,800),'state_0':(0,500),'state_2':(0,300),'recall':(20,200)}
        p={'risk_recall_feasible':True}
        with patch.object(c,'fit_delta',return_value=(np.array([0.,0.,.1]),{'updated':True})),patch.object(c,'operating',return_value=(p,.5,q|{'recall':(40,200)})):
            delta,_,_,info=c.select_update(m,1.,a,t,z,classes,(p,.5,q))
        self.assertTrue(info['accepted']);self.assertEqual(info['scale'],.25);np.testing.assert_allclose(delta,[0.,0.,.025])
    def test_ranking_ties_missing(self):
        self.assertEqual(c.auc([.9,.8],[.1,.2]),1.)
        self.assertEqual(c.auc([.5],[.5]),.5);self.assertIsNone(c.auc([.5],[]))
    def test_audit_and_suffix_cannot_select_policy(self):
        ds=[day(str(i)) for i in range(3)];d=ds[2];x=d.x.copy();x[25:]+=100
        with contextlib.redirect_stdout(io.StringIO()):
            a=c.run_person(ds,'p');b=c.run_person([*ds[:2],r.Data(x,d.category,d.trial,d.offsets,d.key)],'p')
        aa=a['dates'][0];bb=b['dates'][0]
        self.assertEqual(aa['trust'],bb['trust'])
        for name in c.METHODS:
            self.assertEqual(aa['methods'][name]['policy'],bb['methods'][name]['policy'])
            self.assertEqual(aa['methods'][name]['fingerprint'],bb['methods'][name]['fingerprint'])
    def test_no_rest_exposure_prevents_gate(self):
        d=day();ds=[d,d,d]
        with contextlib.redirect_stdout(io.StringIO()):o=c.run_person(ds,'p',[5])
        for m in o['dates'][0]['methods'].values():
            self.assertEqual(m['audit']['state_5'][1],0);self.assertFalse(m['gate'])
    def test_typing_timing_and_no_gap_labels(self):
        self.assertFalse(sentence('DO_NOTHING'));self.assertFalse(sentence('LEFT RING - Extend Upwards'));self.assertTrue(sentence('This is a test.'))
        rows=[{'trial_type':'This is a test.','onset':'0','duration':'3','go_cue_onset':'1.5'},
              {'trial_type':'DO_NOTHING','onset':'3','duration':'3','go_cue_onset':'4.5'},
              {'trial_type':'This is too short.','onset':'6','duration':'1','go_cue_onset':'6.8'},
              {'trial_type':'This is another test.','onset':'8','duration':'3','go_cue_onset':'9.5'}]
        self.assertEqual(trial_plan(rows,1100),[{'trial_index':0,'first_sample':90},{'trial_index':3,'first_sample':890}])
if __name__=='__main__':unittest.main()
