import unittest
import numpy as np
from neuroimplant import force_drift as fd,invasive_force as iv,force_diagnostic as dg,onset_quality as o,motion_alignment as m,risk as r

class ForceDriftTests(unittest.TestCase):
    def setUp(self):
        self.x=np.ones((1000,12));self.x[500:,:3]*=4
        self.f=np.zeros(1000);self.g=np.zeros(1000)
    def test_focal_warning(self):
        w=fd.channel_warnings(self.x)
        self.assertFalse(w[:501].any());self.assertTrue(w[:,0:3].any());self.assertFalse(w[:,3:].any())
    def test_recovery_past_only(self):
        z,b,ivl,u,reb=fd.channel_reference(self.x,self.f,self.g,160,1.5)
        self.assertEqual(reb[:,3:].sum(),0);self.assertEqual(reb.sum(),3)
        self.assertTrue(np.isfinite(z[500:]).all());self.assertTrue(np.allclose(b[-1,:3],4))
    def test_tonic_no_rebase(self):
        f=np.ones(1000);a=fd.channel_reference(self.x,f,self.g,160,1.5)
        self.assertFalse(a[4].any());self.assertFalse(a[3].any())
    def test_missing_force_no_rebase(self):
        self.assertFalse(fd.channel_reference(self.x,np.full(1000,np.nan),self.g,160,1.5)[4].any())
    def test_missing_motion_no_rebase(self):
        self.assertFalse(fd.channel_reference(self.x,self.f,np.full(1000,np.nan),160,1.5)[4].any())
    def test_reference_causality(self):
        a=fd.channel_reference(self.x,self.f,self.g,160,1.5)
        x=self.x.copy();x[600:]*=3;f=self.f.copy();f[600:]=1
        b=fd.channel_reference(x,f,self.g,160,1.5)
        for i in (1,3,4):np.testing.assert_array_equal(a[i][:601],b[i][:601])
    def test_hold_rejects_uncorroborated_gain(self):
        q=np.ones(100);q[20:30]=4
        det=m.detect_speed(q,1.5,3)
        self.assertEqual(det[0].tolist(),[1000])
        a,d=fd.hold_onsets(det,np.zeros(100),np.zeros(100))
        self.assertEqual(len(a[0]),0);self.assertEqual(d['rejected'],1)
        self.assertTrue(np.all(a[1][20:30]==-1))
    def test_hold_accepts_delayed_sensor_confirmation(self):
        q=np.ones(100);q[20:30]=4;f=np.zeros(100);f[24:26]=1
        a,d=fd.hold_onsets(m.detect_speed(q,1.5,3),f,np.zeros(100))
        self.assertEqual(a[0].tolist(),[1000]);self.assertEqual(d['hold_ms'],300);self.assertEqual(d['force_only'],1)
    def test_hold_cannot_cross_split(self):
        q=np.ones(50);q[46:]=4;f=np.ones(50)
        a,d=fd.hold_onsets(m.detect_speed(q,1.5,3),f,f)
        self.assertEqual(len(a[0]),0);self.assertEqual(d['rejected'],1)
    def test_synthetic_step_and_focal_step(self):
        s=fd.synthetic()
        for k in ('step','focal_step'):
            self.assertEqual(s[k]['channel_force']['matches']['matched'],4)
            self.assertEqual(s[k]['channel_force']['unmatched'],0)
        for k in ('global_tonic','focal_tonic','step_plus_focal_tonic'):
            self.assertEqual(s[k]['channel_force']['diagnostics']['rebases_during_tonic_channel_bins'],0)
        self.assertGreater(s['focal_tonic']['channel_force']['unmatched'],0)
    def test_force_ranges_constant(self):
        x=np.c_[np.zeros(100),np.arange(100.)]
        a,b,v=fd.ranges(x,40);self.assertEqual(v.tolist(),[False,True])
        self.assertTrue(np.isnan(fd.force_level(x,a,b,np.array([False,False]))).all())
    def test_joint_target_containment(self):
        a=[{'deadline':400,'category':r.LEFT,'interval':(600,650)}]
        b=[{'deadline':400,'category':r.LEFT,'interval':(650,700)}]
        self.assertEqual(iv.combine(a,b)[0]['interval'],(600,700))
        b[0]['interval']=(550,750);self.assertEqual(iv.combine(a,b)[0]['category'],o.UNKNOWN)
    def test_joint_disagreement_abstains(self):
        a=[{'deadline':400,'category':r.REST,'interval':None}]
        b=[{'deadline':400,'category':r.OTHER,'interval':None}]
        self.assertEqual(iv.combine(a,b)[0]['category'],o.UNKNOWN)
    def test_force_runs(self):
        self.assertEqual(dg.run_lengths([False,True,True,False,True]).tolist(),[2,1])
    def test_gate_unchanged(self):
        self.assertEqual(o.MIN_COVERAGE,.6);self.assertEqual(o.MIN_TARGETS,(5,2,2,2,2))
        self.assertAlmostEqual(iv.ALPHA,.05/36)

if __name__=='__main__':unittest.main()
