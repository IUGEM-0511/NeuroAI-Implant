import contextlib,io,unittest
import numpy as np
from neuroimplant import conditional as v,support as prev,stop_prepare as sp,risk as r,fewshot as f
from test_active import day

class ConditionalTests(unittest.TestCase):
    def test_class_specific_shift(self):
        centers={3:np.array([0.]),2:np.array([1.])};means={3:np.array([[5.],[5.],[5.],[5.]]),2:np.array([[4.],[4.]])}
        dist={3:[5.]*4,2:[3.]*2};scores={3:[1.]*9,2:[1.]*9}
        upd,info=v.shift_centers(centers,means,dist,scores,[3,2],'target')
        self.assertEqual(info[3]['mode'],'rebuild');np.testing.assert_array_equal(upd[3],[5.])
        np.testing.assert_array_equal(upd[2],centers[2]);self.assertEqual(info[2]['weight'],0)
        upd,info=v.shift_centers(centers,means,dist,scores,[3,2],'all')
        self.assertEqual(info[2]['mode'],'shrink');self.assertAlmostEqual(float(upd[2][0]),2.)
    def test_radius_no_expansion_and_independent_failure(self):
        ss={3:[1.]*9,2:[1.]*7};old={3:[2.,2.],2:[.5,.5]};new={3:[.5,.5],2:[.5,.5]}
        info={3:{'mode':'rebuild'},2:{'mode':'shrink'}}
        rad=v.verify_radii(ss,old,new,info,[3,2])
        self.assertEqual(rad[3]['radius'],1.);self.assertEqual(rad[2]['radius'],1.)
        self.assertEqual(rad[3]['old_outside'],2);self.assertEqual(rad[3]['new_outside'],0)
        rad=v.verify_radii(ss,old,{3:[2.,2.],2:[2.,2.]},info,[3,2])
        self.assertIsNone(rad[3]['radius']);self.assertIsNone(rad[2]['radius'])
        self.assertFalse(v.evidence_ok(rad,[3,2]))
    def test_class_conditional_geometry(self):
        center={3:np.array([0.]),2:np.array([1.])};rad={k:{'radius':1.} for k in center}
        x=np.array([[-.5],[.2],[.5],[1.2],[3.]])
        self.assertEqual(v.geometry(x,center,rad,'union')[0].tolist(),[True,True,True,True,False])
        self.assertEqual(v.geometry(x,center,rad,'target')[0].tolist(),[True,True,True,False,False])
        self.assertEqual(v.geometry(x,center,rad,'exclusive')[0].tolist(),[True,False,False,False,False])
        self.assertEqual(v.geometry(x,center,rad,'margin')[0].tolist(),[True,True,False,False,False])
        self.assertEqual(v.geometry(x,center,rad,'margin')[3].tolist(),[False,True,True,False,False])
        rad[2]['radius']=None
        self.assertFalse(v.geometry(x,center,rad,'margin')[0].any())
        rad[3]['radius']=None
        self.assertFalse(v.geometry(x,center,rad,'union')[0].any())
    def test_verifier_does_not_fit_centers(self):
        d=day('s',n=120);z=prev.source_fit(d,[3,0,2],'balanced50')
        pool=r.subset(d,0,16);x=pool.x.copy();x[pool.offsets[8]:]+=10.
        change=r.Data(x,pool.category,pool.trial,pool.offsets,pool.key)
        first=v.prepare(z,pool,[3,0,2],'all',16);second=v.prepare(z,change,[3,0,2],'all',16)
        for k in first[0]:np.testing.assert_array_equal(first[0][k],second[0][k])
        self.assertEqual(first[2],second[2]);self.assertEqual(first[3],{'budget':16,'fit':8,'verify':8})
    def test_suffix_cannot_change_policy(self):
        ds=[day(str(i),n=120) for i in range(3)];d=ds[-1];*_,test=f.partition(d)
        n=len(d.x)-len(test.x);x=d.x.copy();cat=d.category.copy();x[n:]+=80;cat[n:]=0
        change=r.Data(x,cat,d.trial,d.offsets,d.key)
        with contextlib.redirect_stdout(io.StringIO()):
            a=v.run_person(ds,'p',[1]);b=v.run_person([*ds[:2],change],'p',[1])
        a,b=a['dates'][0],b['dates'][0];self.assertEqual(a['drift'],b['drift'])
        for k in v.METHODS:
            self.assertEqual(a['methods'][k]['fingerprint'],b['methods'][k]['fingerprint'])
            self.assertEqual(a['methods'][k]['gate'],b['methods'][k]['gate'])
            self.assertFalse(a['methods'][k]['gate'])
    def test_stop_annotation_rules(self):
        rows=[{'onset':str(t),'trial_type':k} for t,k in [(0,'StimulusOn'),(1.2,'KeyPress1'),(3,'StimulusOn'),(4,'StopSignal'),(6,'StimulusOn'),(7,'StopSignal'),(7.4,'KeyPress1'),(9,'StimulusOn'),(9.5,'KeyPress1'),(10,'StopSignal'),(12,'StimulusOn')]]
        q,ex=sp.plan(rows,4000)
        self.assertEqual([x['category'] for x in q],[r.LEFT,r.OTHER,sp.FAILED_STOP]);self.assertEqual([x['start'] for x in q],[250,1000,1750])
        self.assertEqual(ex,{'ambiguous_stop_order':1})
        feat=sp.features(np.zeros((200,3)));self.assertEqual(feat.shape,(4,15));self.assertTrue(np.isfinite(feat).all())
if __name__=='__main__':unittest.main()
