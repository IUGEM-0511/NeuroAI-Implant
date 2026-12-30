import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from neuroimplant.data import Session, load_manifest, synthetic
from neuroimplant.models import Ridge
from neuroimplant.metrics import choose_gate, evaluate
from neuroimplant.experiment import mask, run


class CoreTests(unittest.TestCase):
    def test_synthetic_disjoint(self):
        meta, splits = synthetic()
        self.assertEqual(meta["kind"], "synthetic")
        ids = [s.key for ss in splits.values() for s in ss]
        self.assertEqual(len(ids), len(set(ids)))

    def test_mask_nested_and_deterministic(self):
        a = mask(20, .2, 12)
        b = mask(20, .4, 12)
        self.assertEqual(a.sum(), 16)
        self.assertEqual(b.sum(), 12)
        self.assertTrue(np.all(~b | a))
        np.testing.assert_array_equal(a, mask(20, .2, 12))

    def test_missing_channel_invariance(self):
        _, ss = synthetic()
        m = Ridge().fit(ss["train"])
        x = ss["test"][0].x[:10].copy()
        keep = mask(x.shape[1], .4, 7)
        p = m.predict(x, keep)
        x[:, ~keep] = 100000
        np.testing.assert_allclose(p, m.predict(x, keep))

    def test_risk_and_recall_denominators(self):
        y = np.array([[0.], [2.], [2.], [2.]])
        p = np.array([[2.], [2.], [-2.], [0.]])
        a = np.array([True, True, False, True])
        r = evaluate(y, p, a, np.ones(1))
        self.assertEqual(r["bad_per_bin"], .25)
        self.assertEqual(r["bad_per_command"], .5)
        self.assertEqual(r["cue_idle_command_rate"], 1.)
        self.assertAlmostEqual(r["valid_active_recall"], 1/3)

    def test_gate_can_reject_all_and_remain_under_dev_budget(self):
        y = np.zeros((4,1))
        p = np.ones((4,1))
        score = np.arange(4.)
        gate = choose_gate(y,p,score,np.ones(1),0.)
        self.assertEqual(gate, -1.)
        r = evaluate(y,p,score <= gate,np.ones(1))
        self.assertEqual(r["bad_per_bin"], 0.)
        self.assertIsNone(r["bad_per_command"])
        self.assertIsNone(r["valid_active_recall"])

    def test_manifest_no_duplicate_file_or_session(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            m = {"kind":"human","source":"test fixture, not real"}
            for i, split in enumerate(("train","validation","test")):
                raw = path / f"{split}.npz"
                np.savez(raw, x=np.ones((5,2))*i, y=np.ones((5,1)), valid=np.ones(5,bool))
                m[split] = [{"id":split,"file":raw.name,"sha256":hashlib.sha256(raw.read_bytes()).hexdigest()}]
            file = path / "manifest.json"
            file.write_text(json.dumps(m))
            _, ss = load_manifest(file)
            self.assertEqual(len(ss["test"]),1)
            m["test"] = m["train"]
            file.write_text(json.dumps(m))
            with self.assertRaises(ValueError):
                load_manifest(file)

    def test_manifest_hash_check(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            raw = path / "a.npz"
            np.savez(raw, x=np.ones((5,2)), y=np.ones((5,1)), valid=np.ones(5,bool))
            file = path/"manifest.json"
            file.write_text(json.dumps({"kind":"synthetic","source":"fixture",
                "train":[{"id":"a","file":raw.name,"sha256":"wrong"}]}))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                load_manifest(file)

    def test_invalid_session(self):
        with self.assertRaises(ValueError):
            Session("bad", np.ones((5,2)), np.ones((4,1)), np.ones(5,bool))

    def test_pipeline_determinism_and_no_test_label_threshold_leak(self):
        m, ss = synthetic(4)
        a = run(m, ss, 4)
        b = run(m, ss, 4)
        self.assertEqual(a,b)
        mutated = dict(ss)
        mutated["test"] = [Session(s.key,s.x,s.y*100,s.valid) for s in ss["test"]]
        c = run(m,mutated,4)
        for ra, rc in zip(a["results"],c["results"]):
            self.assertEqual(ra["gate_threshold"],rc["gate_threshold"])
            self.assertEqual(ra["development_bad_per_bin_budget"],rc["development_bad_per_bin_budget"])
        self.assertEqual(a["data"]["kind"],"synthetic")
        json.dumps(a,allow_nan=False)

if __name__ == "__main__":
    unittest.main()
