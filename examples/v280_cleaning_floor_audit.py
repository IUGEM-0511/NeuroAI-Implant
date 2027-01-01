"""Posthoc diagnostic only: distinguish stored clean medians from normalization floor."""
import json
from pathlib import Path
from collections import Counter
import numpy as np
from neuroimplant import force_view_alignment as f,force_drift as fd,motion_alignment as m,force_reengagement as q
root=Path('data/nm000405-v230');prior=Path('benchmarks/force-phases-v240-lock.json')
assert f.digest(prior)==q.PRIOR
records=[];total={k:Counter() for k in ('fit','suffix')}
for rec in json.loads(prior.read_text()):
 pre=rec['run'];P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'));names=[r['name'] for r in ch]
 pairs=[(names.index('MOV_'+s),names.index('MOV_'+s+'_CLEAN')) for s in ('LEFT','RIGHT') if 'MOV_'+s in names and 'MOV_'+s+'_CLEAN' in names]
 raw=np.memmap(P('_desc-1kHz_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,len(ch));n=len(raw)//50;fit=rec['parts'][0]['end_bin']
 x=np.median(raw[:n*50,[a for a,b in pairs]].reshape(n,50,len(pairs)),axis=1);z=np.median(raw[:n*50,[b for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
 ra,rb,rv=fd.ranges(x,fit);ca,cb,cv=fd.ranges(z,fit);valid=rv&cv;res={}
 for tag,a,b in [('fit',0,fit),('suffix',fit,n)]:
  y=np.maximum(0,(abs(x[a:b,valid])-ra[valid])/rb[valid]);w=np.maximum(0,(abs(z[a:b,valid])-ca[valid])/cb[valid])
  low=(y>=.2)&(y<.5)&np.isfinite(w);zero=low&(w==0);src=abs(z[a:b,valid])
  ct={'raw_low':int(low.sum()),'normalized_clean_zero':int(zero.sum()),'stored_clean_median_exact_zero':int((zero&(src==0)).sum()),
      'stored_clean_median_nonzero_clipped':int((zero&(src>0)).sum())}
  assert ct['normalized_clean_zero']==ct['stored_clean_median_exact_zero']+ct['stored_clean_median_nonzero_clipped']
  total[tag].update(ct);res[tag]=ct
 records.append({'run':pre,'counts':res})
out={'diagnostic_only':True,'note':'Source stored 50ms median exact zero is not all 50 samples zero. Nonzero median can be clipped by q20 baseline. No inference about true low muscle activity, no new method or threshold selection.','totals':total,'records':records}
Path('results/v280-cleaning-floor-audit.json').write_text(json.dumps(out,indent=2)+'\n');print(total)
