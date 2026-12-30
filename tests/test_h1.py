"""Data-lock and scoring contract tests plus an optional local real-data integration check."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from neuroimplant.falcon_reference import verify, digest
from neuroimplant.h1_baseline import group_of, score_days, upstream_cpu
from neuroimplant.h1_prepare import assign_day
from sklearn.metrics import r2_score

class H1Tests(unittest.TestCase):
    def test_assignment_chronology(self):
        self.assertEqual([assign_day(f"S{i}") for i in range(13)],
                         ["train"]*6+["validation"]*4+["test"]*3)
        with self.assertRaises(ValueError): assign_day("S13")
        with self.assertRaises(ValueError): assign_day("X1")

    def test_public_file_split(self):
        self.assertEqual(group_of("sub-HumanPitt-held-in-calib/a.nwb"),"held_in_calib")
        self.assertEqual(group_of("sub-HumanPitt-held-in-minival/a.nwb"),"held_in_minival")
        self.assertEqual(group_of("sub-HumanPitt-held-out-calib/a.nwb"),"held_out_calib")
        with self.assertRaises(ValueError): group_of("hidden/a.nwb")

    def test_locked_hash_rejects_change(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); (root/"raw").mkdir(); f=root/"raw/a"; f.write_bytes(b"123")
            lock={"assets":[{"path":"a","size":3,"sha256":digest(f)}],"reference_files":[]}
            verify(root,lock)
            f.write_bytes(b"abc")
            with self.assertRaises(ValueError): verify(root,lock)

    def test_equal_day_weight_and_mask(self):
        # Day 0 has two file segments, day 1 has one. Equal weighting is by day, not file.
        y=np.array([[1.],[2.],[3.],[4.]])
        rows=[("S0_set_1",y,np.ones(4,bool),y),
              ("S0_set_2",y,np.ones(4,bool),y),
              ("S1_set_1",y,np.array([1,1,1,0],bool),np.ones_like(y)*2)]
        def metric(pred,tgt,mask,lens):
            p=pred[mask]
            off=0; real=0; scores=[]
            for d, lengths in sorted(lens.items()):
                n=sum(lengths); m=int(mask[off:off+n].sum())
                scores.append(r2_score(tgt[real:real+m],p[real:real+m],multioutput="variance_weighted"))
                off+=n; real+=m
            return {"R2 Mean":np.mean(scores),"R2 Std.":np.std(scores)}
        r=score_days(rows,metric)
        self.assertEqual(r["mean_r2"],.5)
        self.assertEqual(r["eligible_bins"],11)
        self.assertEqual(r["days"]["S0"]["files"],2)

    @unittest.skipUnless(Path("data/h1-v020/prepared/manifest.json").is_file(),"public NWB files not downloaded")
    def test_real_manifest_and_reference(self):
        from neuroimplant.data import load_manifest
        root=Path("data/h1-v020")
        lock=json.loads(Path("benchmarks/h1-v020-lock.json").read_text())
        verify(root,lock)
        meta,splits=load_manifest(root/"prepared/manifest.json")
        self.assertEqual(meta["kind"],"human")
        self.assertEqual([len(splits[k]) for k in ("train","validation","test")],[6,4,3])
        self.assertEqual({s.x.shape[1] for ss in splits.values() for s in ss},{176})
        self.assertEqual({s.y.shape[1] for ss in splits.values() for s in ss},{7})
        cfg,load,*_=upstream_cpu(root)
        item=next(a for a in lock["assets"] if "held-in-calib" in a["path"])
        x,y,c,m=load(root/"raw"/item["path"],dataset=cfg.task)
        self.assertEqual(x.shape[1],176)
        self.assertEqual(y.shape[1],7)
        self.assertTrue(np.isfinite(y[m]).all())
        # Schema/checksum verification only; never score reserved data.
        r=json.loads(Path("results/h1-v020-baseline.json").read_text())
        self.assertEqual(r["reserved_days"],["S10","S11","S12"])
        self.assertEqual(set(r["exploratory_new_day_calibration"]["days"]),{"S6","S7","S8","S9"})
        self.assertLess(r["streaming_parity"]["maximum_absolute_difference"],1e-10)
