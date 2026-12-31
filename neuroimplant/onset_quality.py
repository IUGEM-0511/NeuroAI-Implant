"""Label-first EMG robustness: no neural features used for label construction."""
import argparse,json
from pathlib import Path
import numpy as np
from . import emg_evidence as old, intent_evidence as ie, temporal as t, risk as r
from .falcon_reference import digest
from .risk_prepare import verify_asset
from . import calibration as cal, contrastive as c, fewshot as f, sequential as s
ROOT=Path(__file__).resolve().parents[1]
BIN=50
UNKNOWN=5
VARIANTS=((160,1.5,3.),(160,1.35,2.5),(240,1.75,3.5))
MIN_COVERAGE=.6
MIN_TARGETS=(5,2,2,2,2)
CLASSES=(r.REST,r.OTHER,UNKNOWN)
def local_rms(x):
    z=np.asarray(x,float)
    if len(z)%BIN or not np.isfinite(z).all():raise ValueError('bad EMG')
    return z.reshape(-1,BIN).std(axis=1)
def prior_reference(q,w,gap=10):
    """Trailing reference only, no cross-partition information."""
    q=np.asarray(q,float);out=np.full(len(q),np.nan)
    if len(q)<=w+gap:return out
    windows=np.lib.stride_tricks.sliding_window_view(q,w)
    out[w+gap:]=np.quantile(windows[:len(q)-w-gap],.2,axis=1)
    return out
def detect_ratio(q,w,low,high):
    base=prior_reference(q,w)
    z=np.divide(q,base,out=np.full(len(q),np.nan),where=(base>0)&np.isfinite(base))
    valid=np.isfinite(z);lo=valid&(z<=low);hi=valid&(z>=high)
    states=np.full(len(q),-1,int);on=[];armed=False;active=False;quiet=0;i=0
    while i<len(z):
        if not valid[i]:
            armed=False;active=False;quiet=0;i+=1;continue
        quiet=quiet+1 if lo[i] else 0
        if quiet==10:
            active=False;armed=True
            states[i-9:i+1]=0
        if active:
            states[i]=1
        elif armed:
            if i+3<=len(z) and hi[i:i+3].all():
                on.append(i*BIN);active=True;armed=False;quiet=0
                states[i:i+3]=1;i+=3;continue
            # intermediate between thresholds is not a known quiet state
            states[i]=0 if lo[i] else -1
        i+=1
    return np.asarray(on,int),states,lo
def consensus_onsets(onsets,tol=100):
    """Reject ambiguous matches and enforce mutual unique cluster membership."""
    a,b,c=(np.asarray(v,int) for v in onsets);groups=[];used=[set(),set(),set()]
    for i,x in enumerate(a):
        js=np.flatnonzero(abs(b-x)<=tol);ks=np.flatnonzero(abs(c-x)<=tol)
        if len(js)!=1 or len(ks)!=1:continue
        j,k=js[0],ks[0];v=[int(x),int(b[j]),int(c[k])]
        if max(v)-min(v)>tol:continue
        if np.sum(abs(a-b[j])<=tol)!=1 or np.sum(abs(a-c[k])<=tol)!=1 or np.sum(abs(b-c[k])<=tol)!=1 or np.sum(abs(c-b[j])<=tol)!=1:continue
        if i in used[0] or j in used[1] or k in used[2]:continue
        for ids,k0 in zip(used,(i,j,k)):ids.add(k0)
        groups.append((min(v),max(v)+BIN))
    return groups,[len(v)-len(u) for v,u in zip((a,b,c),used)]
def paired_counts(a,b,tol=100):
    a=np.asarray(a,int);b=np.asarray(b,int);pairs=[]
    for i,x in enumerate(a):
        js=np.flatnonzero(abs(b-x)<=tol)
        if len(js)==1 and np.sum(abs(a-b[js[0]])<=tol)==1:pairs.append(int(b[js[0]]-x))
    return {'a':len(a),'b':len(b),'matched':len(pairs),'median_abs_ms':float(np.median(abs(np.asarray(pairs)))) if pairs else None}
def consensus_slots(n,detectors):
    onsets=[v[0] for v in detectors];states=np.stack([v[1] for v in detectors]);quiet=np.stack([v[2] for v in detectors])
    groups,unmatched=consensus_onsets(onsets);all_on=np.concatenate(onsets);rows=[]
    used=set()
    for d in range(400,n-350+1,200):
        p=slice((d-200)//BIN,d//BIN);p100=slice((d-100)//BIN,d//BIN)
        near=[(a,b) for a,b in groups if a>=d+150 and b<=d+350]
        upcoming=all_on[(all_on>=d)&(all_on<d+350)]
        cat=UNKNOWN;interval=None
        if len(near)==1 and quiet[:,p100].all() and np.all(states[:,p100]==0) and np.all((upcoming>=near[0][0])&(upcoming<near[0][1])):
            interval=near[0];cat=r.LEFT
            if interval in used:raise AssertionError('duplicate target')
            used.add(interval)
        elif not len(upcoming) and np.all(states[:,p]==1):cat=r.OTHER
        elif not len(upcoming) and quiet[:,p].all() and np.all(states[:,p]==0):cat=r.REST
        rows.append({'deadline':d,'category':int(cat),'interval':interval})
    return rows,groups,unmatched
def tally(rows):
    return {str(k):sum(v['category']==k for v in rows) for k in (r.LEFT,r.REST,r.OTHER,UNKNOWN)}
def coverage_gate(parts):
    report=[]
    for j,p in enumerate(parts):
        z=p['counts'];n=sum(z.values());known=n-z[str(UNKNOWN)]
        cf=known/n if n else 0
        checks={'known_fraction':cf>=MIN_COVERAGE,'targets':z[str(r.LEFT)]>=MIN_TARGETS[j],
                'quiet':z[str(r.REST)]>=5,'active':z[str(r.OTHER)]>=5}
        report.append({'known_fraction':cf,'checks':checks,'pass':all(checks.values())})
    return {'passed':all(p['pass'] for p in report),'parts':report}
def load_emg(root,lock):
    m=json.loads(lock.read_text())
    for a in m['assets']:verify_asset(root/'raw'/a['path'],a)
    path=root/'raw'/next(a['path'] for a in m['assets'] if a['path'].endswith('.eeg'))
    if digest(path)!=m['signal_sha256']:raise ValueError('changed signal')
    raw=np.memmap(path,dtype='<f4',mode='r').reshape(-1,len(m['scales']))
    if len(raw)!=old.PARTS[-1][-1]:raise ValueError('sample count')
    sig=raw[:,m['emg_channel']].astype(float)*m['scales'][m['emg_channel']]
    return raw,sig,m
def examine_emg(root,lock):
    raw,sig,m=load_emg(root,lock);source=local_rms(sig[:90000]);med=float(np.median(source));mad=float(np.median(abs(source-med)))
    fixed={'low':med+3*mad,'high':med+6*mad};parts=[];lock_parts=[]
    for j,(a,b) in enumerate(old.PARTS):
        q=local_rms(sig[a:b]);absolute,abs_on,_=old.plan(q,fixed['high'],fixed['low'])
        ds=[detect_ratio(q,*v) for v in VARIANTS];rows,groups,unmatched=consensus_slots(b-a,ds)
        # Deterministic split-local artificial gain + offset; exact comparison to same unperturbed input.
        gain=(.25,4.,2.,.5,8.)[j];z=local_rms(sig[a:b]*gain+(j+1)*100.)
        dz=[detect_ratio(z,*v) for v in VARIANTS];zr,zg,zu=consensus_slots(b-a,dz)
        legacy=m['parts'][j]
        median=lambda v:float(np.median(v)) if len(v) else None
        parts.append({'split':j,'legacy_onsets':len(legacy['onsets']),'legacy_targets':legacy['target_covered'],
            'demeaned_fixed_onsets':len(abs_on),'demeaned_fixed_targets':sum(v['category']==r.LEFT for v in absolute),
            'variant_onsets':[len(v[0]) for v in ds],'pairwise':[paired_counts(ds[i][0],ds[k][0]) for i,k in ((0,1),(0,2),(1,2))],
            'central_vs_legacy':paired_counts(ds[0][0],legacy['onsets']),'consensus_onsets':len(groups),'unmatched':unmatched,'counts':tally(rows),
            'median_uncertainty_ms':median([y-x for x,y in groups]),'max_uncertainty_ms':max([y-x for x,y in groups],default=None),
            'synthetic_gain':gain,'affine_invariance':{'matching_labels':sum(x['category']==y['category'] for x,y in zip(rows,zr)),'slots':len(rows),
                 'matching_intervals':groups==zg,'variant_matches':[paired_counts(v[0],w[0]) for v,w in zip(ds,dz)]}})
        lock_parts.append({'start':a,'end':b,'slots':rows,'intervals':groups,'variant_onsets':[v[0].tolist() for v in ds]})
    gate=coverage_gate(parts)
    results={'dataset':'nm000608','source_version':'v1.0.5','static_demeaned_threshold':fixed,'parts':parts,'coverage_gate':gate,'decode':None,'independent_onset_truth':False}
    if gate['passed']:
        # Labels all frozen prior to fit. UNKNOWN excluded only from fit, remains a conservative background at scoring.
        y=np.array([v['category'] for p in lock_parts for v in p['slots']]);edges=np.r_[0,np.cumsum([len(p['slots']) for p in lock_parts])]
        ids=[np.arange(x,z) for x,z in zip(edges,edges[1:])]
        features=[];ch=m['neural_channels'];scale=np.array(m['scales'])[ch]
        for p in lock_parts:
            for v in p['slots']:
                d=v['deadline']+p['start'];features.append(old.neural_features(raw[d-200:d,ch]*scale))
        features=np.array(features);fit=np.r_[ids[0],ids[1]];fit=fit[y[fit]!=UNKNOWN]
        model=ie.model(features[fit],(y[fit]==r.LEFT).astype(int));score=t.predict(model,features,(1,0))[:,0]
        results['decode']=ie.risk_eval(y,{'fixed200':score},ids[2],ids[3],ids[4],list(CLASSES),.05/6)['fixed200']
        results['decode']['label_conservative_not_true_risk']=True
    return results,{'source_lock_sha256':digest(lock),'parts':lock_parts}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--source-lock',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('do not overwrite results')
    result,lock=examine_emg(a.root,a.source_lock)
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/emg_evidence.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'neuroimplant/risk_prepare.py',ROOT/'neuroimplant/temporal.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'neuroimplant/contrastive.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/sequential.py',ROOT/'docs/v200-protocol.md',ROOT/'requirements-research.txt']}
    a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'emg':result},indent=2)+'\n')
if __name__=='__main__':main()
