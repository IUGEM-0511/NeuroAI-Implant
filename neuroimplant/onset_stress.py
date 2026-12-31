"""Supplemental within-segment gain drift diagnostics; never change labels or train."""
import argparse,json
from pathlib import Path
import numpy as np
from . import onset_quality as o,emg_evidence as old,risk as r
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
def stress(sig):
    result=[]
    for a,b in old.PARTS:
        q=o.local_rms(sig[a:b]);ds=[o.detect_ratio(q,*v) for v in o.VARIANTS];rows,groups,_=o.consensus_slots(b-a,ds)
        n=len(q);gains={'ramp':np.linspace(.5,2.,n),'step':np.where(np.arange(n)<n//2,1.,4.)}
        report={'split':[a,b],'base':o.tally(rows),'base_consensus':len(groups),'stress':{}}
        for name,g in gains.items():
            z=[o.detect_ratio(q*g,*v) for v in o.VARIANTS];rr,gg,_=o.consensus_slots(b-a,z)
            report['stress'][name]={'counts':o.tally(rr),'matching_labels':sum(x['category']==y['category'] for x,y in zip(rows,rr)),
                  'slots':len(rows),'consensus_start_matches':o.paired_counts([x for x,_ in groups],[x for x,_ in gg]),
                  'variant_matches':[o.paired_counts(v[0],w[0]) for v,w in zip(ds,z)]}
        result.append(report)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--source-lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('existing result')
    _,sig,_=o.load_emg(a.root,a.source_lock);q=stress(sig)
    a.output.write_text(json.dumps({'source_lock_sha256':digest(a.source_lock),'seal':{str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/emg_evidence.py',ROOT/'docs/v200-protocol.md']},'results':q},indent=2)+'\n')
if __name__=='__main__':main()
