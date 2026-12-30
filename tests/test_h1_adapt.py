import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scipy.signal import convolve
from neuroimplant.h1_adapt import (Day, Source, filter_segments, ridge, transform, drift, evaluate,
    thresholds, manifest_info, load_split, seal, test, MAX_BINS)

class AdaptTests(unittest.TestCase):
    def test_filter_causality_and_reset(self):
        x=np.arange(30,dtype=float).reshape(-1,1)
        k=np.exp(-np.arange(12)*20/240);k/=k.sum()
        y=filter_segments(x,(0,15,30))
        ref=np.r_[convolve(x[:15,0],k)[:15],convolve(x[15:,0],k)[:15]]
        np.testing.assert_allclose(y[:,0],ref)
        x[20:]+=999
        np.testing.assert_allclose(y[:20],filter_segments(x,(0,15,30))[:20])
        self.assertAlmostEqual(y[15,0],15*k[0])

    def test_prior_ridge_shrinks_to_source(self):
        x=np.arange(20,dtype=float).reshape(-1,1)/10
        y=2*x+1
        w,b=ridge(x,y,1e-8)
        np.testing.assert_allclose(w,[[2]],rtol=1e-6)
        w,b=ridge(x,y,1e9,(np.array([[3.]]),np.array([7.])))
        np.testing.assert_allclose(w,[[3]],atol=1e-6)
        np.testing.assert_allclose(b,[7],atol=1e-6)

    def test_alignment_uses_only_prefix(self):
        rng=np.random.default_rng(12)
        z=rng.normal(size=(100,4))*2+3
        p=z[:20].copy()
        for mode in ("mean","diag","coral","gated_diag"):
            a=transform(z,p,np.eye(4),mode,flagged=True)
            altered=z.copy(); altered[50:]+=200
            b=transform(altered,p,np.eye(4),mode,flagged=True)
            np.testing.assert_allclose(a[:50],b[:50])
        np.testing.assert_allclose(transform(z,p,np.eye(4),"mean")[:20].mean(0),0,atol=1e-12)
        np.testing.assert_array_equal(transform(z,p,np.eye(4),"gated_diag",flagged=False),z)

    def test_drift_score(self):
        rng=np.random.default_rng(42)
        z=rng.normal(size=(200,4))
        self.assertGreater(drift(z+4),drift(z))
        self.assertGreater(drift(z*3),drift(z))

    def test_label_isolation_and_matched_suffix(self):
        rng=np.random.default_rng(1)
        n=MAX_BINS+80
        x=rng.normal(size=(n,4))
        y=x[:,:2].copy()
        src=Source(np.zeros(4),np.ones(4),np.eye(4),np.zeros((4,2)),np.zeros(2))
        v=np.ones(n,bool)
        d=Day("Sx",x,y,v,(0,n))
        changed=y.copy();changed[100:]+=1000
        e=Day("Sx",x,changed,v,(0,n))
        c={"family":"transfer","mode":"diag","lam":.1}
        with patch("neuroimplant.h1_adapt.r2",side_effect=lambda y,p,v: float(p.sum())):
            a=evaluate(d,src,2,c,0)
            b=evaluate(e,src,2,c,0)
        self.assertEqual(a["r2"],b["r2"])
        self.assertEqual(a["scored_bins"],80)
        self.assertEqual(a["labels_used"],100)
        self.assertEqual(evaluate(d,src,0,{"family":"frozen","mode":"frozen"},None)["labels_used"],0)

    def test_unsupervised_label_independence(self):
        rng=np.random.default_rng(2); n=MAX_BINS+80
        x=rng.normal(size=(n,4)); y=rng.normal(size=(n,2))
        v=np.ones(n,bool); other=v.copy(); other[:250]=False
        src=Source(np.zeros(4),np.ones(4),np.eye(4),np.ones((4,2)),np.zeros(2))
        c={"family":"unsupervised","mode":"coral","strength":1.,"shrink":.9}
        with patch("neuroimplant.h1_adapt.r2",side_effect=lambda y,p,v: float(p.sum())):
            a=evaluate(Day("Sx",x,y,v,(0,n)),src,5,c,0)
            b=evaluate(Day("Sx",x,y+999,other,(0,n)),src,5,c,0)
        self.assertEqual(a["r2"],b["r2"])
        self.assertEqual(b["labels_used"],0)

    def test_no_label_fallback(self):
        rng=np.random.default_rng(3); n=MAX_BINS+80
        x=rng.normal(size=(n,4));y=x[:,:2]
        v=np.ones(n,bool);v[:100]=False
        day=Day("Sx",x,y,v,(0,n))
        src=Source(np.zeros(4),np.ones(4),np.eye(4),np.ones((4,2)),np.zeros(2))
        a=evaluate(day,src,2,{"family":"transfer","mode":"diag","lam":.1},0)
        b=evaluate(day,src,0,{"family":"frozen","mode":"frozen"},None)
        self.assertTrue(a["no_label_fallback"])
        self.assertEqual(a["r2"],b["r2"])

    def test_selection_hash_stops_before_loading(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"selection.json";p.write_text("{}")
            with patch("neuroimplant.h1_adapt.load_split") as load:
                with self.assertRaisesRegex(ValueError,"frozen SHA"):
                    test(Path("not-opened"),p,Path(td)/"out.json","invalid")
                load.assert_not_called()

if __name__=="__main__": unittest.main()
