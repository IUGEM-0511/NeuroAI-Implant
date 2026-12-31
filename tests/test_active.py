import contextlib,io,unittest
import numpy as np
from neuroimplant import active as a,risk as r,fewshot as f
from neuroimplant.active_prepare import select

def day(key='d',n=72):
    cat=np.resize([0,2,3],n);x=np.column_stack([1.+cat,2.+(cat==0)])
    return r.Data(x,cat,np.arange(n),tuple(range(n+1)),key)

class ActiveTests(unittest.TestCase):
    def test_oracle_budget_unique_and_coverage(self):
        keys=[0,2,3];aff=np.eye(3)[[0,0,0,2,1,1]];y=[0,0,0,3,2,2];calls=[]
        def oracle(i):
            calls.append(i);return [y[i]]
        ids=a.query_active(keys,aff,np.zeros(6),3,oracle)
        self.assertEqual(ids,[0,3,4]);self.assertEqual(ids,calls)
        self.assertEqual(len(set(ids)),3)
        self.assertEqual(len({y[i] for i in ids}),3)
    def test_hard_negative_priority(self):
        ids=a.query_active([0,3],np.full((3,2),.5),np.array([0.,.8,.1]),1,lambda i:[0])
        self.assertEqual(ids,[1])
    def test_unqueried_labels_not_used(self):
        d=day();m=r.fit(d);z=np.zeros(3);src=a.source_centers(m,1.,d,z)
        pool=r.subset(d,0,14);i,x=a.choose(m,1.,pool,z,src,7,True)
        cat=pool.category.copy();cat[[k for k in range(14) if k not in i]]=1
        p=r.Data(pool.x,cat,pool.trial,pool.offsets,pool.key)
        j,y=a.choose(m,1.,p,z,src,7,True)
        self.assertEqual(i,j);np.testing.assert_array_equal(x.category,y.category)
        fixed,_=a.choose(m,1.,p,z,src,7,False);self.assertEqual(fixed,list(range(7)))
    def test_negative_only_update_and_frozen_target(self):
        d=day();m=r.fit(d);z=np.zeros(3);src=a.source_centers(m,1.,d,z)
        x=r.Data(np.array([[5.,5.],[5.,6.]]),np.array([0,0]),np.arange(2),(0,1,2),'local')
        upd,info=a.update_centers(m,1.,x,z,src)
        self.assertEqual(info['updated_classes'],[0]);self.assertEqual(info['target_phases'],0)
        np.testing.assert_array_equal(src[3],upd[3]);self.assertFalse(np.array_equal(src[0],upd[0]))
        one,_=a.update_centers(m,1.,r.subset(x,0,1),z,src)
        np.testing.assert_array_equal(one[0],src[0])
        unseen=r.Data(x.x,np.array([1,1]),x.trial,x.offsets,'local')
        miss,info=a.update_centers(m,1.,unseen,z,src);self.assertNotIn(1,miss);self.assertEqual(info['updated_classes'],[])
    def test_global_correction_cap(self):
        src={0:np.array([0.]),3:np.array([1.])};upd={0:np.array([10.]),3:src[3]}
        x=np.linspace(-5,5,100)[:,None]
        self.assertLessEqual(np.abs(a.correction(x,src,upd)-a.margin(x,src)).max(),.5+1e-12)
    def test_guard(self):
        base={'all':(0,1000),'negative':(0,900),'state_0':(0,100),'recall':(20,100)}
        q=base|{'recall':(30,100)};p={'risk_recall_feasible':True}
        self.assertTrue(a.trusted(p,q,base,[0],{'recall':2,'state_0':1}))
        self.assertFalse(a.trusted(p,q,base,[],{'recall':2,'state_0':1}))
        self.assertFalse(a.trusted(p,q,base,[0],{'recall':2,'state_0':0}))
        self.assertFalse(a.trusted(p,q|{'all':(1,1000)},base,[0],{'recall':2,'state_0':1}))
    def test_audit_test_independent_and_missing_endpoint(self):
        ds=[day(str(i)) for i in range(3)];d=ds[2];x=d.x.copy();cat=d.category.copy()
        x[25:]+=100;cat[25:]=0
        with contextlib.redirect_stdout(io.StringIO()):
            u=a.run_person(ds,'p',[1]);v=a.run_person([*ds[:2],r.Data(x,cat,d.trial,d.offsets,d.key)],'p',[1])
        u=u['dates'][0];v=v['dates'][0];self.assertEqual(u['selection'],v['selection'])
        for k in a.METHODS:
            self.assertEqual(u['methods'][k]['fingerprint'],v['methods'][k]['fingerprint'])
            self.assertFalse(u['methods'][k]['gate'])
        self.assertEqual(u['methods']['proto']['fingerprint'],u['methods']['active_trusted']['fingerprint'])
    def test_metadata_selection(self):
        rows=[{'subject':s,'date':str(i),'names':['x'],'counts':{'0':24,'2':24,'3':24}} for s in ('a','b','c') for i in (1,2,3)]
        self.assertEqual(select(rows,['a']),[('b',['1','2','3']),('c',['1','2','3'])])
if __name__=='__main__':unittest.main()
