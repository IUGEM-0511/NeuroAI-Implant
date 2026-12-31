"""Exploratory force-only description after the pre-specified ACC proxy failed."""
import argparse,json
from pathlib import Path
import numpy as np
from . import force_drift as fd,motion_alignment as m,onset_quality as o,baseline_recovery as br,multimodal_labels as mm
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]

def run_lengths(mask):
    z=np.diff(np.r_[False,np.asarray(mask,bool),False].astype(int))
    return np.flatnonzero(z==-1)-np.flatnonzero(z==1)

def record(root,pre):
    P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'))
    ids=lambda s:[i for i,v in enumerate(ch) if v['name'].startswith(s) and v['status']=='good']
    (ex,fx,ax,av),names,seconds=fd.bdf_bins(P('_emg.bdf'),ids('EMG'),ids('FORCE'),ids('ACC'))
    assert names==[q['name'] for q in ch]
    e=[int(len(ex)*f) for f in (0,.4,.55,.7,.85,1)]
    a,b,v=fd.ranges(fx,e[1]);f=fd.force_level(fx,a,b,v)
    r=np.quantile(ex[:e[1]],.2,axis=0);x=ex[:,r>0]/r[r>0]
    scale=np.quantile(ax[:e[1]],.95,axis=0)-np.quantile(ax[:e[1]],.05,axis=0)
    ga=(np.arange(len(scale))<18)&(scale>1e-12);gb=(np.arange(len(scale))>=18)&(scale>1e-12)
    aa=mm.top3(av[:,ga]/scale[ga]);bb=mm.top3(av[:,gb]/scale[gb])
    parts=[]
    for lo,hi in zip(e,e[1:]):
        force=f[lo:hi];xg=x[lo:hi];nn=len(force)
        ds=[m.detect_speed(force,*q) for q in ((.1,.3),(.15,.4),(.2,.5))]
        rr,ri,_=o.consensus_slots(nn*50,ds)
        em,_=br.detect_method(xg,np.full(nn,np.nan),'rolling');er,ei,_=o.consensus_slots(nn*50,em);cmp,_=mm.comparison(er,rr,ei,ri)
        lengths=run_lengths(force>=.3)
        parts.append({'bins':nn,'force_high_bins':int((force>=.3).sum()),'force_low_bins':int((force<=.1).sum()),'force_high_runs_ge500ms':int((lengths>=10).sum()),
           'accA_variation_quantile_0_10_50_90_100':np.quantile(aa[lo:hi],[0,.1,.5,.9,1]).tolist(),'accB_variation_quantile_0_10_50_90_100':np.quantile(bb[lo:hi],[0,.1,.5,.9,1]).tolist(),
           'counts':o.tally(rr),'force_onsets':len(ri),'unconditioned_EMG_vs_force':cmp})
    return {'run':pre,'seconds':seconds,'parts':parts,'force_only_gate':o.coverage_gate(parts)}

def run(root):
    manifest=root/'manifest-source.json';entries=json.loads(manifest.read_text());pres=fd.select(entries)
    names=[a['path'] for a in entries if any(a['path'].startswith(p+'_') for p in pres)]
    assets=m.verified(root,manifest,names)
    return {'exploratory_after_primary_ACC_failure':True,'no_threshold_change':True,'physical_immobility_verified':False,'source_manifest_sha256':digest(manifest),'assets':assets,
       'records':[record(root,p) for p in pres]}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    if a.output.exists():raise ValueError('existing output')
    z=run(a.root);a.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),ROOT/'neuroimplant/force_drift.py',ROOT/'docs/v230-protocol.md')},'result':z},indent=2)+'\n')
if __name__=='__main__':main()
