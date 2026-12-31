"""Offline evidence-conditioned baseline recovery. Glove stillness is not muscle rest."""
import argparse,json
from pathlib import Path
import numpy as np
from . import drift_labels as d,onset_quality as o,motion_alignment as m,multimodal_labels as mm,risk as r
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]

def candidate_factor(x,ref):
    """Only a stable, common multiplicative change is eligible; cause is unidentified."""
    if len(x)!=40 or x.ndim!=2 or np.any(~np.isfinite(x)) or np.any(x<=0) or np.any(~np.isfinite(ref)) or np.any(ref<=0):
        return None
    a,b=(np.quantile(z,.2,axis=0) for z in (x[:20],x[20:]))
    z=np.log(b/ref);center=float(np.median(z));factor=float(np.exp(center))
    if np.mean(abs(z-center)<=.25)<.8 or np.mean(abs(np.log(b/a))<=.15)<.8:return None
    if not .2<=factor<=5 or .8<=factor<=1.25:return None
    return factor

def recover_reference(x,glove,w,lo,gain=None):
    """Causal reference before bin i; current bin cannot authorize rebase."""
    x=np.asarray(x,float);glove=np.asarray(glove,float);n=len(x)
    if x.ndim!=2 or x.shape[1]<3 or glove.shape!=(n,):raise ValueError('bad inputs')
    if gain is not None:
        gain=np.asarray(gain,float)
        if gain.shape!=(n,):raise ValueError('bad telemetry')
    q=mm.top3(x);base=np.full(n,np.nan);ratio=np.full(n,np.nan)
    abrupt=d.ratio_bad(d.past_q(q,20),d.past_q(q,40,20),.5,2.)
    gradual=d.ratio_bad(d.past_q(q,40),d.past_q(q,160,40),2/3,1.5)
    fast=d.past_q(q,20);sustained=np.zeros(n,bool);blocked=np.ones(n,bool);updates=np.zeros(n,bool);rebase=np.zeros(n,bool)
    factors=[];quiet_sensor=0;quiet=0;cool=0;last_rebase=-100
    if n<=w+10:return ratio,base,abrupt,gradual,sustained,blocked,updates,rebase,factors
    ref=np.quantile(x[:w],.2,axis=0);b=float(np.quantile(q[:w],.2))
    if not np.isfinite(b) or b<=0 or np.any(~np.isfinite(ref)) or np.any(ref<=0):
        return ratio,base,abrupt,gradual,sustained,blocked,updates,rebase,factors
    tele_ref=float(np.median(gain[:w])) if gain is not None else None
    # Sensor quiet run counts strictly previous bins.
    quiet_sensor=0
    for v in glove[:w+10]:
        quiet_sensor=quiet_sensor+1 if np.isfinite(v) and 0<=v<=.1 else 0
    for i in range(w+10,n):
        base[i]=b
        sustained[i]=bool(d.ratio_bad(fast[i],b,.55,1.8))
        warning=abrupt[i] or gradual[i] or sustained[i]
        if warning:cool=11
        if cool and quiet_sensor>=40 and i-last_rebase>=40:
            factor=candidate_factor(x[i-40:i],ref)
            if factor is not None and gain is not None:
                measured=gain[i-20:i]
                valid=np.isfinite(tele_ref) and tele_ref>0 and np.isfinite(measured).all() and (measured>0).all()
                g=float(np.median(measured)/tele_ref) if valid else np.nan
                if not np.isfinite(g) or .8<=g<=1.25 or abs(np.log(g/factor))>.15:factor=None
            if factor is not None:
                b*=factor;ref*=factor
                if gain is not None:tele_ref*=factor
                rebase[i]=True;factors.append((i,float(factor)));last_rebase=i;cool=11;quiet=0
        blocked[i]=cool>0 or not np.isfinite(q[i]) or q[i]<=0
        if cool:cool-=1
        if blocked[i]:quiet=0
        else:
            v=q[i]/b;ratio[i]=v
            quiet=quiet+1 if .55<=v<=lo else 0
            if quiet>=10:
                k=float(np.exp(np.clip(.02*np.log(v),-.01,.01)));b*=k;ref*=k
                if gain is not None:tele_ref*=k
                updates[i]=True
        v=glove[i];quiet_sensor=quiet_sensor+1 if np.isfinite(v) and 0<=v<=.1 else 0
    return ratio,base,abrupt,gradual,sustained,blocked,updates,rebase,factors

def detector(x,g,w,lo,hi,gain=None):
    z,b,a,v,s,blocked,u,rebase,fac=recover_reference(x,g,w,lo,gain)
    return m.detect_speed(z,lo,hi),{'updates':int(u.sum()),'blocked':int(blocked.sum()),'rebases':len(fac),'rebase_bins_factors':fac,
        'warning_bins':int((a|v|s).sum()),'updates_on_warning':int((u&(a|v|s)).sum())},(b,blocked,rebase)

def detect_method(x,g,method,gain=None):
    if method in ('rolling','guarded'):
        ds,diag=d.detect_all(mm.top3(x),method)
        return ds,diag
    vals=[detector(x,g,*v,gain) for v in o.VARIANTS]
    return [v[0] for v in vals],[v[1] for v in vals]

def synthetic():
    tt=np.arange(1600)*.05;n=len(tt);burst=np.zeros(n,bool)
    truth=[15000,35000,55000,70000]
    for t in truth:burst|=(tt>=t/1000)&(tt<t/1000+.75)
    tonic=(tt>=25)&(tt<45);step=np.where(tt>=25,4.,1.)
    x=1+.035*np.sin(tt[:,None]*5+np.arange(10)[None,:]);phys=x*np.where(burst[:,None],5.,1.)
    g=burst.astype(float);one=np.ones(n);focal=np.where(tonic[:,None]&(np.arange(10)[None,:]<3),4.,1.)
    glob=np.where(tonic,4.,1.)[:,None]
    missing=g.copy();missing[tonic]=np.nan
    cases={'clean':(phys,one,g),'step':(phys,step,g),'ramp':(phys,1+2*np.clip((tt-25)/20,0,1),g),
      'focal_tonic':(phys*focal,one,g),'global_tonic':(phys*glob,one,g),
      'step_plus_focal':(phys*focal,step,g),'step_missing_glove':(phys,step,missing)}
    out={}
    for case,(signal,gain,gs) in cases.items():
        obs=signal*gain[:,None];q=mm.top3(obs);row={}
        for method in ('rolling','guarded','conditional','telemetry'):
            w,lo,hi=o.VARIANTS[0]
            if method=='rolling':
                det=o.detect_ratio(q,w,lo,hi);base=o.prior_reference(q,w);blocked=~np.isfinite(base);reb=np.zeros(n,bool);fac=[]
            elif method=='guarded':
                det,_,(_,_,_,blocked,_,base)=d.guarded(q,w,lo,hi);reb=np.zeros(n,bool);fac=[]
            else:
                det,diag,(base,blocked,reb)=detector(obs,gs,w,lo,hi,gain if method=='telemetry' else None);fac=diag['rebase_bins_factors']
            onset=det[0];match=o.paired_counts(truth,onset,250)
            idx=np.flatnonzero(reb&(tt>=25));valid=(tt>=25)&~burst&np.isfinite(base)
            err=abs(base[valid]/gain[valid]-1)
            row[method]={'matches':match,'unmatched_proposals':len(onset)-match['matched'],
               'blocked_bins':int(blocked.sum()),'rebases':fac,'first_rebase_after_25_s':float(tt[idx[0]]-25) if len(idx) else None,
               'rebases_during_tonic':int((reb&tonic).sum()) if 'tonic' in case or 'focal' in case else None,
               'median_quiet_reference_abs_relative_error':float(np.median(err)),
               'max_quiet_reference_abs_relative_error':float(np.max(err)),
               'onsets_ms':onset.tolist()}
        out[case]=row
    return out

def select(entries):
    return [a['path'][:-len('_emg.bdf')] for a in sorted((a for a in entries if a['path'].startswith('sub-db1') and a['path'].endswith('task-exerciseA_emg.bdf')),key=lambda a:(a['size'],a['path']))[:6]]

def one_record(root,pre):
    P=lambda s:root/'raw'/(pre+s)
    x,labels,rate=mm.bdf_read(P('_emg.bdf'));ch=m.table(P('_channels.tsv'));meta=json.loads(P('_emg.json').read_text())
    if labels!=[q['name'] for q in ch] or len(labels)!=32 or rate!=100 or meta['SamplingFrequency']!=100 or len(x)/100!=meta['RecordingDuration'] or not np.isfinite(x).all():raise ValueError('BDF metadata mismatch')
    e=[i for i,c in enumerate(ch) if c['type']=='EMG' and c['status']=='good'];g=[i for i,c in enumerate(ch) if c['name'].startswith('GLOVE') and c['status']=='good']
    if len(e)!=10 or len(g)!=22:raise ValueError('channel groups')
    events=m.table(P('_events.tsv'));on=np.array([float(q['onset']) for q in events]);du=np.array([float(q['duration']) for q in events])
    if (on<0).any() or (on+du>len(x)/rate+1e-6).any():raise ValueError('event outside file')
    e=x[:,e];g=x[:,g];n=len(x)//5*5;edges=[int(n*f//5)*5 for f in (0,.4,.55,.7,.85,1)]
    ve,er,vg,gr=mm.fit_scaling(e,g,edges[1])
    valid_g=np.flatnonzero(vg);ga=(valid_g%2)==0;gb=~ga
    if min(ga.sum(),gb.sum())<3:raise ValueError('insufficient glove evidence')
    outs=[];locks=[]
    for a,b in zip(edges,edges[1:]):
        ex=np.median(abs(e[a:b,ve]/er).reshape(-1,5,ve.sum()),axis=1)
        ag=mm.glove_bins(g[a:b,valid_g[ga]],gr[ga]);bg=mm.glove_bins(g[a:b,valid_g[gb]],gr[gb])
        bds=[m.detect_speed(bg,*v) for v in ((.1,.5),(.15,.75),(.2,1.))]
        br,bi,_=o.consensus_slots((b-a)*10,bds)
        p={'start_sample':a,'end_sample':b,'B_counts':o.tally(br),'B_onsets':len(bi),'methods':{}}
        l={'B_rows':br,'B_intervals':bi,'methods':{}}
        for method in ('rolling','guarded','conditional'):
            p['methods'][method]={};l['methods'][method]={}
            for stress,gain in {'none':np.ones(len(ex)),'step':np.where(np.arange(len(ex))<len(ex)//2,1.,4.),'ramp':np.linspace(.5,2.,len(ex))}.items():
                ds,diag=detect_method(ex*gain[:,None],ag,method);rr,ri,_=o.consensus_slots((b-a)*10,ds)
                cmp,_=mm.comparison(rr,br,ri,bi)
                z={'counts':o.tally(rr),'onsets':len(ri),'B_comparison':cmp,'diagnostics':diag}
                if stress!='none':
                    old=l['methods'][method]['none'];z['self_comparison']=d.compare(old['rows'],rr,old['intervals'],ri)
                p['methods'][method][stress]=z;l['methods'][method][stress]={'rows':rr,'intervals':ri}
        outs.append(p);locks.append(l)
    aggregate={}
    for method in ('rolling','guarded','conditional'):
        aggregate[method]={}
        for stress in ('none','step','ramp'):
            z=[p['methods'][method][stress] for p in outs];c=[p['B_comparison'] for p in z]
            out={k:sum(p[k] for p in c) for k in ('slots','both_known','same_known','both_target','same_quiet','same_active')}
            out['counts']={k:sum(p['counts'][k] for p in z) for k in z[0]['counts']}
            out['onsets']={str(t):{k:sum(p['onsets'][str(t)][k] for p in c) for k in ('emg','glove','matched','emg_unmatched','glove_unmatched')} for t in (100,250,500)}
            out['coverage_gate']=o.coverage_gate(z)
            out['rebases']=sum(p.get('rebases',0) for zz in z for p in zz['diagnostics'])
            if stress!='none':
                s=[p['self_comparison'] for p in z];out['self_comparison']={k:sum(p[k] for p in s) for k in ('slots','identical','known_both','identical_known','retained_targets','lost_targets','added_targets')}
            aggregate[method][stress]=out
    return {'run':pre,'samples':len(x),'seconds':len(x)/100,'emg_channels':int(ve.sum()),'conditioning_glove_channels':int(ga.sum()),'heldout_glove_channels':int(gb.sum()),'events':len(events),'parts':outs,'aggregate':aggregate},{'run':pre,'parts':locks}

def run(root,manifest):
    src=json.loads(manifest.read_text());pres=select(src)
    names=['README.md','LICENSE','dataset_description.json']+[a['path'] for a in src if any(a['path'].startswith(p) for p in pres)]
    assets=m.verified(root,manifest,names);res=[];locks=[]
    for i,pre in enumerate(pres):
        z,l=one_record(root,pre);z['cohort']='reused' if i<3 else 'new';res.append(z);locks.append(l)
    return {'dataset':'nm001298','version':'v1.0.2','invasive':False,'gain_ground_truth':False,'glove_same_instrument':True,
       'assets':assets,'source_manifest_sha256':digest(manifest),'synthetic':synthetic(),'records':res},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.root/'manifest-source.json');a.lock.write_text(json.dumps(l,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/multimodal_labels.py',ROOT/'neuroimplant/drift_labels.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'docs/v220-protocol.md']}
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
