import unittest
import numpy as np
from neuroimplant import temporal as t,risk as r

class TemporalTests(unittest.TestCase):
    def test_common_go_anchor_and_response_metadata(self):
        a=np.zeros((9,10));a[:,0]=np.arange(1,10);a[:,2]=1;a[:,3]=np.tile([0,1,1],3)
        a[:,4:6]=200;a[:,7]=np.tile([600,0,550],3);a[:,8]=np.tile([1,3,4],3);a[:,9]=np.arange(9)*4
        tr=[]
        for i,row in enumerate(a):
            g=1000+8000*i;tr.append(g)
            if row[3]:tr.append(g+500)
        q,info=t.trial_plan(a,tr,8000*10)
        self.assertEqual([v['category'] for v in q[0]],[3,2,5])
        self.assertEqual(q[0][0]['go'],1000);self.assertEqual(q[0][1]['go'],9000)
        self.assertEqual(q[0][1]['stop_sample'],9400);self.assertEqual(q[0][1]['raw_stop_sample'],9500)
        self.assertIsNone(q[0][1]['button_sample']);self.assertEqual(q[0][2]['button_sample'],18100)
        self.assertEqual(info['v180_boundary_excluded'],0)
        with self.assertRaises(ValueError):t.trial_plan(a,tr[:-1],8000*10)
    def test_future_signal_cannot_change_early_features(self):
        rng=np.random.default_rng(14);x=rng.normal(size=(5000,3))*1e-6
        trial={'go':800,'end':4200,'button_sample':2400,'stop_sample':1100}
        a=t.extract(x,trial,[0,2]);z=x.copy();z[1200:]+=20
        b=t.extract(z,trial,[0,2])
        np.testing.assert_array_equal(a['base'],b['base']);np.testing.assert_array_equal(a['relative'][:2],b['relative'][:2])
        self.assertFalse(np.array_equal(a['relative'][2:],b['relative'][2:]))
    def test_metadata_cannot_change_go_locked_features(self):
        rng=np.random.default_rng(15);x=rng.normal(size=(6000,2))*1e-6
        a=t.extract(x,{'go':800,'end':5600,'button_sample':2400,'stop_sample':1100},[0,1])
        b=t.extract(x,{'go':800,'end':5600,'button_sample':None,'stop_sample':None},[0,1])
        for key in ('raw','base','relative'):np.testing.assert_array_equal(a[key],b[key])
    def toy(self):
        rng=np.random.default_rng(16);n=90;y=np.resize([3,2,5],n);raw=rng.normal(size=(n,4,8));base=rng.normal(size=(n,8))
        raw[:,:,0]+=np.where(y==3,2.,0.)[:,None]
        return y,dict(raw=raw,base=base,relative=raw-base[:,None,:],
                      response_pre=raw[:,0],response_post=raw[:,3],stop_relative=raw[:,1]-base)
    def test_primary_does_not_use_later_windows(self):
        y,a=self.toy();fit=np.arange(65)
        p=t.model_scores(a,y,fit)[0][t.PRIMARY];b={k:v.copy() for k,v in a.items()};b['relative'][:,2:]+=100;b['raw'][:,2:]+=100
        np.testing.assert_array_equal(p,t.model_scores(b,y,fit)[0][t.PRIMARY])
    def test_test_labels_cannot_change_audit(self):
        y,a=self.toy();row={'subject':999,'cohort':'test','counts':[],'parts':[]}
        for i in range(3):
            row['parts'].append([{'category':int(k),'rt_ms':600.,'direction':1,'ssd_ms':200.,'raw_stop_sample':400,'stop_sample':400} for k in y[30*i:30*(i+1)]])
        class Cache(dict):
            @property
            def files(self):return list(self)
        aa=t.run_person(row,Cache(a),.001)
        for q in row['parts'][-1][15:]:q['category']=3
        bb=t.run_person(row,Cache(a),.001)
        for k in t.METHODS:
            for f in ('policy','threshold','audit','audit_bounds','gate'):self.assertEqual(aa['methods'][k][f],bb['methods'][k][f])
    def test_match_strata_not_cross_strata(self):
        y=np.array([2,5,2,5]);s=np.array([.9,.8,.4,.5])
        self.assertEqual(t.matched_auc(y,s,[(1,1),(1,1),(1,2),(1,2)],2,5),{'auc':.5,'pairs':2,'strata':2})
        self.assertIsNone(t.matched_auc(y,s,[(1,1),(1,2),(1,1),(1,2)],2,5)['auc'])

if __name__=='__main__':unittest.main()
