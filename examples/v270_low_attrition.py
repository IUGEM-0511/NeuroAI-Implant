"""Posthoc diagnostic only; no parameter or candidate changes."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from neuroimplant import local_force_baseline as f,force_fluctuation as v,force_reengagement as q,motion_alignment as m
root=Path('data/nm000405-v230');prior=json.loads(Path('benchmarks/force-phases-v240-lock.json').read_text())
assert f.digest(Path('benchmarks/force-phases-v240-lock.json'))==q.PRIOR
tot={method:Counter() for method in ('fixed17','adaptive17')};rr=[]
for rec in prior:
 pre=rec['run'];parts=rec['parts'];prefix=root/'raw'/pre
 ch=m.table(Path(str(prefix)+'_channels.tsv'));sp={'file':Path(str(prefix)+'_desc-1kHz_ieeg.eeg'),'channels':len(ch)}
 x,z=q.force_pairs(root,pre,sp,parts);fit=parts[0]['end_bin'];refs=[(v.noise_fit(x[:fit,j]),v.noise_fit(z[:fit,j])) for j in range(x.shape[1])]
 base=[f.fit_baseline(np.c_[x[:fit,j],z[:fit,j]])[0] for j in range(x.shape[1])]
 by={method:Counter() for method in tot}
 for d in parts:
  a,b=d['start_bin'],d['end_bin'];xx,zz=x[a:b],z[a:b];idx=np.array([r['deadline']//50 for r in d['recovered_rows']],int)
  intervals=[tuple(w) for k in ('raw_intervals','clean_intervals','release_intervals') for w in d[k]]
  avail=(idx>=10)&(idx+7<=len(xx))&np.array([not q.blocked(int(i)-10,int(i)+7,intervals) for i in idx],bool)
  for key in ('raw_rows','clean_rows','recovered_rows'):avail&=np.isin([r['category'] for r in d[key]],[f.HOLD,f.UNKNOWN])
  for method in by:
   xs=[];zs=[]
   for j,(na,nb) in enumerate(refs):
    u,_=f.local_refs(np.c_[xx[:,j],zz[:,j]],idx,10,base[j]) if method.startswith('adaptive') else (None,None)
    xs.append(f.metrics(xx[:,j],idx,na,10,None if u is None else u[:,0]));zs.append(f.metrics(zz[:,j],idx,nb,10,None if u is None else u[:,1]))
   for j,(a0,b0) in enumerate(zip(xs,zs)):
    both=a0['low']&b0['low'];other=np.ones(len(idx),bool)
    for k in range(len(refs)):
     if j!=k:other&=xs[k]['quiet']&zs[k]['quiet']
    agr=f.agreement(xx[:,j],zz[:,j],idx,10)
    c={'any_raw_low':a0['low'],'any_clean_low':b0['low'],'both_low':both,'both_low_eligible':both&avail,
       'both_low_eligible_agree':both&avail&agr,
       'both_low_eligible_agree_otherquiet':both&avail&agr&other,
       'at_least_one_low_eligible':(a0['low']|b0['low'])&avail,
       'raw_only_low_eligible':a0['low']&~b0['low']&avail,'clean_only_low_eligible':b0['low']&~a0['low']&avail}
    by[method].update({k:int(v0.sum()) for k,v0 in c.items()})
 for k in tot:tot[k].update(by[k])
 rr.append({'run':pre,**by})
out={'note':'posthoc descriptive hand-view opportunities, not independent windows or new optimization','totals':tot,'runs':rr}
Path('results/v270-low-attrition.json').write_text(json.dumps(out,indent=2)+'\n');print(tot)
