"""Offline label-sensor drift diagnostics; amplitude changes are not identifiable causes."""
import argparse,json
from pathlib import Path
import numpy as np
from . import onset_quality as o,motion_alignment as m,emg_evidence as old,risk as r
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]

def past_q(q,width,offset=0):
    z=np.asarray(q,float);out=np.full(len(z),np.nan)
    if len(z)<=width+offset:return out
    w=np.lib.stride_tricks.sliding_window_view(z,width)
    out[width+offset:]=np.quantile(w[:len(z)-width-offset],.2,axis=1)
    return out

def ratio_bad(a,b,low,high):
    return np.isfinite(a)&np.isfinite(b)&(b>0)&((a<low*b)|(a>high*b))

def protected_reference(q,w,low):
    """Reference and warning at i depend only on samples before i."""
    q=np.asarray(q,float);n=len(q);base=np.full(n,np.nan);ratio=np.full(n,np.nan)
    abrupt=ratio_bad(past_q(q,20),past_q(q,40,20),.5,2.)
    gradual=ratio_bad(past_q(q,40),past_q(q,160,40),2/3,1.5)
    fast=past_q(q,20);sustained=np.zeros(n,bool);blocked=np.ones(n,bool);updates=np.zeros(n,bool)
    if n<=w+10:return ratio,base,abrupt,gradual,sustained,blocked,updates
    b=float(np.quantile(q[:w],.2))
    if not np.isfinite(b) or b<=0:return ratio,base,abrupt,gradual,sustained,blocked,updates
    quiet=0;cool=0
    for i in range(w+10,n):
        base[i]=b
        sustained[i]=bool(ratio_bad(fast[i],b,.55,1.8))
        warning=abrupt[i] or gradual[i] or sustained[i]
        if warning:cool=11
        blocked[i]=cool>0 or not np.isfinite(q[i]) or q[i]<=0
        if cool:cool-=1
        if blocked[i]:quiet=0;continue
        v=q[i]/b;ratio[i]=v
        quiet=quiet+1 if .55<=v<=low else 0
        if quiet>=10:
            delta=float(np.clip(.02*np.log(v),-.01,.01));b*=np.exp(delta);updates[i]=True
    return ratio,base,abrupt,gradual,sustained,blocked,updates

def guarded(q,w,lo,hi):
    z,base,a,g,s,b,u=protected_reference(q,w,lo)
    detect=m.detect_speed(z,lo,hi)
    f=np.isfinite(base);diag={'updates':int(u.sum()),'abrupt':int(a[f].sum()),'gradual':int(g[f].sum()),
       'sustained':int(s[f].sum()),'blocked':int(b.sum()),'warmup_or_invalid':int((~f).sum()),
       'reference_initial':float(base[f][0]) if f.any() else None,'reference_final':float(base[f][-1]) if f.any() else None,
       'updates_above_low':int((u&(z>lo)).sum()),'updates_on_warning':int((u&(a|g|s)).sum())}
    return detect,diag,(a,g,s,b,u,base)

def detect_all(q,method):
    if method=='rolling':return [o.detect_ratio(q,*v) for v in o.VARIANTS],[]
    rows=[guarded(q,*v) for v in o.VARIANTS]
    return [v[0] for v in rows],[v[1] for v in rows]

def compare(rows,other,groups,other_groups):
    assert [v['deadline'] for v in rows]==[v['deadline'] for v in other]
    a=np.asarray([v['category'] for v in rows]);b=np.asarray([v['category'] for v in other])
    return {'slots':len(a),'identical':int((a==b).sum()),'known_both':int(((a!=o.UNKNOWN)&(b!=o.UNKNOWN)).sum()),
       'identical_known':int(((a==b)&(a!=o.UNKNOWN)).sum()),'unperturbed':o.tally(rows),'perturbed':o.tally(other),
       'retained_targets':int(((a==r.LEFT)&(b==r.LEFT)).sum()),'lost_targets':int(((a==r.LEFT)&(b!=r.LEFT)).sum()),
       'added_targets':int(((a!=r.LEFT)&(b==r.LEFT)).sum()),
       'consensus_start_matches':o.paired_counts([x for x,_ in groups],[x for x,_ in other_groups])}

def one_part(q,n,method,j):
    ds,d=detect_all(q,method);rows,groups,unmatched=o.consensus_slots(n,ds)
    z={'counts':o.tally(rows),'variant_onsets':[len(v[0]) for v in ds],
      'consensus_onsets':len(groups),'median_uncertainty_ms':float(np.median([b-a for a,b in groups])) if groups else None,
      'unmatched':unmatched,'diagnostics':d,'stress':{}}
    gains={'constant':np.full(len(q),(.25,4.,2.,.5,8.)[j]),'ramp':np.linspace(.5,2.,len(q)),'step':np.where(np.arange(len(q))<len(q)//2,1.,4.)}
    for name,gain in gains.items():
        dd,dx=detect_all(q*gain,method);zz,gg,_=o.consensus_slots(n,dd)
        z['stress'][name]=compare(rows,zz,groups,gg)|{'diagnostics':dx}
    return z,{'rows':rows,'groups':groups,'detector_onsets':[v[0].tolist() for v in ds]}

def synthetic():
    times=np.arange(1200)*.05;rest=1+.05*np.sin(times*5)
    bursts=np.zeros(len(times),bool)
    for t in (15,30,45):bursts|=(times>=t)&(times<t+.75)
    physical=rest*np.where(bursts,5.,1.)
    out={}
    for name,g in {'none':np.ones(len(times)),'ramp':np.linspace(.5,2.,len(times)),'step':np.where(times<25,1.,4.)}.items():
        q=physical*g;(on,_,_),diag,(aa,gg,ss,bb,uu,base)=guarded(q,*o.VARIANTS[0])
        valid=np.isfinite(base);warn=aa|gg|ss;near_burst=np.zeros(len(times),bool)
        for t in (15,30,45):near_burst|=(times>=t)&(times<t+1.5)
        near_step=(times>=25)&(times<28);ix=np.flatnonzero(near_step&aa&valid)
        out[name]={'onset_matches_ms_250':o.paired_counts([15000,30000,45000],on,250),
          'true_burst_neighborhood_warning_fraction':float(warn[near_burst&valid].mean()),
          'true_burst_neighborhood_abrupt_fraction':float(aa[near_burst&valid].mean()),
          'step_neighborhood_abrupt_fraction':float(aa[near_step&valid].mean()),
          'step_neighborhood_any_warning_fraction':float(warn[near_step&valid].mean()),
          'first_abrupt_after_25_s':float(times[ix[0]]-25) if len(ix) else None,
          'diagnostics':diag}
    return out

def run(root,source_lock):
    _,sig,meta=o.load_emg(root,source_lock)
    report={'dataset':'nm000608','independent_onset_truth':False,'methods':{},'synthetic':synthetic()}
    locks={}
    for method in ('rolling','guarded'):
        pp=[];lp=[]
        for j,(a,b) in enumerate(old.PARTS):
            q=o.local_rms(sig[a:b]);p,l=one_part(q,b-a,method,j)
            # Actual raw signal stress preserves split-constant affine transform.
            gain=(.25,4.,2.,.5,8.)[j];dd,_=detect_all(o.local_rms(sig[a:b]*gain+(j+1)*100.),method)
            rr,gg,_=o.consensus_slots(b-a,dd)
            p['raw_affine']=compare(l['rows'],rr,l['groups'],gg)
            pp.append(p);lp.append(l|{'start':a,'end':b})
        report['methods'][method]={'parts':pp,'coverage_gate':o.coverage_gate(pp),'decode':None}
        locks[method]=lp
    return report,locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--source-lock',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists() or a.lock.exists():raise ValueError('existing output')
    result,lock=run(a.root,a.source_lock);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'neuroimplant/emg_evidence.py',ROOT/'docs/v210-protocol.md']}
    a.output.write_text(json.dumps({'seal':seal,'source_lock_sha256':digest(a.source_lock),'lock_sha256':digest(a.lock),'result':result},indent=2)+'\n')
if __name__=='__main__':main()
