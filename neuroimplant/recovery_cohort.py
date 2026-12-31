"""Frozen expansion of v2.1 invasive label study; no independent EMG in this cohort."""
import argparse,json
from pathlib import Path
from . import redundant_motion as rm,motion_alignment as m
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
ALPHA=.05/(10*2*6)
def run(root,manifest,prior_lock):
    entries=json.loads(manifest.read_text());pres=rm.select(entries,10)
    names=['README.md','LICENSE','dataset_description.json','code/conversion_report.json','task-bubbles_events.json']+[a['path'] for a in entries if any(a['path'].startswith(p) for p in pres)]
    assets=m.verified(root,manifest,names);report=json.loads((root/'raw/code/conversion_report.json').read_text())
    prior=json.loads(prior_lock.read_text());res=[];locks=[]
    for i,pre in enumerate(pres):
        z,l=rm.study(root,pre,report,ALPHA);z['cohort']='reused' if i<6 else 'new'
        if i<6:
            p=next(q for q in prior if q['run']==pre)
            if p!=json.loads(json.dumps(l)):raise ValueError('prior label changed')
            z['v210_lock_identical']=True
        res.append(z);locks.append(l)
    return {'dataset':'nm000479','version':'v1.0.13','risk_alpha':ALPHA,'independent_modalities':False,'manual_truth':False,'assets':assets,
       'manifest_sha256':digest(manifest),'prior_lock_sha256':digest(prior_lock),'runs':res},locks
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--prior-lock',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.root/'manifest-source.json',a.prior_lock);a.lock.write_text(json.dumps(l,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/redundant_motion.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v220-protocol.md']}
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
