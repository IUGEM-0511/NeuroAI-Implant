"""Offline uncertainty-aware low-force proxies (v2.7). Never a command generator."""
import argparse,json
from collections import defaultdict
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from . import force_fluctuation as v,force_reengagement as q,force_phases as p,force_drift as fd,motion_alignment as m,intent_evidence as ie,temporal as t,sequential as s,calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
REST,HOLD,TARGET,RELEASE,UNKNOWN,CHANGE=v.REST,v.HOLD,v.TARGET,v.RELEASE,v.UNKNOWN,v.CHANGE
METHODS=('fixed17','fixed27','adaptive17','adaptive27')
PRIMARY='adaptive17'
PRIOR260='76362f5f0bbfa507aa6c723d1d0cb92447621628fe49e99d93e4ab378ff47b55'

def quiet_blocks(x):
    x=np.asarray(x,float)
    if x.ndim==1:x=x[:,None]
    b=x[:len(x)//20*20].reshape(-1,20,x.shape[1])
    if not len(b):return b,np.zeros(0,bool)
    ok=np.isfinite(b).all((1,2))&(b<=.10).all((1,2))
    hi,lo=np.quantile(b,[.9,.1],axis=1);ok&=((hi-lo)<=.03).all(1)
    return b,ok

def fit_baseline(x):
    b,ok=quiet_blocks(x)
    n=int(ok.sum())
    if n<3:return None,n
    u=b[ok].reshape(-1,b.shape[-1]);return (np.median(u,axis=0),np.quantile(u,.9,axis=0)),n

def local_refs(x,idx,left,fit):
    """Reference for the support start, never from current/future force."""
    x=np.asarray(x,float)
    if x.ndim==1:x=x[:,None]
    idx=np.asarray(idx,int);n=len(idx);c=x.shape[1]
    upper=np.full((n,c),np.nan);state=np.zeros(n,np.int8) # 0 unavailable, 1 fallback, 2 recent, 3 incompatible
    if fit is None:return upper,state
    med,hi=fit;state[:]=1;upper[:]=hi+.02
    b,ok=quiet_blocks(x);valid=np.flatnonzero(ok)
    if len(valid):
        ends=(valid+1)*20
        start=idx-left;loc=np.searchsorted(ends,start,side='right')-1
        missing=np.r_[0,np.cumsum(~np.isfinite(x).all(1))]
        ids=np.flatnonzero((loc>=0)&(start>=0)&(start<=len(x)))
        if len(ids):
            e=ends[loc[ids]];age=start[ids]-e
            g=(age<=200)&(missing[start[ids]]==missing[e]);ids=ids[g];age=age[g]
            if len(ids):
                recent=b[valid[loc[ids]]];md=np.median(recent,axis=1);h=np.quantile(recent,.9,axis=1)
                good=(abs(md-med)<=.04+1e-12).all(1)
                upper[ids]=np.maximum(hi,h)+.005+.001*(age[:,None]*.05)
                state[ids]=np.where(good,2,3)
                upper[ids[~good]]=np.nan
    bad=(upper>.12).any(1);upper[bad]=np.nan;state[bad]=3
    return upper,state

def metrics(x,idx,fit,left,upper=None):
    """Fixed-17 exactly reproduces v2.6; adaptive changes ongoing threshold only."""
    x=np.asarray(x,float);idx=np.asarray(idx,int);n=len(idx);width=left+7
    out={k:np.zeros(n,bool) for k in ('valid','ongoing','stable','rising','falling','low','fluctuating','quiet')}
    inside=(idx>=left)&(idx+7<=len(x))
    if len(x)<width or not inside.any():return out
    ids=np.flatnonzero(inside);w=sliding_window_view(x,width)[idx[ids]-left];finite=np.isfinite(w).all(1)
    ids=ids[finite];w=w[finite]
    if not len(ids):return out
    out['quiet'][ids]=(w<=.10).all(1)
    if fit is None or not np.isfinite(fit) or fit>.045:return out
    sigma=np.maximum(fit,v.mad(np.diff(w,n=2,axis=1),axis=1)/np.sqrt(6))
    md=np.median(w,axis=1);q10,q90=np.quantile(w,[.1,.9],axis=1);span=q90-q10;delta=np.median(w[:,-6:],axis=1)-np.median(w[:,:6],axis=1)
    good=(sigma<=.045)&(np.max(abs(np.diff(w,axis=1)),axis=1)<=np.minimum(.25,.10+8*sigma))
    if upper is None:ongoing=(md>=.20)&(q10>=.12)&((w>=.15).mean(1)>=.8)
    else:
        u=upper[ids];ongoing=(md>=np.maximum.reduce([np.full(len(u),.12),u+.055,u+4*sigma]))&(q10>=np.maximum.reduce([np.full(len(u),.075),u+.025,u+2*sigma]))&((w>=np.maximum.reduce([np.full(len(u),.09),u+.035,u+3*sigma])[:,None]).mean(1)>=.8)
        good&=np.isfinite(u)
    stable=good&ongoing&(span<=np.minimum(.23,.085+.12*md+4*sigma))&(abs(delta)<=np.minimum(.14,.05+.08*md+2*sigma))
    for k,a in {'valid':good,'ongoing':good&ongoing,'stable':stable,'rising':good&ongoing&(delta>=np.maximum(.15,5*sigma)),
              'falling':good&ongoing&(delta<=-np.maximum(.15,5*sigma)),'low':stable&(md<.5),'fluctuating':stable&(np.ptp(w,axis=1)>.08)}.items():out[k][ids]=a
    return out

def agreement(x,z,idx,left):
    ans=np.zeros(len(idx),bool);ids=np.flatnonzero((idx>=left)&(idx+7<=len(x)));width=left+7
    if len(x)<width or not len(ids):return ans
    a=sliding_window_view(x,width)[idx[ids]-left];b=sliding_window_view(z,width)[idx[ids]-left]
    ok=np.isfinite(a).all(1)&np.isfinite(b).all(1);ids=ids[ok];d=abs(a[ok]-b[ok])
    if len(ids):ans[ids]=(np.median(d,axis=1)<=.12)&(np.quantile(d,.9,axis=1)<=.20)
    return ans

def annotate(x,z,old,refs,baseline,method):
    left=10 if method.endswith('17') else 20;adaptive=method.startswith('adaptive')
    idx=np.array([r['deadline']//50 for r in old['recovered_rows']],int);n=len(idx)
    intervals=[tuple(w) for k in ('raw_intervals','clean_intervals','release_intervals') for w in old[k]]
    avail=(idx>=left)&(idx+7<=len(x))&np.array([not q.blocked(int(i)-left,int(i)+7,intervals) for i in idx],bool)
    for key in ('raw_rows','clean_rows','recovered_rows'):avail&=np.isin([r['category'] for r in old[key]],[HOLD,UNKNOWN])
    xs=[];zs=[];states=[]
    for j,(a,b) in enumerate(refs):
        u,st=local_refs(np.c_[x[:,j],z[:,j]],idx,left,baseline[j]) if adaptive else (None,np.zeros(n,np.int8))
        xs.append(metrics(x[:,j],idx,a,left,None if u is None else u[:,0]))
        zs.append(metrics(z[:,j],idx,b,left,None if u is None else u[:,1]));states.append(st)
    flags=np.zeros((n,len(refs)),int);lev=np.zeros_like(flags,bool);fluc=lev.copy()
    for j,(a,b) in enumerate(zip(xs,zs)):
        other=np.ones(n,bool)
        for k in range(len(refs)):
            if k!=j:other&=xs[k]['quiet']&zs[k]['quiet']
        ok=avail&other&agreement(x[:,j],z[:,j],idx,left)
        flags[ok&a['stable']&b['stable'],j]=1
        flags[ok&a['rising']&b['rising'],j]=2
        flags[ok&a['falling']&b['falling'],j]=-2
        lev[:,j]=a['low']&b['low'];fluc[:,j]=a['fluctuating']|b['fluctuating']
    rows=[];ep=[];accepted_refs=defaultdict(int)
    for i,o in enumerate(old['recovered_rows']):
        r=dict(o);r.update(change=False,level=None,pair=None,change_direction=None,fluctuating=False)
        if r['category'] in (HOLD,UNKNOWN):
            r.update(category=UNKNOWN,interval=None);hits=np.flatnonzero(flags[i])
            if len(hits)==1:
                j=int(hits[0]);c=int(flags[i,j])
                if c==1:
                    r.update(category=HOLD,pair=j,level='low' if lev[i,j] else 'high_or_mixed',fluctuating=bool(fluc[i,j]))
                    accepted_refs[str(states[j][i])]+=1
                else:
                    d=1 if c==2 else -1;r.update(change=True,pair=j,change_direction=d)
                    if ep and ep[-1]['pair']==j and ep[-1]['direction']==d and ep[-1]['end_deadline']+200==r['deadline']:
                        ep[-1]['end_deadline']=r['deadline'];ep[-1]['slots']+=1
                    else:ep.append({'pair':j,'direction':d,'start_deadline':r['deadline'],'end_deadline':r['deadline'],'slots':1})
        rows.append(r)
    assert all(a['category']==b['category'] and a['interval']==b['interval'] for a,b in zip(rows,old['recovered_rows']) if b['category'] in (REST,TARGET,RELEASE))
    opportunity={str(k):sum(int(((st==k)&avail).sum()) for st in states) for k in range(4)} if adaptive else {}
    return rows,ep,{'reference_opportunities':opportunity,'hold_reference':dict(accepted_refs)}

def summarize(rows,ep,old,common,diag):
    hold=np.array([r['category']==HOLD for r in rows],bool);low=np.array([r['level']=='low' for r in rows],bool);change=np.array([r['change'] for r in rows],bool);prev=np.array([r['category']==HOLD for r in old],bool)
    return {'counts':p.tally(rows),'low':int(low.sum()),'fluctuating':sum(r['fluctuating'] for r in rows),'changes':int(change.sum()),'episodes':len(ep),
            'gained_hold':int((hold&~prev).sum()),'lost_hold':int((prev&~hold).sum()),'grid':len(rows),'common_grid':int(common.sum()),
            'common_hold':int((hold&common).sum()),'common_low':int((low&common).sum()),'common_change':int((change&common).sum()),**diag}

def evaluate(folds):
    pp={name:[[d[name] for _,d in g] for g in folds] for name in ('fixed17',PRIMARY)}
    flat=lambda z:[[r for part in fold for r in part] for fold in z]
    rows={k:flat(x) for k,x in pp.items()};gates={k:p.phase_gate(a) for k,a in rows.items()}
    ys=[q.labels(x) for x in rows[PRIMARY]]
    primary=pp[PRIMARY];counts=[v.multis(y,a,np.zeros(len(y)),2.) for y,a in zip(ys,primary)]
    out={'phase_gates':gates,'counts':[c[0] for c in counts],'partial_blocks':[c[1] for c in counts],
         'clusters':[v.clusters([(sp,{'new_rows':d[PRIMARY]}) for sp,d in g]) for g in folds],'models':{}}
    if not any(g['passed'] for g in gates.values()):return out
    xx=[np.vstack([p.features(sp,d) for sp,d in g if d['recovered_rows']]) for g in folds];X=np.vstack(xx[:2])
    for name in ('fixed17',PRIMARY):
        if not gates[name]['passed']:continue
        y=q.labels(rows[name][0]+rows[name][1]);ok=np.isin(y,[REST,HOLD,RELEASE,TARGET])
        model=ie.model(X[ok],(y[ok]==TARGET).astype(int));scores=[t.predict(model,a,(1,0))[:,0] for a in xx]
        ev=v.risk_eval(ys,primary,scores);ev['released_test']=ev['test'] if ev['gate'] else {k:(0,n) for k,(_,n) in ev['test'].items()}
        out['models'][name]=ev
    return out

def invasive(root,prior240,prior250,prior260):
    if digest(prior240)!=q.PRIOR or digest(prior250)!=v.PRIOR250 or digest(prior260)!=PRIOR260:raise ValueError('prior lock mismatch')
    old={r['run']:r['parts'] for r in json.loads(prior240.read_text())};old25={r['run']:r['parts'] for r in json.loads(prior250.read_text())['invasive']}
    old26={r['run']:r['parts'] for r in json.loads(prior260.read_text())['invasive']}
    manifest=root/'manifest-source.json';ent=json.loads(manifest.read_text());anchors,pres=p.primary_order(ent)
    assets=m.verified(root,manifest,[a['path'] for a in ent if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(z+'_') for z in pres)])
    records=[];locks=[];groups=defaultdict(list)
    for pre in pres:
        info,lk,sp=p.one_record(root,pre);parts=lk['parts'];assert json.loads(json.dumps(parts))==old[pre]
        x,z=q.force_pairs(root,pre,sp,parts);fit=parts[0]['end_bin'];refs=[(v.noise_fit(x[:fit,j]),v.noise_fit(z[:fit,j])) for j in range(x.shape[1])]
        base=[fit_baseline(np.c_[x[:fit,j],z[:fit,j]]) for j in range(x.shape[1])]
        sm=[];newparts=[];locked=[]
        for k,d in enumerate(parts):
            a,b=d['start_bin'],d['end_bin'];oldr=old26[pre][k]['new_rows'];assert all(a0['category']==b0['category'] for a0,b0 in zip(old25[pre][k]['new_rows'],oldr) if a0['category'] in (REST,TARGET,RELEASE))
            idx=np.array([r['deadline']//50 for r in oldr]);common=(idx>=20)&(idx+7<=b-a)
            rr={};ss={};ee={}
            for name in METHODS:
                nr,ep,diag=annotate(x[a:b],z[a:b],d,refs,[h[0] for h in base],name)
                if name=='fixed17':assert json.loads(json.dumps(nr))==oldr and ep==old26[pre][k]['change_episodes'],(pre,k)
                rr[name]=nr;ee[name]=ep;ss[name]=summarize(nr,ep,oldr,common,diag)
            newparts.append(d|{'fixed17':rr['fixed17'],PRIMARY:rr[PRIMARY]})
            locked.append({'start_bin':a,'end_bin':b,'new_rows':rr[PRIMARY],'change_episodes':ee[PRIMARY],
                'ablation':{name:[[r['category'],r['level'],r['pair'],r['change_direction']] for r in rr[name]] for name in METHODS if name!=PRIMARY}})
            sm.append(ss)
        item={'run':pre,'subject':info['subject'],'hemisphere':info['hemisphere'],'seconds':info['seconds'],'anchor':pre in anchors,
              'fit_quiet_blocks':[h[1] for h in base],'fit_reference_valid':[h[0] is not None for h in base],
              'parts':sm,'phase_gates':{name:p.phase_gate([v0[name] for v0 in newparts])['passed'] for name in ('fixed17',PRIMARY)},'evaluation':None}
        if pre in anchors:item['evaluation']=evaluate([[(sp,d)] for d in newparts])
        groups[info['subject']].append((item,{'parts':newparts},sp));records.append(item);locks.append({'run':pre,'parts':locked})
        print('verified',pre,item['phase_gates'],flush=True)
    cross={}
    for su,vals in sorted(groups.items()):
        g=p.choose_group(vals)
        if g is None:cross[su]={'eligible':False};continue
        a=g[0];cut=1+(len(g)-1)//2;aud=g[1:cut];test=g[cut:]
        folds=[[(a[2],a[1]['parts'][i])] for i in range(3)]+[[(z0[2],d) for z0 in g0 for d in z0[1]['parts'][1:]] for g0 in (aud,test)]
        cross[su]={'eligible':True,'source':a[0]['run'],'audit_runs':[z0[0]['run'] for z0 in aud],'test_runs':[z0[0]['run'] for z0 in test],'evaluation':evaluate(folds)}
    return {'dataset':'nm000405','assets':assets,'alpha':v.ALPHA,'nominal_independent_zero_error_n':cal.zero_needed(s.BUDGET,v.ALPHA),'runs':records,'cross':cross},locks

def external(root,prior260):
    prev={r['run']:r['axes'] for r in json.loads(prior260.read_text())['external']}
    manifest=root/'manifest-source.json';ent=json.loads(manifest.read_text());pres=sorted(prev)
    assets=m.verified(root,manifest,[a['path'] for a in ent if a['path'] in ('README.md','dataset_description.json') or any(a['path'].startswith(z+'_') for z in pres)])
    records=[];locks=[]
    for pre in pres:
        P=lambda a:root/'raw'/(pre+a);ch=m.table(P('_channels.tsv'));meta=json.loads(P('_emg.json').read_text())
        em=[i for i,h in enumerate(ch) if h['type']=='EMG' and h['status']=='good'];fx=[next(i for i,h in enumerate(ch) if h['name']==nm and h['status']=='good') for nm in ('Fx','Fy','Fz')]
        assert len(em)==13 and meta['SamplingFrequency']==1000
        raw,di=v.read_bdf(P('_emg.bdf'),ch,meta['RecordingDuration']);e=raw[:,:,em].std(1);forces=np.median(raw[:,:,fx],axis=1)
        fit=int(len(raw)*.4);trial,complete,unmatched=v.trial_bins(m.table(P('_events.tsv')),len(raw));good=trial[:fit]>=0
        a,b,valid=fd.ranges(forces[:fit][good],int(good.sum()));er=np.quantile(e[:fit][good],.2,axis=0);ev=er>0;assert ev.sum()>=2
        norm=np.full_like(forces,np.nan);norm[:,valid]=np.maximum(0,(abs(forces[:,valid])-a[valid])/b[valid]);norm[trial<0]=np.nan
        quiet=good&np.isfinite(norm[:fit]).all(1)&(norm[:fit]<=.10).all(1)
        strict_ref=np.quantile(e[:fit][quiet][:,ev],.95,axis=0) if quiet.sum()>=40 else None
        E=(e[:,ev]/er[ev])[fit:];ts=trial[fit:];idx0=np.arange(20,len(E)-6,4)
        idx=np.array([i for i in idx0 if ts[i-20]>=0 and np.all(ts[i-20:i+7]==ts[i-20])],int)
        ew=sliding_window_view(E,17,axis=0)[idx-10].transpose(0,2,1);emd=np.median(ew,axis=1);support=(emd>=1.5).sum(1)>=2
        strong=None if strict_ref is None else (((emd*er[ev])>strict_ref)&(emd>=1.5)).sum(1)>=2
        bef=np.median(ew[:,:6],axis=1);aft=np.median(ew[:,-6:],axis=1);active=((bef>=1.5).sum(1)>=2)&((aft>=1.5).sum(1)>=2);rat=aft/np.maximum(bef,1e-12)
        inc=active&((rat>=1.2).sum(1)>=2);dec=active&((rat<=1/1.2).sum(1)>=2)
        unique={name:np.zeros(len(idx),bool) for name in METHODS};axisrows=[];axislocks=[]
        for j in range(3):
            ref=v.noise_fit(norm[:fit,j]);base,nq=fit_baseline(norm[:fit,j]);x=norm[fit:,j]
            assert [r['deadline'] for r in prev[pre][j]['rows']]==(idx*50).tolist()
            res={};lk={}
            for name in METHODS:
                left=10 if name.endswith('17') else 20
                u,st=local_refs(x,idx,left,base) if name.startswith('adaptive') else (None,np.zeros(len(idx),int))
                out=metrics(x,idx,ref,left,None if u is None else u[:,0]);h,l,r,f=out['stable'],out['low'],out['rising'],out['falling'];unique[name]|=h
                if name=='fixed17':
                    for label,arr in [('new',h),('low',l),('change',r.astype(int)-f.astype(int)),('emg',support)]:assert arr.tolist()==[w[label] for w in prev[pre][j]['rows']],(pre,j,label)
                res[name]={'hold':int(h.sum()),'low':int(l.sum()),'hold_emg':int((h&support).sum()),'low_emg':int((l&support).sum()),
                           'hold_strict_emg':None if strong is None else int((h&strong).sum()),'low_strict_emg':None if strong is None else int((l&strong).sum()),
                           'change':int((r|f).sum()),'change_emg':int(((r&inc)|(f&dec)).sum()),
                           'hold_reference':{str(k):int((h&(st==k)).sum()) for k in range(4)}}
                lk[name]=np.stack([h,l,r,f],axis=1).astype(int).tolist()
            axisrows.append({'axis':ch[fx[j]]['name'],'fit_quiet_blocks':nq,'methods':res});axislocks.append({'axis':j,'methods':lk})
        records.append({'run':pre,'read':di,'grid':len(idx),'full_grid':len(idx0),'complete_trials':complete,'unmatched_markers':unmatched,
                        'emg_grid':int(support.sum()),'quiet_fit_bins':int(quiet.sum()),'strict_emg_grid':None if strong is None else int(strong.sum()),'axes':axisrows,
                        'unique':{name:{'hold':int(h.sum()),'hold_emg':int((h&support).sum()),'hold_strict_emg':None if strong is None else int((h&strong).sum())} for name,h in unique.items()}})
        locks.append({'run':pre,'deadline':(idx*50).tolist(),'emg':support.tolist(),'strict_emg':None if strong is None else strong.tolist(),'axes':axislocks});print('external reused',pre,flush=True)
    return {'dataset':'nm001093','assets':assets,'invasive':False,'reused':True,'records':records},locks

def main():
    a=argparse.ArgumentParser()
    for name in ('root','prior240','prior250','prior260','external','lock','output'):a.add_argument('--'+name,type=Path,required=True)
    args=a.parse_args()
    if args.lock.exists() or args.output.exists():raise ValueError('existing result')
    r,lk=invasive(args.root,args.prior240,args.prior250,args.prior260);ex,el=external(args.external,args.prior260)
    args.lock.write_text(json.dumps({'invasive':lk,'external':el},indent=2)+'\n')
    paths=[Path(__file__),ROOT/'neuroimplant/force_fluctuation.py',ROOT/'docs/v270-protocol.md']
    args.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in paths},'prior260_sha256':digest(args.prior260),'lock_sha256':digest(args.lock),'invasive':r,'external':ex},indent=2)+'\n')
if __name__=='__main__':main()
