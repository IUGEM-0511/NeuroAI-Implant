"""Offline force-conditioned EMG labels. Sensor evidence is not intention truth."""
import argparse,json
from pathlib import Path
import numpy as np
from . import drift_labels as d, baseline_recovery as br, multimodal_labels as mm, motion_alignment as m, onset_quality as o
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]

def past_channels(x,w,offset=0):
    return np.stack([d.past_q(c,w,offset) for c in np.asarray(x).T],axis=1)

def channel_warnings(x):
    a=d.ratio_bad(past_channels(x,20),past_channels(x,40,20),.5,2.)
    g=d.ratio_bad(past_channels(x,40),past_channels(x,160,40),2/3,1.5)
    return a|g

def channel_reference(x,force,glove,w,low,warning=None,recent=None):
    """Past-only channel-specific suspected drift; no recovery on high/absent force."""
    x=np.asarray(x,float);force=np.asarray(force,float);glove=np.asarray(glove,float)
    if x.ndim!=2 or x.shape[1]<3 or force.shape!=(len(x),) or glove.shape!=force.shape:raise ValueError('shape')
    n,c=x.shape;min_ch=max(3,int(np.ceil(2*c/3)))
    warning=channel_warnings(x) if warning is None else warning
    recent=past_channels(x,40) if recent is None else recent
    roll=past_channels(x,w,10)
    out=np.full(n,np.nan);bases=np.full((n,c),np.nan)
    invalid=np.ones((n,c),bool);updates=np.zeros((n,c),bool);rebases=np.zeros((n,c),bool)
    quiet=np.isfinite(force)&(force>=0)&(force<=.1)&np.isfinite(glove)&(glove>=0)&(glove<=.1)
    if n<=w+10:return out,bases,invalid,updates,rebases
    ref=np.quantile(x[:w],.2,axis=0);cool=np.zeros(c,int);pending=np.zeros(c,bool)
    run=0
    for q in quiet[:w+10]:run=run+1 if q else 0
    for i in range(w+10,n):
        warned=warning[i];cool[warned]=11;pending|=warned
        # A rebase uses exclusively past 2 s, and only after warning/cooldown.
        changed=pending&(cool==0)&(run>=40)&np.isfinite(recent[i])&(recent[i]>0)
        ref[changed]=recent[i,changed];rebases[i]=changed;pending[changed]=False
        # Ordinary rolling update only if the entire reference window plus gap has corroborated quiet.
        ordinary=(~pending)&(cool==0)&(run>=w+10)&np.isfinite(roll[i])&(roll[i]>0)&~changed
        ref[ordinary]=roll[i,ordinary];updates[i]=changed|ordinary
        bases[i]=ref
        good=(cool==0)&np.isfinite(ref)&(ref>0)&np.isfinite(x[i])&(x[i]>0)&~changed
        invalid[i]=~good
        if good.sum()>=min_ch:out[i]=np.sort(x[i,good]/ref[good])[-3:].mean()
        cool=np.maximum(0,cool-1)
        run=run+1 if quiet[i] else 0
    return out,bases,invalid,updates,rebases

def two_consecutive(x,threshold):
    q=np.isfinite(x)&(x>=threshold)
    return len(q)>=2 and bool(np.any(q[:-1]&q[1:]))

def hold_onsets(det,force,glove):
    """Reject unsupported candidates after 300 ms; timestamps remain retrospective."""
    on,state,quiet=det;state=state.copy();quiet=quiet.copy()
    force=np.asarray(force,float);glove=np.asarray(glove,float);n=len(state)
    good=[];rejected=[];force_only=0
    for ms in on:
        i=int(ms//50)
        # Full hold must lie inside split; no look-ahead across boundary.
        f=i+6<=n and two_consecutive(force[i:i+6],.3)
        g=i+6<=n and two_consecutive(glove[i:i+6],.5)
        if f or g:
            good.append(int(ms));force_only+=int(f and not g)
        else:
            rejected.append(int(ms))
            j=i;run=0
            while j<n:
                run=run+1 if quiet[j] else 0
                if run>=10:break
                state[j]=-1;j+=1
            quiet[i:j]=False
    q=np.isfinite(force)&(force<=.1)&(force>=0)&np.isfinite(glove)&(glove<=.1)&(glove>=0)
    active=(np.isfinite(force)&(force>=.3))|(np.isfinite(glove)&(glove>=.5))
    state[(state==0)&~q]=-1;state[(state==1)&~active]=-1;quiet&=q
    return (np.asarray(good,int),state,quiet),{'proposed':len(on),'retained':len(good),'rejected':len(rejected),'force_only':force_only,'hold_ms':300}

def channel_detect_all(x,force,glove):
    warning=channel_warnings(x);recent=past_channels(x,40)
    ds=[];diag=[]
    for w,lo,hi in o.VARIANTS:
        z,b,invalid,updates,rebases=channel_reference(x,force,glove,w,lo,warning,recent)
        q,dd=hold_onsets(m.detect_speed(z,lo,hi),force,glove);ds.append(q)
        diag.append(dd|{'warning_channel_bins':int(warning.sum()),'invalid_channel_bins':int(invalid.sum()),
          'blocked_bins':int((~np.isfinite(z)).sum()),'rebase_channel_bins':int(rebases.sum()),'updated_channel_bins':int(updates.sum()),
          'rebases_with_recent_force_high_or_missing':int(sum(rebases[i].sum() for i in np.flatnonzero(rebases.any(1)) if not np.all(np.isfinite(force[i-40:i])&(force[i-40:i]<=.1))))})
    return ds,diag

def synthetic():
    t=np.arange(1600)*.05;n=len(t);c=12;burst=np.zeros(n,bool);truth=[15000,35000,55000,70000]
    for ms in truth:burst|=(t>=ms/1000)&(t<ms/1000+.75)
    tonic=(t>=25)&(t<45);step=np.where(t>=25,4.,1.);one=np.ones(n)
    x=(1+.035*np.sin(t[:,None]*5+np.arange(c)[None,:]))*np.where(burst[:,None],5.,1.)
    fg=burst.astype(float);force_tonic=np.maximum(fg,tonic.astype(float));focal=np.where(tonic[:,None]&(np.arange(c)[None,:]<3),4.,1.)
    focal_gain=np.where((t[:,None]>=25)&(np.arange(c)[None,:]<3),4.,1.)
    miss=fg.copy();miss[tonic]=np.nan
    cases={'clean':(x,fg,fg),'step':(x*step[:,None],fg,fg),'focal_step':(x*focal_gain,fg,fg),
           'ramp':(x*(1+2*np.clip((t-25)/20,0,1))[:,None],fg,fg),
           'global_tonic':(x*np.where(tonic,4.,1.)[:,None],force_tonic,fg),'focal_tonic':(x*focal,force_tonic,fg),
           'step_plus_focal_tonic':(x*focal*step[:,None],force_tonic,fg),
           'step_force_missing':(x*step[:,None],miss,fg),'step_both_missing':(x*step[:,None],miss,miss)}
    rows={}
    for name,(q,f,g) in cases.items():
        row={}
        for method in ('rolling','guarded','conditional','channel_force'):
            if method=='channel_force':
                z,b,invalid,u,rebase=channel_reference(q,f,g,*o.VARIANTS[0][:2])
                raw=m.detect_speed(z,*o.VARIANTS[0][1:]);ds,di=hold_onsets(raw,f,g)
                diag=di|{'blocked_bins':int((~np.isfinite(z)).sum()),'invalid_channel_bins':int(invalid.sum()),
                  'rebases_during_tonic_channel_bins':int(rebase[tonic].sum()),'all_rebase_channel_bins':int(rebase.sum()),
                  'updates_during_tonic_channel_bins':int(u[tonic].sum()),'rebases_after_2s_high_or_missing':int(sum(rebase[i].sum() for i in np.flatnonzero(rebase.any(1)) if not np.all(np.isfinite(f[i-40:i])&(f[i-40:i]<=.1))))}
            else:
                w,lo,hi=o.VARIANTS[0]
                if method=='rolling':ds=o.detect_ratio(mm.top3(q),w,lo,hi);diag={}
                elif method=='guarded':ds,diag,_=d.guarded(mm.top3(q),w,lo,hi)
                else:ds,diag,_=br.detector(q,g,w,lo,hi)
            pairs=o.paired_counts(truth,ds[0],250)
            row[method]={'matches':pairs,'unmatched':len(ds[0])-pairs['matched'],'onsets_ms':ds[0].tolist(),'diagnostics':diag}
        rows[name]=row
    return rows

def ranges(x,fit):
    a=np.quantile(abs(x[:fit]),.2,axis=0);b=np.quantile(abs(x[:fit]),.95,axis=0)-a
    return a,b,np.isfinite(a)&np.isfinite(b)&(b>1e-12)

def force_level(x,a,b,valid):
    if not np.any(valid):return np.full(len(x),np.nan)
    return np.max(np.maximum(0,(abs(x[:,valid])-a[valid])/b[valid]),axis=1)

def bdf_bins(path,emg,force,glove):
    """Chunked 24-bit BDF format validation and exact 50-ms aggregation."""
    with path.open('rb') as f:
        h=f.read(256)
        if h[:8]!=b'\xffBIOSEMI':raise ValueError('BDF magic')
        n=int(h[252:256]);nr=int(h[236:244]);secs=float(h[244:252]);hs=int(h[184:192]);x=f.read(n*256)
        if hs!=256+n*256 or nr<=0 or secs!=1:raise ValueError('header')
        fields=[];i=0
        for k in (16,80,8,8,8,8,8,80,8,32):
            fields.append([x[i+j*k:i+(j+1)*k].decode('ascii').strip() for j in range(n)]);i+=k*n
        ns=np.asarray(fields[8],int)
        if not np.all(ns==2000):raise ValueError('sample rate')
        pmin,pmax,dmin,dmax=(np.asarray(fields[k],float) for k in (3,4,5,6))
        if np.any(pmax<=pmin) or np.any(dmax<=dmin):raise ValueError('BDF bounds')
        if path.stat().st_size!=hs+nr*n*2000*3:raise ValueError('BDF size')
        out=[[],[],[],[]];sel=np.array([*emg,*force,*glove]);ne=len(emg);nf=len(force)
        for start in range(0,nr,16):
            k=min(16,nr-start);v=np.frombuffer(f.read(k*n*2000*3),np.uint8).reshape(k,n,2000,3)[:,sel].astype(np.int32)
            v=v[...,0]+(v[...,1]<<8)+(v[...,2]<<16);v=np.where(v>=2**23,v-2**24,v)
            if np.any(v<dmin[sel][None,:,None]) or np.any(v>dmax[sel][None,:,None]):raise ValueError('digital out of range')
            v=(v-dmin[sel][None,:,None])*(pmax-pmin)[sel][None,:,None]/(dmax-dmin)[sel][None,:,None]+pmin[sel][None,:,None]
            v=v.reshape(k,len(sel),20,100).transpose(0,2,3,1).reshape(-1,100,len(sel))
            out[0].append(v[:,:,:ne].std(axis=1))
            out[1].append(np.median(v[:,:,ne:ne+nf],axis=1))
            gg=v[:,:,ne+nf:];out[2].append(np.median(gg,axis=1))
            # per-bin robust ACC variation; not velocity, normalized afterward
            out[3].append((np.quantile(gg,.9,axis=1)-np.quantile(gg,.1,axis=1))*20)
    return tuple(np.concatenate(q) for q in out),fields[0],nr

def select(entries):
    return [x['path'][:-len('_emg.bdf')] for x in sorted((a for a in entries if a['path'].startswith('sub-db2') and a['path'].endswith('task-exerciseD_emg.bdf')),key=lambda x:(x['size'],x['path']))[:3]]

def one_record(root,pre):
    P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'))
    ids=lambda s:[i for i,v in enumerate(ch) if v['name'].startswith(s) and v['status']=='good']
    emg,force,glove=(ids(s) for s in ('EMG','FORCE','ACC'))
    if len(emg)!=12 or len(force)!=6 or len(glove)!=36:raise ValueError('channel counts')
    (ex,fx,gx,gv),names,seconds=bdf_bins(P('_emg.bdf'),emg,force,glove)
    meta=json.loads(P('_emg.json').read_text())
    if names!=[q['name'] for q in ch] or meta['SamplingFrequency']!=2000 or not all(np.isfinite(q).all() for q in (ex,fx,gx,gv)):raise ValueError('metadata')
    events=m.table(P('_events.tsv'))
    if any(float(q['onset'])<0 or float(q['onset'])+float(q['duration'])>seconds+.001 for q in events):raise ValueError('event bounds')
    edges=[int(len(ex)*f) for f in (0,.4,.55,.7,.85,1)]
    a,b,fv=ranges(fx,edges[1]);f=force_level(fx,a,b,fv)
    gs=np.quantile(gx[:edges[1]],.95,axis=0)-np.quantile(gx[:edges[1]],.05,axis=0);ge=np.arange(36)<18;ga=ge&(gs>1e-12);gb=~ge&(gs>1e-12)
    if min(ga.sum(),gb.sum())<3:raise ValueError('ACC valid channels')
    gA=mm.top3(gv[:,ga]/gs[ga]);gB=mm.top3(gv[:,gb]/gs[gb])
    ref=np.quantile(ex[:edges[1]],.2,axis=0);ve=ref>0
    if ve.sum()<3:raise ValueError('EMG reference')
    ex=ex[:,ve]/ref[ve];parts=[];locks=[]
    for lo,hi in zip(edges,edges[1:]):
        x=ex[lo:hi];ff=f[lo:hi];g=gA[lo:hi];bv=gB[lo:hi];n=len(x)
        # same held-out ACC B reference for all methods
        bds=[m.detect_speed(bv,*h) for h in ((.1,.5),(.15,.75),(.2,1.))]
        rr,ri,_=o.consensus_slots(n*50,bds)
        sf=(g<=.1)&(ff>=.3);runs=np.diff(np.r_[False,sf,False].astype(int));starts=np.flatnonzero(runs==1);ends=np.flatnonzero(runs==-1)
        p={'start_bin':lo,'end_bin':hi,'B_counts':o.tally(rr),'B_onsets':len(ri),'low_ACC_variation_bins':int((g<=.1).sum()),'low_ACC_high_force_bins':int(sf.sum()),'low_ACC_high_force_runs_ge500ms':int(((ends-starts)>=10).sum()),'methods':{}}
        l={'B_rows':rr,'B_intervals':ri,'methods':{}}
        for method in ('rolling','guarded','conditional','channel_force'):
            p['methods'][method]={};l['methods'][method]={}
            for st,xg in {'none':x,'step':x*np.where(np.arange(n)<n//2,1.,4.)[:,None],'focal':x*np.where((np.arange(n)[:,None]>=n//2)&(np.arange(x.shape[1])[None,:]<3),4.,1.),'ramp':x*np.linspace(.5,2.,n)[:,None]}.items():
                ds,diag=channel_detect_all(xg,ff,g) if method=='channel_force' else br.detect_method(xg,g,method)
                er,ei,_=o.consensus_slots(n*50,ds);cmp,_=mm.comparison(er,rr,ei,ri)
                z={'counts':o.tally(er),'onsets':len(ei),'B_comparison':cmp,'diagnostics':diag}
                if st!='none':
                    old=l['methods'][method]['none'];z['self_comparison']=d.compare(old['rows'],er,old['intervals'],ei)
                p['methods'][method][st]=z;l['methods'][method][st]={'rows':er,'intervals':ei}
        parts.append(p);locks.append(l)
    return {'run':pre,'seconds':seconds,'emg_channels':int(ve.sum()),'force_channels':int(fv.sum()),'conditioning_ACC_channels':int(ga.sum()),'heldout_ACC_channels':int(gb.sum()),'events':len(events),'parts':parts},{'run':pre,'parts':locks}

def run(root,manifest):
    entries=json.loads(manifest.read_text());pres=select(entries)
    names=['README.md','LICENSE','dataset_description.json']+[a['path'] for a in entries if any(a['path'].startswith(p+'_') for p in pres)]
    assets=m.verified(root,manifest,names);res=[];locks=[]
    for p in pres:
        a,b=one_record(root,p);res.append(a);locks.append(b);print('verified analyzed',p,flush=True)
    return {'dataset':'nm001298','version':'v1.0.2','invasive':False,'movement_proxy':'ACC variation, not kinematics','assets':assets,'manifest_sha256':digest(manifest),'synthetic':synthetic(),'records':res},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.root/'manifest-source.json');a.lock.write_text(json.dumps(l,indent=2)+'\n')
    deps=[Path(__file__),ROOT/'neuroimplant/baseline_recovery.py',ROOT/'neuroimplant/drift_labels.py',ROOT/'neuroimplant/multimodal_labels.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'docs/v230-protocol.md']
    a.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in deps},'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
