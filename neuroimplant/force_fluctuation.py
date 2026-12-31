"""Research-only fluctuation-tolerant force proxies and multi-scale risk evidence (v2.6)."""
import argparse,json,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from . import force_reengagement as q,force_phases as p,force_drift as fd,motion_alignment as m,intent_evidence as ie,temporal as t,fewshot as f,sequential as s,calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
REST,HOLD,TARGET,RELEASE,UNKNOWN,CHANGE=q.REST,q.HOLD,q.TARGET,q.RELEASE,q.UNKNOWN,q.CHANGE
ALPHA=.05/(16*2*2*32)
PRIOR250='8b73d0a1ce31dd4b107585adc0a2f9925f444703c462254b38a7f855ff7260b0'
SCALES=(5,10,25)

def mad(x,axis=None):
    med=np.median(x,axis=axis,keepdims=True)
    return 1.4826*np.median(np.abs(x-med),axis=axis)

def noise_fit(x):
    x=np.asarray(x,float)
    if len(x)<3:return None
    a=sliding_window_view(x,3);ok=np.isfinite(a).all(1)&(a.max(1)<=.12)
    if ok.sum()<20:return None
    v=max(.005,float(mad(a[ok,2]-2*a[ok,1]+a[ok,0])/np.sqrt(6)))
    return v

def window_stats(x,idx,fit):
    """Vectorized local metrics for each requested 17-bin window, no cross-boundary or NaN support."""
    x=np.asarray(x,float);idx=np.asarray(idx,int);n=len(idx)
    out={k:np.zeros(n,bool) for k in ('valid','ongoing','stable','rising','falling','low','fluctuating','quiet')}
    out.update({k:np.full(n,np.nan) for k in ('median','sigma','span','delta')})
    inside=(idx-10>=0)&(idx+7<=len(x))
    if len(x)<17 or not inside.any():return out
    ids=np.flatnonzero(inside);w=sliding_window_view(x,17)[idx[ids]-10];finite=np.isfinite(w).all(1)
    ids=ids[finite];w=w[finite]
    if not len(ids):return out
    out['quiet'][ids]=(w<=.10).all(1)
    if fit is None or not np.isfinite(fit) or fit>.045:return out
    sigma=np.maximum(fit,mad(np.diff(w,n=2,axis=1),axis=1)/np.sqrt(6))
    md=np.median(w,axis=1);span=np.quantile(w,.9,axis=1)-np.quantile(w,.1,axis=1);delta=np.median(w[:,-6:],axis=1)-np.median(w[:,:6],axis=1)
    good=(sigma<=.045)&(np.max(abs(np.diff(w,axis=1)),axis=1)<=np.minimum(.25,.10+8*sigma))
    ongoing=(md>=.20)&(np.quantile(w,.1,axis=1)>=.12)&((w>=.15).mean(1)>=.8)
    stable=good&ongoing&(span<=np.minimum(.23,.085+.12*md+4*sigma))&(abs(delta)<=np.minimum(.14,.05+.08*md+2*sigma))
    for k,v in {'valid':good,'ongoing':good&ongoing,'stable':stable,'rising':good&ongoing&(delta>=np.maximum(.15,5*sigma)),
                'falling':good&ongoing&(delta<=-np.maximum(.15,5*sigma)),'low':stable&(md<.5),
                'fluctuating':stable&(np.ptp(w,axis=1)>.08),'median':md,'sigma':sigma,'span':span,'delta':delta}.items():out[k][ids]=v
    return out

def paired_agreement(x,z,idx):
    out=np.zeros(len(idx),bool);inside=(idx>=10)&(idx+7<=len(x))
    if len(x)<17 or not inside.any():return out
    ids=np.flatnonzero(inside);a=sliding_window_view(x,17)[idx[ids]-10];b=sliding_window_view(z,17)[idx[ids]-10]
    fin=np.isfinite(a).all(1)&np.isfinite(b).all(1)
    ids=ids[fin];a=a[fin];b=b[fin]
    if len(ids):
        d=abs(a-b);out[ids]=(np.median(d,axis=1)<=.12)&(np.quantile(d,.9,axis=1)<=.20)
    return out

def annotate(x,z,old,refs):
    idx=np.asarray([v['deadline']//50 for v in old['recovered_rows']],int);N=len(idx)
    intervals=[tuple(v) for k in ('raw_intervals','clean_intervals','release_intervals') for v in old[k]]
    avail=(idx>=10)&(idx+7<=len(x))
    noevent=np.array([not q.blocked(int(i)-10,int(i)+7,intervals) for i in idx],bool)
    raw=np.array([v['category'] for v in old['raw_rows']],int);clean=np.array([v['category'] for v in old['clean_rows']],int)
    orig=np.array([v['category'] for v in old['recovered_rows']],int)
    avail &= noevent&np.isin(raw,[HOLD,UNKNOWN])&np.isin(clean,[HOLD,UNKNOWN])&np.isin(orig,[HOLD,UNKNOWN])
    xs=[window_stats(x[:,j],idx,a) for j,(a,b) in enumerate(refs)];zs=[window_stats(z[:,j],idx,b) for j,(a,b) in enumerate(refs)]
    flags=np.zeros((N,len(refs)),int);lev=np.zeros((N,len(refs)),bool);fluc=lev.copy()
    for j,(a,b) in enumerate(zip(xs,zs)):
        other=np.ones(N,bool)
        for k in range(len(refs)):
            if j!=k:other &= xs[k]['quiet']&zs[k]['quiet']
        ok=avail&other&paired_agreement(x[:,j],z[:,j],idx)
        flags[ok&a['stable']&b['stable'],j]=1
        flags[ok&a['rising']&b['rising'],j]=2
        flags[ok&a['falling']&b['falling'],j]=-2
        lev[:,j]=a['low']&b['low'];fluc[:,j]=a['fluctuating']|b['fluctuating']
    out=[];episodes=[]
    for i,o in enumerate(old['recovered_rows']):
        v=dict(o);v.update(change=False,level=None,pair=None,change_direction=None,fluctuating=False)
        if v['category'] in (HOLD,UNKNOWN):
            v.update(category=UNKNOWN,interval=None)
            hits=np.flatnonzero(flags[i])
            if len(hits)==1:
                j=int(hits[0]);c=int(flags[i,j])
                if c==1:v.update(category=HOLD,pair=j,level='low' if lev[i,j] else 'high_or_mixed',fluctuating=bool(fluc[i,j]))
                else:
                    d=1 if c==2 else -1;v.update(change=True,pair=j,change_direction=d)
                    if episodes and episodes[-1]['pair']==j and episodes[-1]['direction']==d and episodes[-1]['end_deadline']+200==v['deadline']:episodes[-1]['end_deadline']=v['deadline'];episodes[-1]['slots']+=1
                    else:episodes.append({'pair':j,'direction':d,'start_deadline':v['deadline'],'end_deadline':v['deadline'],'slots':1})
        out.append(v)
    assert all(a['category']==b['category'] and a['interval']==b['interval'] for a,b in zip(out,old['recovered_rows']) if b['category'] in (REST,TARGET,RELEASE))
    return out,episodes

def blocks(parts,n):
    g=[];off=0;short=0
    for part in parts:
        k=len(part);g.extend((np.arange(k)//n+off).tolist());off+=(k+n-1)//n;short+=int(k%n!=0)
    return np.asarray(g,int),short

def multis(y,parts,score,th):
    out={};short={}
    for n in SCALES:
        g,sh=blocks(parts,n);d=q.measure(y,g,score,th)
        if n==5:out.update({k:v for k,v in d.items() if k.startswith('slot_')})
        out.update({f'block{n//5}s_'+k[6:]:v for k,v in d.items() if k.startswith('event_')});short[str(n//5)]=sh
    return out,short

def bounds(d):
    return {k:(f.bounds({'recall':v},ALPHA)['recall'] if k.endswith('recall') else f.bounds({'risk':v},ALPHA)['risk']) for k,v in d.items()}

def dependence(parts,score,th):
    """Within-partition only lag-pairs of block errors. Constant series have no estimate."""
    arr=[];pos=0;N=0
    for part in parts:
        y=q.labels(part);v=(score[pos:pos+len(y)]>0)&(score[pos:pos+len(y)]>=th)&(y!=TARGET);pos+=len(y)
        b=np.array([bool(v[i:i+5].any()) for i in range(0,len(v),5)],float)
        N+=len(b)
        if len(b)>=20 and b.std()>0:arr.append(b)
    if not arr:return {'total_blocks':N,'eligible_blocks':0,'eligible_partitions':0,'rho':[],'ess_diagnostic':None}
    rho=[]
    for lag in range(1,6):
        num=den=0.
        for v in arr:
            z=(v-v.mean())/v.std();n=len(z)-lag
            num+=float(np.dot(z[:-lag],z[lag:]));den+=n
        r=num/den
        if r<=0:break
        rho.append(float(min(1.,r)))
    n=sum(map(len,arr));return {'total_blocks':N,'eligible_blocks':n,'eligible_partitions':len(arr),'rho':rho,'ess_diagnostic':float(n/(1+2*sum(rho)))}

def clusters(group):
    result=defaultdict(set)
    for sp,part in group:
        y=q.labels(part['new_rows']);key=str(sp['file'])
        for nm,z in [('all',np.ones(len(y),bool)),('negative',y!=TARGET),('rest',y==REST),('hold',y==HOLD),('release',y==RELEASE),('unknown',np.isin(y,[UNKNOWN,CHANGE])),('change',y==CHANGE),('recall',y==TARGET)]:
            if z.any():result[nm].add(key)
    return {k:len(result[k]) for k in ('all','negative','rest','hold','release','unknown','change','recall')}

def risk_eval(ys,pp,scores):
    g,_=blocks(pp[2],5);pol=q.tune(ys[2],g,scores[2],True);th=pol['threshold'] if pol['feasible'] else 2.
    au,short=multis(ys[3],pp[3],scores[3],th);lim=bounds(au)
    core={k:v for k,v in lim.items() if k.startswith(('slot_','block1s_'))}
    gate=bool(pol['feasible'] and all(au[k][1]>0 for k in core) and all(v>=s.RECALL if k.endswith('recall') else v<=s.BUDGET for k,v in core.items()))
    test,sh=multis(ys[4],pp[4],scores[4],th);diag,_=multis(ys[4],pp[4],scores[4],pol['threshold'])
    return {'policy':pol,'audit':au,'audit_bounds':lim,'gate':gate,'test':test,'diagnostic_test':diag,
            'audit_shortfall':{k:max(0,cal.zero_needed(s.BUDGET,ALPHA)-n) for k,(_,n) in au.items() if not k.endswith('recall')},
            'audit_dependence':dependence(pp[3],scores[3],th),'test_diagnostic_dependence':dependence(pp[4],scores[4],pol['threshold']),
            'partial_audit':short,'partial_test':sh}

def eval_folds(folds):
    pp=[[v['new_rows'] for _,v in g] for g in folds];old=[[v['recovered_rows'] for _,v in g] for g in folds]
    flat=lambda z:[[v for row in l for v in row] for l in z]
    nr,orr=flat(pp),flat(old);oldg=p.phase_gate(orr);newg=p.phase_gate(nr);ys=[q.labels(v) for v in nr]
    counts=[multis(y,part,np.zeros(len(y)),2.) for y,part in zip(ys,pp)]
    result={'old_gate':oldg,'new_gate':newg,'candidate_counts':[c[0] for c in counts],'partial_blocks':[c[1] for c in counts],
            'run_clusters':[clusters(g) for g in folds],'models':{}}
    if not (oldg['passed'] or newg['passed']):return result
    xx=[np.vstack([p.features(sp,v) for sp,v in g if v['recovered_rows']]) for g in folds];X=np.vstack(xx[:2])
    for name,enable,rows in [('old_binary',oldg['passed'],orr),('adaptive_binary',newg['passed'],nr)]:
        if not enable:continue
        y=q.labels(rows[0]+rows[1]);ok=np.isin(y,[REST,HOLD,RELEASE,TARGET])
        model=ie.model(X[ok],(y[ok]==TARGET).astype(int));scores=[t.predict(model,v,(1,0))[:,0] for v in xx]
        result['models'][name]=risk_eval(ys,pp,scores)
    return result

def synthetic():
    rng=np.random.default_rng(260);n=100;idx=np.array([50]);i=np.arange(n)
    ripple=lambda base:base+.055*np.sin(i*2*np.pi/11)+rng.normal(0,.005,n)
    low=ripple(.30);high=ripple(.60);ramp=np.clip(.20+(i-35)*.018,.2,.8);step=np.where(i<50,.30,.70)
    gap=low.copy();gap[48]=np.nan;burst=low.copy();burst[48:51]+=.7
    cases={'low':(low,low),'high':(high,high),'ramp':(ramp,ramp),'step':(step,step),'quiet':(np.zeros(n),np.zeros(n)),
           'missing':(gap,gap),'burst':(burst,burst),'disagreement':(low,high),'both_hands':(np.c_[low,high],np.c_[low,high])}
    out={}
    for name,(x,z) in cases.items():
        if x.ndim==1:x=x[:,None];z=z[:,None]
        old={'raw_rows':[{'category':UNKNOWN,'deadline':2500,'interval':None}],'clean_rows':[{'category':UNKNOWN,'deadline':2500,'interval':None}],
             'recovered_rows':[{'category':UNKNOWN,'deadline':2500,'interval':None}],'raw_intervals':[],'clean_intervals':[],'release_intervals':[]}
        row,_=annotate(x,z,old,[(.005,.005)]*x.shape[1]);out[name]=row[0]
    return out

def invasive(root,prior240,prior250):
    if digest(prior240)!=q.PRIOR or digest(prior250)!=PRIOR250:raise ValueError('prior lock mismatch')
    old={v['run']:v['parts'] for v in json.loads(prior240.read_text())};old25={v['run']:v['parts'] for v in json.loads(prior250.read_text())['invasive']}
    manifest=root/'manifest-source.json';ent=json.loads(manifest.read_text());anchors,pres=p.primary_order(ent)
    assets=m.verified(root,manifest,[a['path'] for a in ent if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(v+'_') for v in pres)])
    rows=[];locks=[];groups=defaultdict(list)
    for pre in pres:
        info,lk,sp=p.one_record(root,pre);parts=lk['parts'];assert json.loads(json.dumps(parts))==old[pre]
        x,z=q.force_pairs(root,pre,sp,parts);fit=parts[0]['end_bin'];refs=[(noise_fit(x[:fit,j]),noise_fit(z[:fit,j])) for j in range(x.shape[1])]
        sm=[];np0=[]
        for k,v in enumerate(parts):
            a,b=v['start_bin'],v['end_bin'];nr,ep=annotate(x[a:b],z[a:b],v,refs)
            oldr=v['recovered_rows'];old2=old25[pre][k]['new_rows']
            assert len(old2)==len(nr) and all(a['category']==b['category'] for a,b in zip(old2,nr) if a['category'] in (REST,TARGET,RELEASE))
            sm.append({'v240':p.tally(oldr),'v250':p.tally(old2),'v260':p.tally(nr),'recovered_from_v240_unknown':sum(a['category']==UNKNOWN and b['category']==HOLD for a,b in zip(oldr,nr)),
             'lost_v240_hold':sum(a['category']==HOLD and b['category']!=HOLD for a,b in zip(oldr,nr)),'low_hold':sum(v['level']=='low' for v in nr),
             'fluctuating_hold':sum(v['fluctuating'] for v in nr),'change_slots':sum(v['change'] for v in nr),'change_episodes':len(ep)})
            np0.append(v|{'new_rows':nr,'change_episodes':ep})
        item={'run':pre,'subject':info['subject'],'hemisphere':info['hemisphere'],'seconds':info['seconds'],'anchor':pre in anchors,'noise_refs':refs,'parts':sm,
              'old_gate':p.phase_gate([v['recovered_rows'] for v in np0]),'new_gate':p.phase_gate([v['new_rows'] for v in np0]),'evaluation':None}
        if pre in anchors:item['evaluation']=eval_folds([[(sp,v)] for v in np0])
        groups[info['subject']].append((item,{'parts':np0},sp));rows.append(item)
        locks.append({'run':pre,'parts':[{'start_bin':v['start_bin'],'end_bin':v['end_bin'],'new_rows':v['new_rows'],'change_episodes':v['change_episodes']} for v in np0]})
        print('verified',pre,item['new_gate']['passed'],flush=True)
    cross={}
    for su,vals in sorted(groups.items()):
        g=p.choose_group(vals)
        if g is None:cross[su]={'eligible':False};continue
        a=g[0];cut=1+(len(g)-1)//2;aud=g[1:cut];test=g[cut:]
        folds=[[(a[2],a[1]['parts'][i])] for i in range(3)]+[[(z0[2],v) for z0 in g0 for v in z0[1]['parts'][1:]] for g0 in (aud,test)]
        cross[su]={'eligible':True,'source':a[0]['run'],'audit_runs':[z0[0]['run'] for z0 in aud],'test_runs':[z0[0]['run'] for z0 in test],'evaluation':eval_folds(folds)}
    return {'dataset':'nm000405','assets':assets,'alpha':ALPHA,'nominal_independent_zero_error_n':cal.zero_needed(s.BUDGET,ALPHA),'runs':rows,'cross':cross,'synthetic':synthetic()},locks

def read_bdf(path,channels,duration):
    """Verified BDF calibration, 24-bit signed records; crop documented duration before aggregation."""
    with path.open('rb') as f0:
        h=f0.read(256);assert h[:8]==b'\xffBIOSEMI';n=int(h[252:256]);nr=int(h[236:244]);secs=float(h[244:252]);hs=int(h[184:192]);ext=f0.read(n*256)
        assert hs==256+n*256 and nr>0 and secs==1
        fields=[];i=0
        for k in (16,80,8,8,8,8,8,80,8,32):
            fields.append([ext[i+j*k:i+(j+1)*k].decode('ascii').strip() for j in range(n)]);i+=k*n
        n_signal=len(channels);ns=np.asarray(fields[8],int)
        assert n==n_signal+1 and fields[0][:-1]==[v['name'] for v in channels] and fields[0][-1]=='BDF Annotations' and np.all(ns[:-1]==1000) and ns[-1]>0
        pmin,pmax,dmin,dmax=(np.asarray(fields[k][:-1],float) for k in (3,4,5,6));assert np.all(pmax>pmin)&np.all(dmax>dmin)
        assert path.stat().st_size==hs+nr*int(ns.sum())*3
        bytes0=np.frombuffer(f0.read(),np.uint8).reshape(nr,int(ns.sum())*3)[:,:n_signal*1000*3].reshape(nr,n_signal,1000,3).astype(np.int32)
        val=bytes0[...,0]+(bytes0[...,1]<<8)+(bytes0[...,2]<<16);val=np.where(val>=2**23,val-2**24,val)
        assert np.all(val>=dmin[None,:,None]) and np.all(val<=dmax[None,:,None])
        val=(val-dmin[None,:,None])*(pmax-pmin)[None,:,None]/(dmax-dmin)[None,:,None]+pmin[None,:,None]
        samples=int(float(duration)*1000+1e-6);assert 0<=nr*1000-samples<1500
        val=val.transpose(0,2,1).reshape(-1,n_signal)[:samples];n0=len(val)//50
        v=val[:n0*50].reshape(n0,50,n_signal)
        return v,{'header_seconds':nr,'documented_seconds':float(duration),'used_bins':n0,'header_units':fields[2]}

def trial_bins(events,n):
    """Markers are used to exclude discontinuities, never to assign force or EMG labels."""
    ids=np.full(n,-1,int);start=None;count=unmatched=0;last=-1
    for v in events:
        sample=int(v['sample']);assert sample>=last and abs(float(v['onset'])*1000-sample)<1e-3;last=sample
        if v['trial_type']=='trial_start':
            if start is not None:unmatched+=1
            start=sample
        elif v['trial_type']=='trial_stop':
            if start is None:unmatched+=1;continue
            a=(start+49)//50+1;b=min(n,sample//50-1)
            if a<b:ids[a:b]=count
            count+=1;start=None
    if start is not None:unmatched+=1
    return ids,count,unmatched

def external(root):
    manifest=root/'manifest-source.json';ent=json.loads(manifest.read_text());pres=sorted(a['path'][:-len('_emg.bdf')] for a in ent if 'task-forcecontrol' in a['path'] and a['path'].endswith('_emg.bdf'))
    assert len(pres)==3 and len({v.split('/')[0] for v in pres})==3
    paths=[a['path'] for a in ent if a['path'] in ('README.md','dataset_description.json') or any(a['path'].startswith(v+'_') for v in pres)]
    assets=m.verified(root,manifest,paths);records=[];locks=[]
    for pre in pres:
        P=lambda x:root/'raw'/(pre+x);ch=m.table(P('_channels.tsv'));meta=json.loads(P('_emg.json').read_text())
        em=[i for i,v in enumerate(ch) if v['type']=='EMG' and v['status']=='good'];fx=[next(i for i,v in enumerate(ch) if v['name']==nm and v['status']=='good') for nm in ('Fx','Fy','Fz')]
        assert len(em)==13 and meta['EMGChannelCount']==13 and meta['SamplingFrequency']==1000
        v,di=read_bdf(P('_emg.bdf'),ch,meta['RecordingDuration']);e=v[:,:,em].std(1);forces=np.median(v[:,:,fx],axis=1)
        fit=int(len(v)*.4);trial,complete,unmatched=trial_bins(m.table(P('_events.tsv')),len(v));good=trial[:fit]>=0
        assert good.sum()>=20
        a,b,valid=fd.ranges(forces[:fit][good],int(good.sum()));er=np.quantile(e[:fit][good],.2,axis=0);ev=er>0;assert ev.sum()>=2
        norm=np.full_like(forces,np.nan);norm[:,valid]=np.maximum(0,(abs(forces[:,valid])-a[valid])/b[valid]);norm[trial<0]=np.nan
        ee=e[:,ev]/er[ev];E=ee[fit:];idx0=np.arange(20,len(E)-6,4);ts=trial[fit:]
        idx=np.array([i for i in idx0 if ts[i-20]>=0 and np.all(ts[i-20:i+7]==ts[i-20])],int)
        ew=sliding_window_view(E,17,axis=0)[idx-10].transpose(0,2,1);support=(np.median(ew,axis=1)>=1.5).sum(1)>=2
        bef=np.median(ew[:,:6],axis=1);aft=np.median(ew[:,-6:],axis=1);active=((bef>=1.5).sum(1)>=2)&((aft>=1.5).sum(1)>=2);rat=aft/np.maximum(bef,1e-12)
        inc=active&((rat>=1.2).sum(1)>=2);dec=active&((rat<=1/1.2).sum(1)>=2)
        all_old=np.zeros(len(idx),bool);all_new=all_old.copy();res=[];axislocks=[]
        for j in range(3):
            ref=noise_fit(norm[:fit,j]);x=norm[fit:,j];eng,_=q.engagement(x);old=np.asarray([q.support(eng,int(k)-20,int(k)+7) and q.plateau(x[k-20:k+7]) for k in idx])
            st=window_stats(x,idx,ref);new=st['stable'];rise=st['rising'];fall=st['falling'];all_old|=old;all_new|=new
            oldlow=old&np.array([np.median(x[k-20:k+7])<.5 for k in idx])
            res.append({'axis':ch[fx[j]]['name'],'fit_noise':ref,'old':int(old.sum()),'old_supported':int((old&support).sum()),'old_low':int(oldlow.sum()),'old_low_supported':int((oldlow&support).sum()),
                        'new':int(new.sum()),'new_supported':int((new&support).sum()),'new_low':int(st['low'].sum()),'new_low_supported':int((st['low']&support).sum()),
                        'shared':int((old&new).sum()),'new_only':int((new&~old).sum()),'new_fluctuating':int(st['fluctuating'].sum()),'adjustment_slots':int((rise|fall).sum()),'adjustment_supported':int(((rise&inc)|(fall&dec)).sum())})
            axislocks.append({'axis':j,'rows':[{'deadline':int(k*50),'old':bool(o),'new':bool(n),'low':bool(l),'change':int(r)-int(f0),'emg':bool(emg),'emg_change':bool((r and up) or (f0 and dn))} for k,o,n,l,r,f0,emg,up,dn in zip(idx,old,new,st['low'],rise,fall,support,inc,dec)]})
        records.append({'run':pre,'read':di,'force_units':[ch[i]['units'] for i in fx],'fit_bins':fit,'valid_emg':int(ev.sum()),'grid':len(idx),'grid_before_boundary_filter':len(idx0),'complete_trials':complete,'unmatched_markers':unmatched,'emg_supported_grid':int(support.sum()),'axis_results':res,
                        'unique_old':int(all_old.sum()),'unique_old_supported':int((all_old&support).sum()),'unique_new':int(all_new.sum()),'unique_new_supported':int((all_new&support).sum())})
        locks.append({'run':pre,'axes':axislocks});print('external',pre,flush=True)
    return {'dataset':'nm001093','version':'v1.0.1','assets':assets,'records':records,'invasive':False},locks

def main():
    arg=argparse.ArgumentParser();arg.add_argument('--root',type=Path,required=True);arg.add_argument('--prior240',type=Path,required=True);arg.add_argument('--prior250',type=Path,required=True);arg.add_argument('--external',type=Path,required=True);arg.add_argument('--lock',type=Path,required=True);arg.add_argument('--output',type=Path,required=True);a=arg.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,lk=invasive(a.root,a.prior240,a.prior250);ex,exlk=external(a.external)
    a.lock.write_text(json.dumps({'invasive':lk,'external':exlk},indent=2)+'\n')
    paths=[Path(__file__),ROOT/'neuroimplant/force_reengagement.py',ROOT/'neuroimplant/force_phases.py',ROOT/'docs/v260-protocol.md']
    a.output.write_text(json.dumps({'seal':{str(v.relative_to(ROOT)):digest(v) for v in paths},'prior240_sha256':digest(a.prior240),'prior250_sha256':digest(a.prior250),'lock_sha256':digest(a.lock),'invasive':z,'external':ex},indent=2)+'\n')
if __name__=='__main__':main()
