import contextlib,io,unittest
import numpy as np
from neuroimplant import discriminant as v,diesburg_prepare as dp,active as a,conditional as old,support as s,risk as r,fewshot as f
from test_active import day

class DiscriminantTests(unittest.TestCase):
    def test_rare_class_shrinkage_and_equal_rank(self):
        rows={r.LEFT:np.array([[4.,0.,1.],[5.,0.,1.],[6.,0.,0.]]),r.OTHER:np.array([[0.,0.,1.],[0.,1.,0.]]),dp.FAILED:np.array([[0.,5.,0.]])}
        W,cent,info=v.metric_fit(rows,'multi')
        self.assertEqual(info['rank'],2)
        self.assertAlmostEqual(info['shrink_weight'][dp.FAILED],.2)
        self.assertEqual(info['source_counts'][dp.FAILED],1)
        raw,cent0,_=v.metric_fit(rows,'raw')
        np.testing.assert_allclose(cent0[dp.FAILED],.2*rows[dp.FAILED][0]+.8*np.concatenate([rows[r.OTHER],rows[dp.FAILED]]).mean(0))
        np.testing.assert_allclose(cent[dp.FAILED],cent0[dp.FAILED]@W)
        np.testing.assert_array_equal(W,v.metric_fit(rows,'multi')[0])
        self.assertEqual(v.metric_fit(rows,'pca',rank=info['rank'])[0].shape[1],2)
        self.assertEqual(v.metric_fit(rows,'binary')[0].shape[1],1)
        self.assertEqual(v.metric_fit(rows,'multi',False)[2]['shrink_weight'][dp.FAILED],1.)
    def test_missing_class_not_created(self):
        rows={r.LEFT:np.array([[0.,1.],[0.,2.]]),r.OTHER:np.array([[4.,0.],[5.,0.]]),dp.FAILED:np.empty((0,2))}
        _,cent,info=v.metric_fit(rows,'multi')
        self.assertNotIn(dp.FAILED,cent)
        self.assertNotIn(dp.FAILED,info['source_counts'])
    def test_pairwise_phase_scores(self):
        cat=np.array([3,3,2,2,5,5]);x=np.array([[0.,0.],[.1,0.],[4.,0.],[4.1,0.],[0.,4.],[0.,4.1]])
        d=r.Data(x,cat,np.arange(6)//2,(0,2,4,6),'synthetic')
        cent={k:x[cat==k].mean(0) for k in (3,2,5)}
        auc=v.pair_auc(x,d,cent,[2,5])
        self.assertEqual(auc,{'all_background':1.,'target_vs_2':1.,'target_vs_5':1.,'background_2_vs_5':1.})
    def test_verification_does_not_fit_centers(self):
        d=day('s',n=120);keys=[3,0,2];z=s.source_fit(d,keys,'balanced50')
        fit=a.selected_data(d,sorted(set(range(len(d.offsets)-1))-set(z['audit']['reserve_indices'])))
        met=v.construct(z,fit,keys,'multi')
        pool=r.subset(d,0,16);x=pool.x.copy();x[pool.offsets[8]:]+=10.
        change=r.Data(x,pool.category,pool.trial,pool.offsets,pool.key)
        first=v.adapt(z,met,pool,keys,16);second=v.adapt(z,met,change,keys,16)
        for k in first[0]:np.testing.assert_array_equal(first[0][k],second[0][k])
        self.assertEqual(first[2],second[2]);self.assertEqual(first[3],{'budget':16,'fit':8,'verify':8})
    def test_suffix_invariance_including_missing_class(self):
        ds=[day(str(i),n=120) for i in range(3)];d=ds[-1];*_,test=f.partition(d)
        n=len(d.x)-len(test.x);x=d.x.copy();cat=d.category.copy();x[n:]+=80;cat[n:]=0
        change=r.Data(x,cat,d.trial,d.offsets,d.key)
        with contextlib.redirect_stdout(io.StringIO()):
            aa=v.run_person(ds,'p',[1]);bb=v.run_person([*ds[:2],change],'p',[1])
        for k in v.METHODS:
            q=aa['dates'][0]['methods'][k];qq=bb['dates'][0]['methods'][k]
            self.assertEqual(q['fingerprint'],qq['fingerprint'])
            self.assertEqual(q['gate'],qq['gate'])
            self.assertFalse(q['gate'])
    def test_ttl_codes_and_corrected_ssd(self):
        n=9;trial=np.zeros((n,10));trial[:,0]=np.arange(1,n+1);trial[:,2]=1
        trial[:,3]=np.tile([0,1,1],3);trial[:,4:6]=200
        trial[:,7]=np.tile([500,0,400],3);trial[:,8]=np.tile([1,3,4],3);trial[:,9]=np.arange(n)*4.
        triggers=[]
        for i in range(n):
            g=100+8000*i;triggers.append(g)
            if trial[i,3]:triggers.append(g+600)
        parts,info=dp.align(trial,triggers,8000*n)
        self.assertEqual(info['counts'],[{3:1,2:1,5:1}]*3)
        self.assertEqual([q['category'] for q in parts[0]],[3,2,5])
        self.assertEqual(parts[0][1]['first_sample'],8500)
        self.assertAlmostEqual(info['stop_marker_ssd_max_abs_sec'],.1)
        with self.assertRaises(ValueError): dp.align(trial,triggers[:-1],8000*n)
        trial[2,7]=100
        parts,info=dp.align(trial,triggers,8000*n)
        self.assertEqual(info['excluded'],{'ambiguous stop response timing':1})
        y=np.zeros(30);y[4:8]=2;y[17:22]=2
        np.testing.assert_array_equal(dp.pulses(y),[4,18])
        feat=dp.features(np.zeros((dp.WINDOWS*dp.BINS,3)))
        self.assertEqual(feat.shape,(4,18));self.assertTrue(np.isfinite(feat).all())

if __name__=='__main__':unittest.main()
