import unittest,tempfile
from pathlib import Path
import numpy as np
from neuroimplant.background_drift import (fit_reference,adapt_step,apply_stream,apply_contiguous,transition,force_proxy,peripheral_state,force_update,pair_state,bdf_selected)
class BackgroundDriftTests(unittest.TestCase):
    def anchor(self):
        return {'median':np.ones(2),'q75':np.full(2,1.2),'q95':np.full(2,1.5),'high':np.full(2,2.)}
    def test_upward_requires_independent_support(self):
        a=self.anchor();v=np.full((20,5,2),1.10);g=np.ones(20,bool)
        s,x=adapt_step(a,np.ones(2),v,g);np.testing.assert_array_equal(s,[1,1])
        s,x=adapt_step(a,np.ones(2),v,g,True);np.testing.assert_allclose(s,[1.05,1.05])
        s,x=adapt_step(a,np.ones(2),v,np.zeros(20,bool),True);np.testing.assert_array_equal(s,[1,1])
    def test_excursions_and_high_activity_freeze(self):
        a=self.anchor()
        for x in (.5,1.5,4):
            sc,status=adapt_step(a,np.ones(2),np.full((20,5,2),x),np.ones(20,bool),True)
            np.testing.assert_array_equal(sc,[1,1]);self.assertIn('excursion',status[0])
    def test_downward_but_never_overshoot(self):
        a=self.anchor();scale=np.ones(2)
        for _ in range(20):scale,_=adapt_step(a,scale,np.full((20,5,2),.8),np.ones(20,bool))
        np.testing.assert_allclose(scale,[.8,.8])
    def test_future_causality(self):
        a=self.anchor();x=np.full((40,5,2),.85);y=x.copy();y[20:]=4
        r,s,_=apply_stream(x,a,np.ones(2));rr,ss,_=apply_stream(y,a,np.ones(2))
        self.assertEqual(r[:20],rr[:20]);self.assertEqual(r[20]['scale'],rr[20]['scale'])
        self.assertEqual(r[0]['scale'],[1,1]);self.assertEqual(r[20]['scale'],[.95,.95])
    def test_boundary_break(self):
        a=self.anchor();x=np.full((20,5,2),.85);ix=np.r_[np.arange(10)*1024,np.arange(11,21)*1024]
        rows,s,st=apply_contiguous(x,ix,a,np.ones(2),np.ones(20,bool),True)
        np.testing.assert_array_equal(s,[1,1]);self.assertEqual(len(rows),20);self.assertEqual(st,{})
    def test_missing_calibration_and_force(self):
        self.assertIsNone(fit_reference(np.full((10,5,2),np.nan)))
        self.assertIsNone(fit_reference(np.ones((20,5,2)),np.zeros(20,bool)))
        self.assertEqual(force_proxy(np.full(5,.1)),'quiet');self.assertEqual(force_proxy(np.ones(5)),'weak')
        self.assertEqual(force_proxy(np.full(5,3.)),'stronger');self.assertEqual(force_proxy(np.array([0.,3.,0.,3.,0.])),'unknown')
        self.assertEqual(peripheral_state(['quiet','unknown']),'unknown')
    def test_transition_and_waveform(self):
        self.assertEqual(transition('quiet','burst'),'new_evidence')
        self.assertEqual(transition('low_sustained','high_sustained'),'ongoing')
        self.assertEqual(transition('unknown','high_sustained'),'uncertain')
        rng=np.random.default_rng(17);x=rng.normal(size=150);y=rng.normal(size=150)
        self.assertEqual(pair_state(['high_sustained']*2,np.c_[x,-2*x]),'common_waveform')
        self.assertEqual(pair_state(['high_sustained']*2,np.c_[x,y]),'bilateral_unresolved')
    def test_force_gate(self):
        r={k:{'scale':100,'baseline':0.,'q95':2.,'q99':3.} for k in ('raw','log')}
        rows=[{'raw':[4.]*5,'log':[4.]*5} for _ in range(4)]
        out,st=force_update(r,r,rows);self.assertEqual(st,'updated');self.assertEqual(out['raw']['baseline'],1.)
        out,st=force_update(r,r,rows[:3]);self.assertEqual(out,r);self.assertEqual(st,'insufficient')
        out,st=force_update(r,r,[{'raw':[40]*5,'log':[40]*5}]*4);self.assertEqual(out,r);self.assertEqual(st,'excursion')
    def test_bdf_signed_conversion(self):
        n=256;names=[f'EMG{i+1}' for i in range(n)]
        def pad(x,w):return str(x).encode('ascii').ljust(w,b' ')
        def field(v,w):return b''.join(pad(x,w) for x in v)
        h=b'\xffBIOSEMI'+b' '*160+pad('01.01.00',8)+pad('00.00.00',8)+pad(256*(n+1),8)+b' '*44+pad(1,8)+pad(1,8)+pad(n,4)
        self.assertEqual(len(h),256)
        h+=field(names,16)+field(['']*n,80)+field(['uV']*n,8)+field([-100]*n,8)+field([100]*n,8)+field([-100]*n,8)+field([100]*n,8)+field(['']*n,80)+field([2048]*n,8)+field(['']*n,32)
        # Every channel encoded -10, +20 alternately.
        raw=np.tile(np.array([246,255,255,20,0,0],dtype=np.uint8),2048*n//2).tobytes()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.bdf';p.write_bytes(h+raw);a=bdf_selected(p,names)
            self.assertEqual(a.shape,(2048,32));np.testing.assert_allclose(a[:2,0],[-10,20])
            b=np.frombuffer(raw,dtype=np.uint8).reshape(n,2048,3).copy();b[:,-2:]=[0,0,128]
            p.write_bytes(h+b.tobytes());a=bdf_selected(p,names);self.assertEqual(a.shape,(2046,32))
            b[0,1]=[0,0,128];p.write_bytes(h+b.tobytes())
            with self.assertRaises(AssertionError):bdf_selected(p,names)
if __name__=='__main__':unittest.main()
