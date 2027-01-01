"""Offline background-state drift audit. No command labels or device output."""
import argparse,copy,json,re
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from . import physiology_evidence as prev,force_view_alignment as v280,motion_alignment as m
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
PRIOR_RESULT='234098ee09da3463dacd88f8aa305861a05972ccc7f132b13272e346eff2328c'
PRIOR_LOCK='e22d761424de8b414d1b8052f5bf4a78f838e0bc8d61df2e1d464d08ea111990'
ACTIVE=prev.ACTIVE

def fit_reference(amp,eligible=None):
    """Five bins per window, common finite windows and no look-ahead."""
    a=np.asarray(amp,float)
    if a.ndim!=3 or a.shape[1]!=5:return None
    good=np.isfinite(a).all((1,2))
    if eligible is not None:good&=np.asarray(eligible,bool)
    z=a[good].reshape(-1,a.shape[-1])
    if len(z)<40 or (eligible is not None and good.sum()<10):return None
    med,q75,q95,q99=np.quantile(z,[.5,.75,.95,.99],axis=0);h=np.maximum(q99,1.5*med)
    if (med<=0).any() or (h<=q75).any():return None
    return {'median':med,'q75':q75,'q95':q95,'high':h}

def states(a,ref,scale=None):
    if ref is None:return ['unknown']*a.shape[-1]
    scale=np.ones(a.shape[-1]) if scale is None else scale
    return [prev.side_state(a[:,j],ref['q75'][j]*scale[j],ref['high'][j]*scale[j]) for j in range(a.shape[-1])]

def adapt_step(anchor,scale,block,eligible,independent=False):
    """Bounded update after a complete block; lack of evidence cannot raise thresholds."""
    scale=np.asarray(scale,float).copy();out=scale.copy();status=[]
    if anchor is None:return out,['no_anchor']*len(scale)
    a=np.asarray(block,float);e=np.asarray(eligible,bool)
    if a.shape!=(20,5,len(scale)) or e.shape!=(20,):return out,['partial']*len(scale)
    good=e&np.isfinite(a).all((1,2))
    if good.sum()<10:return out,['insufficient']*len(scale)
    z=a[good].reshape(-1,len(scale))
    for j in range(len(scale)):
        x=z[:,j];ratio=float(np.median(x)/anchor['median'][j])
        if ratio<.75 or ratio>1.25:
            status.append('low_excursion' if ratio<.75 else 'high_excursion');continue
        if np.mean(x<=anchor['q75'][j]*scale[j])<.60 or np.mean(x>anchor['high'][j]*scale[j])>.05:
            status.append('not_quiet_supported');continue
        target=np.clip(ratio,.75,1.25 if independent else 1.)
        out[j]=np.clip(scale[j]+np.clip(target-scale[j],-.05,.05),.75,1.25 if independent else 1.)
        status.append('updated' if abs(out[j]-scale[j])>1e-12 else 'unchanged')
    return out,status

def apply_stream(amp,anchor,scale,eligible=None,independent=False):
    a=np.asarray(amp,float);e=np.ones(len(a),bool) if eligible is None else np.asarray(eligible,bool)
    sc=np.asarray(scale,float).copy();rows=[];stats=Counter()
    for start in range(0,len(a),20):
        block=a[start:start+20]
        for x in block:rows.append({'scale':sc.tolist(),'sides':states(x,anchor,sc)})
        if len(block)==20:
            sc,s=adapt_step(anchor,sc,block,e[start:start+20],independent);stats.update(s)
    return rows,sc,dict(stats)

def apply_contiguous(amp,indices,anchor,scale,eligible,independent):
    # Never bridge a recording boundary or a discarded time window.
    ix=np.asarray(indices);cuts=np.r_[0,np.flatnonzero(np.diff(ix)!=1024)+1,len(ix)]
    rows=[];sc=np.asarray(scale,float).copy();stat=Counter()
    for a,b in zip(cuts[:-1],cuts[1:]):
        if b<=a:continue
        rr,sc,st=apply_stream(amp[a:b],anchor,sc,eligible[a:b],independent);rows.extend(rr);stat.update(st)
    return rows,sc,dict(stat)

def pair_state(side,raw):
    a,b=side
    if a in ACTIVE and b in ACTIVE:return 'common_waveform' if prev.shared_waveform(raw) else 'bilateral_unresolved'
    if a in ACTIVE and b=='quiet':return 'left'
    if b in ACTIVE and a=='quiet':return 'right'
    if a==b=='quiet':return 'quiet'
    return 'unknown'

def emg_amp(raw):
    return np.asarray(raw,float).reshape(5,30,2).std(1)
def emg_reference_prefix(raw):
    # Preserve v2.9 static split (may include <0.5s extra fit samples).
    n=len(raw)//30;start=int(n*.4)*30
    fit_raw=raw[:start].reshape(-1,30,2).std(1);fit_raw=fit_raw[np.isfinite(fit_raw).all(1)]
    base,check=prev.emg_reference(raw);assert check==start
    fixed=None if base is None else {'median':np.median(fit_raw,axis=0),'q75':base[0],'q95':base[1],'high':base[2]}
    seed_end=(int(n*.2)*30//150)*150
    a=np.asarray([emg_amp(raw[i:i+150]) for i in range(0,seed_end,150)])
    seed=fit_reference(a)
    adapt=np.asarray([emg_amp(raw[i:i+150]) for i in range(seed_end,start-149,150)]).reshape(-1,5,2)
    _,sc,st=apply_stream(adapt,seed,np.ones(2))
    return fixed,seed,sc,start,st

def transition(pre,post):
    if pre=='quiet' and post in ACTIVE:return 'new_evidence'
    if pre in ACTIVE and post in ACTIVE:return 'ongoing'
    if pre=='quiet' and post=='quiet':return 'quiet_both'
    if pre in ACTIVE and post=='quiet':return 'ceased'
    return 'uncertain'

def emg_audit(root,plan):
    manifests=json.loads((root/'manifest-source.json').read_text());p0=json.loads((root/'selected-runs.json').read_text());rest=[p for p in p0 if 'task-rest_' in p]
    paths=sorted(set(plan['paths']+[a['path'] for a in manifests if any(a['path'].startswith(p+'_') for p in rest)]))
    assets=m.verified(root,root/'manifest-source.json',paths)
    groups={tuple(p.split('/')[:2]):p for p in rest};rs=[];locks=[]
    for key,p in sorted(groups.items()):
        a,_=v280.read_300(root,p);fixed,seed,scale,start,fit_stat=emg_reference_prefix(a)
        ix=list(range(start,len(a)-149,150));ar=np.asarray([emg_amp(a[i:i+150]) for i in ix]).reshape(-1,5,2)
        dy,tail,up=apply_stream(ar,seed,scale)
        c=defaultdict(Counter);rows=[]
        for i,x,d in zip(ix,ar,dy):
            s=states(x,fixed);q=pair_state(s,a[i:i+150]);w=pair_state(d['sides'],a[i:i+150]);c['fixed'][q]+=1;c['dynamic'][w]+=1;c['cross'][q+'->'+w]+=1
            rows.append({'sample':i,'static':q,'dynamic':w,'sides_static':s,'sides_dynamic':d['sides'],'scale':d['scale']})
        rs.append({'run':p,'cohort':'reused_rest','subject':key[0],'session':key[1],'seconds':len(a)/300,'windows':len(ix),'fixed_ref':fixed is not None,'dynamic_ref':seed is not None,'fit_updates':fit_stat,'prefix_scale':scale.tolist(),'evaluation_updates':up,'final_scale':tail.tolist(),'counts':{k:dict(v) for k,v in c.items()}});locks.append({'run':p,'rows':rows})
        for run in [p for p in plan['prefixes'] if tuple(p.split('/')[:2])==key]:
            a,e=v280.read_300(root,run);ix,edges,drops=v280.triggers(e);valid=ix is not None;ix=ix or [];c=defaultdict(Counter);rows=[]
            target='left' if 'task-complexleft' in run else 'right';j=0 if target=='left' else 1
            for k,i in enumerate(ix):
                raw=a[i-90:i+60];amp=emg_amp(raw);sf=states(amp,fixed);sd=states(amp,seed,scale)
                fs=pair_state(sf,raw);ds=pair_state(sd,raw)
                c['fixed'][fs]+=1;c['dynamic'][ds]+=1;c['cross'][fs+'->'+ds]+=1
                c['fixed']['intended_active']+=int(sf[j] in ACTIVE);c['dynamic']['intended_active']+=int(sd[j] in ACTIVE)
                c['fixed']['intended_only']+=int(fs==target);c['dynamic']['intended_only']+=int(ds==target)
                c['fixed']['opposite_only']+=int(fs==('right' if j==0 else 'left'));c['dynamic']['opposite_only']+=int(ds==('right' if j==0 else 'left'))
                eligible=(i>=240 and i+60<=len(a) and (k==0 or ix[k-1]<=i-240) and (k+1==len(ix) or ix[k+1]>=i+60))
                ftr=dtr='ineligible'
                if eligible:
                    pre=emg_amp(a[i-240:i-90]);ftr=transition(states(pre,fixed)[j],sf[j]);dtr=transition(states(pre,seed,scale)[j],sd[j])
                c['fixed_transition'][ftr]+=1;c['dynamic_transition'][dtr]+=1
                rows.append({'sample':i,'static':fs,'dynamic':ds,'sides_static':sf,'sides_dynamic':sd,'transition_static':ftr,'transition_dynamic':dtr})
            rs.append({'run':run,'cohort':'new_complex_motor','subject':key[0],'session':key[1],'seconds':len(a)/300,'windows':len(ix),'trigger_supported':valid,'raw_edges':edges,'boundary_drop':drops,'fixed_ref':fixed is not None,'dynamic_ref':seed is not None,'prefix_scale':scale.tolist(),'counts':{k:dict(v) for k,v in c.items()}});locks.append({'run':run,'rows':rows})
        print('emg',*key,flush=True)
    return {'assets':assets,'records':rs,'reserved':33},locks

def force_update(anchor,current,eligible):
    out=copy.deepcopy(current)
    if anchor is None or current is None or len(eligible)<4:return out,'insufficient'
    proposed={}
    for k in ('raw','log'):
        x=np.array([r[k] for r in eligible],float)
        if not np.isfinite(x).all():return out,'missing'
        base=anchor[k]['baseline'];unit=abs(anchor[k]['scale']);md=float(np.median(x))
        if abs(md-base)>.05*unit:return out,'excursion'
        proposed[k]=float(np.clip(current[k]['baseline']+np.clip(md-current[k]['baseline'],-.01*unit,.01*unit),base-.05*unit,base+.05*unit))
    for k,v in proposed.items():out[k]['baseline']=v
    return out,'updated' if any(abs(out[k]['baseline']-current[k]['baseline'])>1e-12 for k in proposed) else 'unchanged'

def classify_force(q,refs):
    a,b=[prev.force_state(q[k],None if refs is None else refs[k]) for k in ('raw','log')]
    return a if a==b and a!='unknown' else 'unresolved'

def force_audit(root,plan):
    assets=m.verified(root,root/'manifest-source.json',plan['paths']);work={};ref={};out=[];locks=[]
    for pre in plan['prefixes']:
        su,g,cond=re.search(r'(sub-[A-D])_task-(pinch|power)(executed|imagined)_run-',pre).groups()
        a,t,d,e,res,err=prev.read_force(root,pre,plan['logs'][pre]);w,cut=prev.force_windows(a,t,d,e)
        work[pre]=(su,g,cond,w,len(a)/2000,err,cut)
        if cond=='executed':ref[(su,g)]=prev.force_fit(w)
    for pre,(su,g,cond,rows,sec,err,cut) in work.items():
        fit=ref[(su,g)] if cond=='executed' else prev.force_fit(rows,ref.get((su,g),{'refs':None}))
        anchor=fit['refs'];current=copy.deepcopy(anchor);groups=defaultdict(list)
        for r in rows:
            if r['fold']=='eval':groups[r['period']].append(r)
        codes=sorted({r['code'] for r in rows if r['code']>prev.BASELINE_CODE});counts=defaultdict(Counter);updates=Counter();lock=[]
        for _,group in sorted(groups.items()):
            quiet=[]
            for q in group:
                f=classify_force(q,anchor);d=classify_force(q,current);phase='baseline' if q['code']==prev.BASELINE_CODE else 'lowest' if q['code']==codes[0] else 'other'
                c=counts[phase];c['windows']+=1;c['fixed_'+f]+=1;c['dynamic_'+d]+=1;c[f+'->'+d]+=1
                lock.append({'period':q['period'],'start':q['start'],'code':q['code'],'fixed':f,'dynamic':d})
                if q['code']==prev.BASELINE_CODE and f==d=='quiet':quiet.append(q)
            if group[0]['code']==prev.BASELINE_CODE:
                current,u=force_update(anchor,current,quiet);updates[u]+=1
        out.append({'run':pre,'subject':su,'grasp':g,'condition':cond,'seconds':sec,'alignment_error_s':err,'cut':cut,'fit':fit,'final_refs':current,'counts':{k:dict(v) for k,v in counts.items()},'updates':dict(updates)});locks.append({'run':pre,'rows':lock})
        print('force',pre,flush=True)
    return {'assets':assets,'records':out,'reserved':22},locks

def bdf_selected(path,expected_names):
    """Parse EDF/BDF fixed-length header, 24-bit little-endian BDF using selected channels only."""
    with path.open('rb') as f:
        h=f.read(256);assert len(h)==256 and h[:1]==b'\xff' and h[1:8]==b'BIOSEMI'
        n=int(h[252:256]);hb=int(h[184:192]);nr=int(h[236:244]);dur=float(h[244:252])
        assert n==len(expected_names)==256 and hb==256*(n+1) and nr>0 and dur>0
        meta=f.read(hb-256)
    ptr=0
    def field(w):
        nonlocal ptr
        v=[meta[ptr+i*w:ptr+(i+1)*w].decode('ascii').strip() for i in range(n)];ptr+=n*w;return v
    labels=field(16);field(80);units=field(8);pmin=np.array(field(8),float);pmax=np.array(field(8),float);dmin=np.array(field(8),float);dmax=np.array(field(8),float);field(80);samples=np.array(field(8),int);field(32)
    assert labels==expected_names and all(u in ('uV','µV','microV') for u in units)
    assert (samples/dur==2048).all() and (pmax>pmin).all() and (dmax>dmin).all()
    off=np.r_[0,np.cumsum(samples[:-1])]*3;block=int(samples.sum()*3);assert path.stat().st_size==hb+nr*block
    raw=np.memmap(path,mode='r',dtype=np.uint8,offset=hb,shape=(nr,block));out=[];pads=[]
    for i in range(0,256,8):
        b=raw[:,off[i]:off[i]+3*samples[i]].reshape(-1,3).astype(np.int32)
        d=b[:,0]+(b[:,1]<<8)+(b[:,2]<<16);d=np.where(d>=2**23,d-2**24,d)
        invalid=(d<dmin[i])|(d>dmax[i])
        # Source BDF uses the 24-bit sentinel outside its declared 16-bit range
        # to pad the terminal record; it cannot be converted to a physiological value.
        assert (d[invalid]==-8388608).all()
        pads.append(invalid)
        out.append((d-dmin[i])*(pmax[i]-pmin[i])/(dmax[i]-dmin[i])+pmin[i])
    assert all(np.array_equal(p,pads[0]) for p in pads)
    valid=len(pads[0])-int(pads[0].sum())
    assert valid>0 and not pads[0][:valid].any() and pads[0][valid:].all()
    return np.stack(out,axis=1)[:valid]

def force_proxy(a):
    if not np.isfinite(a).all():return 'unknown'
    if (a<=.5).all():return 'quiet'
    if (a>.5).sum()>=4 and (a<=2.).all():return 'weak'
    if (a>2.).sum()>=4:return 'stronger'
    return 'unknown'

def peripheral_state(s):
    if all(x=='quiet' for x in s):return 'all_quiet'
    if any(x in ('high_sustained','burst') for x in s):return 'strong_or_burst'
    if any(x=='low_sustained' for x in s) and all(x in ('quiet','low_sustained') for x in s):return 'low_only'
    return 'unknown'

def read_hyser(root,pre):
    P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'));names=[r['name'] for r in ch]
    assert len(ch)==256 and all(r['type']=='EMG' and r['units']=='uV' for r in ch)
    assert len({r['group'] for r in ch})==4 and all(len({r['group'] for r in ch[i:i+64]})==1 for i in range(0,256,64))
    a=bdf_selected(P('_emg.bdf'),names);meta=json.loads(P('_physio.json').read_text())
    assert meta['SamplingFrequency']==2048 and meta['StartTime']==0 and meta['Units']=='N' and meta['Columns']==['thumb','index','middle','ring','little']
    force=np.loadtxt(P('_physio.tsv.gz'),delimiter='\t');assert force.shape==(len(a),5)
    events=m.table(P('_events.tsv'));boundaries=[float(r['onset'])*2048 for r in events if r['value']=='boundary'];amp=[];fp=[];ix=[];excluded=0
    edges=np.round(np.arange(6)*204.8).astype(int)
    for i in range(0,len(a)-1023,1024):
        if any(i<b+1024 and i+1024>b-1024 for b in boundaries):excluded+=1;continue
        z=[];v=[]
        for s,e in zip(edges[:-1],edges[1:]):
            seg=a[i+s:i+e];f=force[i+s:i+e]
            z.append(np.median(seg.std(0).reshape(4,8),axis=1));v.append(float(np.max(np.abs(np.median(f,axis=0)))))
        amp.append(z);fp.append(force_proxy(np.asarray(v)));ix.append(i)
    return np.asarray(amp).reshape(-1,5,4),np.asarray(fp),np.asarray(ix),len(a),excluded

def hyser_audit(root,plan):
    assets=m.verified(root,root/'manifest-source.json',plan['paths']);out=[];locks=[];first={}
    for pre in plan['prefixes']:
        a,f,ix,n,excluded=read_hyser(root,pre);su,se=pre.split('/')[:2]
        # Absolute sample splits; excluded boundary windows do not count as contiguous observations.
        p=ix+1024<=.4*n;s=ix+1024<=.2*n;mid=(ix>=.2*n)&p;ev=ix>=.4*n
        fixed=fit_reference(a[p],f[p]=='quiet');seed=fit_reference(a[s],f[s]=='quiet')
        _,sc,fit_updates=apply_contiguous(a[mid],ix[mid],seed,np.ones(4),f[mid]=='quiet',True)
        vals,tail,updates=apply_contiguous(a[ev],ix[ev],seed,sc,f[ev]=='quiet',True)
        if se=='ses-1':first[su]=fixed
        c=defaultdict(Counter);rows=[]
        for x,force,idx,d in zip(a[ev],f[ev],ix[ev],vals):
            sf=peripheral_state(states(x,fixed));sd=peripheral_state(d['sides']);c[str(force)]['windows']+=1;c[str(force)]['fixed_'+sf]+=1;c[str(force)]['dynamic_'+sd]+=1;c[str(force)][sf+'->'+sd]+=1
            trans=None
            if se=='ses-2':
                trans=peripheral_state(states(x,first.get(su)));c[str(force)]['transfer_'+trans]+=1
            rows.append({'sample':int(idx),'force':str(force),'fixed':sf,'dynamic':sd,'transfer':trans,'scale':d['scale']})
        out.append({'run':pre,'subject':su,'session':se,'seconds':n/2048,'excluded_boundary':excluded,'fixed_ref':fixed is not None,'dynamic_ref':seed is not None,'fit_quiet':int((f[p]=='quiet').sum()),'seed_quiet':int((f[s]=='quiet').sum()),'evaluation_windows':int(ev.sum()),'counts':{k:dict(v) for k,v in c.items()},'fit_updates':fit_updates,'prefix_scale':sc.tolist(),'evaluation_updates':updates,'final_scale':tail.tolist(),'transfer_ref':None if se=='ses-1' else first.get(su) is not None})
        locks.append({'run':pre,'rows':rows});print('hyser',pre,flush=True)
    return {'assets':assets,'records':out},locks

def prior_risk(result,lock):
    assert digest(result)==PRIOR_RESULT and digest(lock)==PRIOR_LOCK
    return json.loads(result.read_text())['risk']|{'v290_result_sha256':digest(result),'v290_lock_sha256':digest(lock),'new_commands':0,'status':'unchanged_prior_policy_no_certificate'}

def main():
    p=argparse.ArgumentParser()
    for name in ('force','emg','hyser','prior-result','prior-lock','availability','output','lock'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();assert not a.output.exists() and not a.lock.exists()
    selected=json.loads((ROOT/'docs/v300-selection.json').read_text());plan=json.loads(a.availability.read_text());risk=prior_risk(a.prior_result,a.prior_lock)
    for d,p in plan.items():
        assert set(p['prefixes']).isdisjoint(p['unavailable']) and set(p['prefixes'])|set(p['unavailable'])==set(selected[d]['prefixes']) and set(p['paths'])<=set(selected[d]['paths'])
    f,fl=force_audit(a.force,plan['nm000397-v250']);e,el=emg_audit(a.emg,plan['nm000416-v270']);h,hl=hyser_audit(a.hyser,plan['nm000108-v300'])
    a.lock.write_text(json.dumps({'force':fl,'emg':el,'hyser':hl},indent=2,allow_nan=False)+'\n')
    a.output.write_text(json.dumps({'risk':risk,'force':f,'emg':e,'hyser':h,'availability':plan,'availability_sha256':digest(a.availability),'lock_sha256':digest(a.lock),'seal':{str(k.relative_to(ROOT)):digest(k) for k in (Path(__file__).resolve(),ROOT/'docs/v300-protocol.md',ROOT/'docs/v300-selection.json')}},indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
