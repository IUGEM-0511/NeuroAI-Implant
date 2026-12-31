import unittest
import numpy as np
from neuroimplant import baseline_recovery as br,drift_labels as d,onset_quality as o,recovery_cohort as rc

class BaselineRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.x=np.ones((1000,10));self.x[500:]*=4
        self.g=np.zeros(1000)
    def test_scale_candidate(self):
        self.assertAlmostEqual(br.candidate_factor(np.ones((40,10))*4,np.ones(10)),4)
        x=np.ones((40,10));x[:,:3]*=4
        self.assertIsNone(br.candidate_factor(x,np.ones(10)))
        x=np.ones((40,10));x[20:]*=4
        self.assertIsNone(br.candidate_factor(x,np.ones(10)))
    def test_invalid_or_out_of_range_factor(self):
        for x in (np.zeros((40,10)),np.full((40,10),np.nan),np.ones((40,10))*10,np.ones((39,10))):
            self.assertIsNone(br.candidate_factor(x,np.ones(10)))
    def test_quiet_rebase_and_cooldown(self):
        z,b,a,g,s,blocked,u,rebase,fac=br.recover_reference(self.x,self.g,160,1.5)
        self.assertEqual(len(fac),1)
        i,f=fac[0];self.assertGreaterEqual(i,520);self.assertAlmostEqual(f,4)
        self.assertEqual(b[i],1);self.assertEqual(b[i+1],4)
        self.assertTrue(blocked[i:i+11].all())
        self.assertFalse((u&blocked).any())
        self.assertFalse((u&(a|g|s)).any())
    def test_missing_sensor_matches_guard(self):
        a=br.recover_reference(self.x,np.full(1000,np.nan),160,1.5)
        b=d.protected_reference(np.max(self.x,axis=1),160,1.5)
        for i in range(7):np.testing.assert_array_equal(a[i],b[i])
        self.assertFalse(a[7].any())
    def test_active_glove_does_not_authorize(self):
        self.assertFalse(br.recover_reference(self.x,np.ones(1000),160,1.5)[7].any())
    def test_future_inputs_cannot_change_prior_reference(self):
        x=self.x.copy();x[560:]*=2;g=self.g.copy();g[560:]=np.nan
        a=br.recover_reference(self.x,self.g,160,1.5)
        b=br.recover_reference(x,g,160,1.5)
        for i in (1,2,3,4,7):np.testing.assert_array_equal(a[i][:561],b[i][:561])
    def test_telemetry_rejects_common_tonic_ambiguity(self):
        cond=br.recover_reference(self.x,self.g,160,1.5)
        rejected=br.recover_reference(self.x,self.g,160,1.5,np.ones(1000))
        confirmed=br.recover_reference(self.x,self.g,160,1.5,self.x[:,0])
        self.assertTrue(cond[7].any());self.assertFalse(rejected[7].any());self.assertTrue(confirmed[7].any())
    def test_invalid_telemetry_never_authorizes(self):
        a=br.recover_reference(self.x,self.g,160,1.5,np.full(1000,np.nan))
        self.assertFalse(a[7].any())
    def test_step_recovery_not_perfect(self):
        s=br.synthetic()
        self.assertEqual(s['clean']['conditional']['matches']['matched'],4)
        self.assertGreater(s['step']['conditional']['matches']['matched'],s['step']['guarded']['matches']['matched'])
        self.assertGreater(s['step']['conditional']['unmatched_proposals'],0)
        self.assertGreater(s['global_tonic']['conditional']['rebases_during_tonic'],0)
        self.assertEqual(s['global_tonic']['telemetry']['rebases_during_tonic'],0)
        self.assertGreaterEqual(s['step_missing_glove']['conditional']['first_rebase_after_25_s'],22)
    def test_unchanged_gate_and_family_alpha(self):
        self.assertEqual(o.MIN_COVERAGE,.6)
        self.assertEqual(o.MIN_TARGETS,(5,2,2,2,2))
        self.assertAlmostEqual(rc.ALPHA,.05/120)

if __name__=='__main__':unittest.main()
