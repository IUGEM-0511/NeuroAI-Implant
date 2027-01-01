"""Prespecified purely synthetic waveform mixing stress test, no human data."""
import json
from pathlib import Path
import numpy as np
from neuroimplant.physiology_evidence import shared_waveform
def run():
    rng=np.random.default_rng(300);out=[]
    for alpha in (0.,.25,.5,1.,2.,4.,8.):
        n=500;hits=0
        for _ in range(n):
            x=rng.normal(size=150);y=rng.normal(size=150);pol=rng.choice([-1,1]);hits+=shared_waveform(np.c_[x,y+pol*alpha*x])
        out.append({'mixing_ratio':alpha,'trials':n,'suspicions':int(hits)})
    # Observational equivalence: same measured waveforms can arise from electrical coupling or
    # actual common drive; the detector sees exactly the same samples, not causal provenance.
    x=rng.normal(size=150);y=rng.normal(size=150);observed=np.c_[x,y+8*x]
    return {'seed':300,'independent_mixing':out,'identical_observations':{'crosstalk_hypothesis':bool(shared_waveform(observed)),'shared_source_hypothesis':bool(shared_waveform(observed.copy()))},'not_human_ground_truth':True}
if __name__=='__main__':
    p=Path('results/v300-synthetic-crosstalk.json');assert not p.exists();p.write_text(json.dumps(run(),indent=2)+'\n')
