import unittest,tempfile
from pathlib import Path
import numpy as np
from neuroimplant import drift_labels as d,multimodal_labels as u,redundant_motion as m,onset_quality as o,risk as r
class DriftLabelTests(unittest.TestCase):
    def test_past_reference_has_no_lookahead(self):
        q=1+.03*np.sin(np.arange(700)*.1);z=q.copy();z[500:]*=4
        a=d.protected_reference(q,160,1.5);b=d.protected_reference(z,160,1.5)
        np.testing.assert_array_equal(a[1][:501],b[1][:501])
        for k in (2,3,4):np.testing.assert_array_equal(a[k][:501],b[k][:501])
        self.assertTrue(np.isnan(a[1][:170]).all())
    def test_guard_freezes_during_activity(self):
        q=np.ones(700);q[350:370]=6
        z,base,a,g,s,blocked,updates=d.protected_reference(q,160,1.5)
        self.assertFalse(updates[350:370].any())
        self.assertEqual(base[350],base[370])
        self.assertFalse((updates&blocked).any())
        self.assertFalse((updates&(a|g|s)).any())
    def test_constant_gain_invariance(self):
        q=1+.03*np.sin(np.arange(700)*.1);q[350:370]*=6
        a=d.guarded(q,*o.VARIANTS[0])[0];b=d.guarded(q*4,*o.VARIANTS[0])[0]
        for x,y in zip(a,b):np.testing.assert_array_equal(x,y)
    def test_step_alarm_is_not_instantaneous(self):
        q=np.ones(1000);q[500:]*=4
        res=d.protected_reference(q,160,1.5);aa=res[2]
        self.assertFalse(aa[500]);self.assertTrue(aa[501:540].any())
    def test_synthetic_burst_vs_gain(self):
        s=d.synthetic();self.assertEqual(s['none']['onset_matches_ms_250']['matched'],3)
        self.assertEqual(s['ramp']['onset_matches_ms_250']['matched'],3)
        self.assertLess(s['step']['onset_matches_ms_250']['matched'],3)
    def test_mutual_nearest_unique_and_signed(self):
        self.assertEqual(u.mutual_delays([100,500],[150,600],100),[-50,-100])
        self.assertEqual(u.mutual_delays([100],[50,150],100),[])
        self.assertEqual(u.mutual_delays([0,100],[50],100),[])
    def test_multimodal_bins_separate_channels(self):
        x=np.tile(np.arange(1.,5.),(10,1))
        np.testing.assert_array_equal(u.envelope_bins(x,np.ones(4)),[3.,3.])
        v=np.arange(10.)[:,None]*np.array([[.01,.02,.03,.04]])
        np.testing.assert_allclose(u.glove_bins(v,np.ones(4)),[3.,3.])
    def test_bdf_signed_record_major(self):
        labels=['a','b','c'];n=len(labels);hdr=bytearray(b' '*256)
        hdr[:8]=b'\xffBIOSEMI'
        for a,b,val in [(184,192,256+256*n),(236,244,1),(244,252,1),(252,256,n)]:hdr[a:b]=str(val).encode().ljust(b-a)
        sec=b''
        for width,vals in [(16,labels),(80,['']*n),(8,['n/a']*n),(8,['-8388608']*n),(8,['8388607']*n),(8,['-8388608']*n),(8,['8388607']*n),(80,['']*n),(8,['100']*n),(32,['']*n)]:
            sec+=b''.join(v.encode().ljust(width) for v in vals)
        x=np.stack([np.arange(100)-50,np.arange(100)+100,-np.arange(100)],axis=1)
        dig=b''.join((int(v)&0xffffff).to_bytes(3,'little') for v in x.T.ravel())
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.bdf';p.write_bytes(hdr+sec+dig)
            y,names,fs=u.bdf_read(p)
            self.assertEqual(names,labels);self.assertEqual(fs,100);np.testing.assert_array_equal(y,x)
    def test_group_speed_outlier_and_gap(self):
        t=np.arange(0.,1.,.01)
        common=np.c_[100*t,np.zeros((len(t),2))]
        xy=np.stack([common,common,10*common],axis=1)
        v=m.group_bins(t,xy,0,1000);np.testing.assert_allclose(v[np.isfinite(v)],100)
        keep=(t<.2)|(t>.8);z=m.group_bins(t[keep],xy[keep],0,1000)
        self.assertTrue(np.isnan(z[5:15]).all())
    def test_merge_recovery_conflict_and_prior_active(self):
        row=lambda c,x=None:{'deadline':400,'category':c,'interval':x}
        unknown=row(o.UNKNOWN);target=row(r.LEFT,(600,650));quiet=row(r.REST)
        ds=[(np.array([],int),np.zeros(30,int),np.ones(30,bool))]*3
        z,s=m.merge([unknown],[target],[target],ds);self.assertEqual(z,[target]);self.assertEqual(s['recovered_targets'],1)
        z,s=m.merge([quiet],[target],[target],ds);self.assertEqual(z,[unknown]);self.assertEqual(s['demoted'],1)
        ac=[(np.array([],int),np.ones(30,int),np.zeros(30,bool))]*3
        z,s=m.merge([unknown],[target],[target],ac);self.assertEqual(z,[unknown])
    def test_uncertainty_interval_not_relaxed(self):
        self.assertEqual(m.union_interval((600,650),(650,750)),(600,750))
        self.assertIsNone(m.union_interval((550,600),(650,750)))
    def test_recovery_not_mistaken_for_unknown_agreement(self):
        a=[{'deadline':400,'category':o.UNKNOWN,'interval':None}]
        q=d.compare(a,a,[],[]);self.assertEqual(q['identical'],1);self.assertEqual(q['identical_known'],0)
if __name__=='__main__':unittest.main()
