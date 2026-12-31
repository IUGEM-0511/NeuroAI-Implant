import contextlib,io,unittest
import numpy as np
from neuroimplant import fewshot as f,risk as r,sequential as s
from neuroimplant.fewshot_prepare import select

def day(key='day',n=72):
    cat=np.resize([0,2,3],n);x=np.column_stack([1.+cat,2.+(cat==0)])
    return r.Data(x,cat,np.arange(n),tuple(range(n+1)),key)

class FewshotTests(unittest.TestCase):
    def test_partition(self):
        d=day();folds=f.partition(d)
        self.assertEqual([len(q.offsets)-1 for q in folds],[14,11,11,36])
        self.assertEqual(np.concatenate([q.trial for q in folds]).tolist(),d.trial.tolist())
        for i,q in enumerate(folds):
            for p in folds[:i]:self.assertFalse(set(q.trial)&set(p.trial))
    def test_direct_evidence(self):
        d=day();m=r.fit(d);zero=np.zeros(3)
        hard=f.score(m,1.,d,zero,True);direct=f.score(m,1.,d,zero,False)
        np.testing.assert_array_equal(hard,s.score(m,1.,d))
        self.assertTrue(np.any(hard==0));self.assertTrue(np.all(direct>0))
        np.testing.assert_allclose(hard[hard>0],direct[hard>0])
    def test_update(self):
        d=day();m=r.fit(d);q=r.subset(d,0,8)
        a,i=f.update(m,1.,q);b,j=f.update(m,1.,q)
        self.assertTrue(i['updated']);self.assertEqual(i,j);self.assertGreater(np.linalg.norm(a),0)
        np.testing.assert_array_equal(a,b)
        a,i=f.update(m,1.,r.subset(d,0,2))
        self.assertFalse(i['updated']);np.testing.assert_array_equal(a,np.zeros(3))
    def test_fingerprint(self):
        m=r.fit(day());z=np.zeros(3)
        a=f.fingerprint(m,1.,z,True,.5,[0,2])
        for d,h,t,c in [(z,False,.5,[0,2]),(z,True,.6,[0,2]),(z+.01,True,.5,[0,2]),(z,True,.5,[0])]:
            self.assertNotEqual(a,f.fingerprint(m,1.,d,h,t,c))
    def test_gate(self):
        p={'risk_recall_feasible':True}
        q={'all':(0,1000),'state_0':(0,1000),'recall':(100,100)}
        self.assertTrue(f.audit_gate(p,q,f.bounds(q,.001)))
        for bad in [q|{'state_0':(0,0)},q|{'recall':(0,100)},q|{'all':(1,10)}]:
            self.assertFalse(f.audit_gate(p,bad,f.bounds(bad,.001)))
        self.assertFalse(f.audit_gate({'risk_recall_feasible':False},q,f.bounds(q,.001)))
    def test_inheritance(self):
        q={'all':(0,1000),'recall':(100,100)};old={'id':'abc','rows':[(1,q)]}
        p={'risk_recall_feasible':True};n={'p':.5,'flag':False};a={'flag':False}
        self.assertEqual(f.inherit(old,'abc',p,q,n,a)[0],old['rows'])
        for ident,policy,now,neural,risk in [('new',p,q,n,a),('abc',p,q,n,{'flag':True}),('abc',p,q,{'p':None,'flag':False},a),('abc',p,q,{'p':.01,'flag':True},a),('abc',p,q|{'recall':(0,0)},n,a),('abc',{'risk_recall_feasible':False},q,n,a)]:
            self.assertEqual(f.inherit(old,ident,policy,now,neural,risk)[0],[])
    def test_risk_drift(self):
        base={'all':(0,200),'recall':(10,100)}
        now={'all':(10,30),'recall':(10,20)}
        self.assertTrue(f.risk_shift(base,now)['fisher_flag'])
        self.assertFalse(f.risk_shift(None,now)['fisher_available'])
        self.assertFalse(f.risk_shift(base,base)['flag'])
    def test_strict_empirical(self):
        base={'all':(0,1000),'recall':(10,100)}
        self.assertTrue(f.strict_empirical(base|{'recall':(20,100)},base))
        self.assertFalse(f.strict_empirical({'all':(1,1000),'recall':(20,100)},base))
        self.assertFalse(f.strict_empirical(base,base))
    def test_future_suffix_isolation(self):
        ds=[day(str(i)) for i in range(3)];d=ds[2];x=d.x.copy();x[36:]+=50
        with contextlib.redirect_stdout(io.StringIO()):
            a=f.run_person(ds,'p');b=f.run_person([*ds[:2],r.Data(x,d.category,d.trial,d.offsets,d.key)],'p')
        for name in f.METHODS:
            p=a['dates'][0]['methods'][name];q=b['dates'][0]['methods'][name]
            for k in ['policy','fingerprint','update','audit','audit_bounds','gate','risk_shift','inherit_reason']:self.assertEqual(p[k],q[k])
    def test_metadata_selection(self):
        rows=[{'subject':p,'date':str(i),'counts':{'0':25,'2':25,'3':25},'names':['a']} for p,ns in [('sub-05',3),('sub-10',4),('sub-11',4)] for i in range(3,3+ns)]
        self.assertEqual(select(rows),[('sub-03',['3','4','6']),('sub-10',['3','4','5','6'])])
if __name__=='__main__':unittest.main()
