"""Weak force and task-rest physiological evidence audit; no command generation."""
import argparse,json,re
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from . import force_view_alignment as old,motion_alignment as m
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
ACTIVE={'low_sustained','high_sustained','burst'}
BASELINE_CODE=3660
PRIOR_RESULT='a0e0c84634f436bdc483e9d35929cb846c8b22d40b5476301cb6a6fd78d3f3d4'
PRIOR_LOCK='65fa8af0b2f93e4838c244a5eec6c978f92a4cc78a4e81272e3f92c6fea1e72c'

def emg_reference(raw):
    n=len(raw)//30;f=int(n*.4);z=raw[:f*30].reshape(f,30,2).std(1);z=z[np.isfinite(z).all(1)]
    if len(z)<40:return None,f*30
    md,q75,q95,q99=np.quantile(z,[.5,.75,.95,.99],axis=0)
    if (md<=0).any():return None,f*30
    return (q75,q95,np.maximum(q99,1.5*md)),f*30

def side_state(amp,q75,hi):
    amp=np.asarray(amp,float)
    if amp.shape!=(5,) or not np.isfinite(amp).all() or not np.isfinite([q75,hi]).all() or q75<0 or hi<=q75:return 'unknown'
    above=amp>hi
    if above.sum()>=4:return 'high_sustained'
    if above.sum()>=2:return 'burst'
    if not above.any() and (amp>q75).sum()>=4:return 'low_sustained'
    if not above.any() and (amp<=q75).sum()>=4:return 'quiet'
    # One high transient cannot be treated as rest.
    return 'unknown'

def corr(x,y):
    if np.std(x)<=0 or np.std(y)<=0:return None
    return float(np.corrcoef(x,y)[0,1])

def shared_waveform(raw):
    """Sustained same/anti-phase shape and stable gain: a suspicion, not causality."""
    if raw.shape!=(150,2) or not np.isfinite(raw).all():return False
    full=corr(*np.diff(raw,axis=0).T)
    if full is None or abs(full)<.85:return False
    good=0;rat=[]
    for z in raw.reshape(5,30,2):
        d=np.diff(z,axis=0);a,b=d.std(0);r=corr(*d.T)
        if a<=0 or b<=0 or r is None:continue
        rat.append(float(b/a));good+=int(r*np.sign(full)>=.80)
    if len(rat)!=5 or good<3:return False
    md=np.median(rat)
    return bool(md>0 and np.median(np.abs(np.asarray(rat)-md))/md<=.25)

def emg_state(raw,ref):
    if ref is None or raw.shape!=(150,2) or not np.isfinite(raw).all():return 'unknown',['unknown','unknown']
    q75,_,hi=ref;z=raw.reshape(5,30,2).std(1)
    s=[side_state(z[:,i],q75[i],hi[i]) for i in range(2)]
    a,b=s
    if a in ACTIVE and b in ACTIVE:return ('common_waveform' if shared_waveform(raw) else 'bilateral_unresolved'),s
    if a in ACTIVE and b=='quiet':return 'left',s
    if b in ACTIVE and a=='quiet':return 'right',s
    if a==b=='quiet':return 'quiet',s
    return 'unknown',s

def read_force(root,pre,log):
    from scipy.io import loadmat
    P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'));head=P('_ieeg.vhdr').read_text();meta=json.loads(P('_ieeg.json').read_text())
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',head,re.M);names=[r['name'] for r in ch]
    assert [r[1] for r in h]==names and 'MULTIPLEXED' in head and 'INT_16' in head
    assert int(re.search(r'NumberOfChannels=(\d+)',head)[1])==len(ch) and float(re.search(r'SamplingInterval=([\d.]+)',head)[1])==500 and meta['SamplingFrequency']==2000
    assert 'DataFile='+P('_ieeg.eeg').name in head and 'MarkerFile='+P('_ieeg.vmrk').name in head
    i=names.index('dynamometer');assert ch[i]['type']=='MISC' and ch[i]['units']=='mV' and h[i][3].strip()=='mV'
    assert sum(r['type']=='SEEG' for r in ch)==meta['SEEGChannelCount']
    path=P('_ieeg.eeg');assert path.stat().st_size%(2*len(ch))==0
    a=np.memmap(path,dtype='<i2',mode='r').reshape(-1,len(ch));assert abs(len(a)/2000-meta['RecordingDuration'])<.002
    raw=np.asarray(a[:,i],float);scale=float(h[i][2]);assert scale>0
    z=loadmat(root/'raw'/log,squeeze_me=True,struct_as_record=False)['SLCdata']
    nt=np.asarray(z.NSPtime,float).reshape(-1);tc=np.asarray(z.receivedTargetinfo)[:,0];dy=np.asarray(z.receiveddynamometer,float).reshape(-1)
    assert len(nt)==len(tc)==len(dy) and np.isfinite(nt).all() and np.isfinite(tc).all() and (np.diff(nt)>=0).all()
    ev=m.table(P('_events.tsv'));on=np.array([float(x['onset']) for x in ev]);v=np.array([int(x['value']) for x in ev])
    j=np.flatnonzero((tc!=0)&(np.diff(np.r_[0,tc])!=0));assert len(j)==len(ev) and (tc[j]==v).all()
    time=nt-nt[j[0]]+on[0];delta=np.abs(time[j]-on);assert delta.max()<=.001
    assert all(abs(float(x['onset'])*2000-int(x['sample']))<=.51 for x in ev)
    return raw,time,dy,ev,scale,float(delta.max())

def force_windows(raw,t,dy,events):
    eligible=[]
    for i,r in enumerate(events):
        s=float(r['onset']);e=s+float(r['duration']);code=int(r['value'])
        if code<BASELINE_CODE or e-s<2.5 or s<0 or e>len(raw)/2000:continue
        eligible.append((i,s,e,code))
    if not eligible:return [],None
    cut=eligible[0][1]+.4*(eligible[-1][2]-eligible[0][1]);rows=[]
    for i,s,e,code in eligible:
        for k in range(int(np.floor((e-s-2)/.5+1e-8))):
            start=s+1+k*.5;end=start+.5
            fold='fit' if end<=cut else 'eval' if start>=cut else 'split'
            if fold=='split':continue
            a=[];b=[]
            for j in range(5):
                lo=start+j*.1;hi=start+(j+1)*.1;ix=int(round(lo*2000))
                q=raw[ix:ix+200];a.append(float(np.median(q)) if len(q)==200 and np.isfinite(q).all() else None)
                z=dy[np.searchsorted(t,lo):np.searchsorted(t,hi)]
                b.append(float(np.median(z)) if len(z)>=2 and np.isfinite(z).all() else None)
            rows.append({'period':i,'start':round(start,6),'code':code,'fold':fold,'raw':a,'log':b})
    return rows,float(cut)

def force_fit(rows,executed=None):
    def paired(r):return all(x is not None for k in ('raw','log') for x in r[k])
    fit=[r for r in rows if r['fold']=='fit' and paired(r)]
    bg=[r for r in fit if r['code']==BASELINE_CODE];act=[r for r in fit if r['code']>BASELINE_CODE]
    result={'fit_bg_bins':len(bg)*5,'fit_bg_periods':len({r['period'] for r in bg}),'fit_target_bins':len(act)*5,'fit_target_periods':len({r['period'] for r in act}),'refs':None}
    if result['fit_bg_bins']<40 or result['fit_bg_periods']<3:return result
    if executed is None and (result['fit_target_bins']<40 or result['fit_target_periods']<3):return result
    if executed is not None and executed['refs'] is None:return result
    refs={}
    for v in ('raw','log'):
        a=np.asarray([r[v] for r in bg]).ravel();base=float(np.median(a));q95,q99=map(float,np.quantile(abs(a-base),[.95,.99]))
        k=float(np.median(np.asarray([r[v] for r in act]).ravel())-base) if executed is None else executed['refs'][v]['scale']
        if abs(k)<=max(5*q99,5.):return result
        refs[v]={'baseline':base,'q95':q95,'q99':q99,'scale':k}
    if np.sign(refs['raw']['scale'])!=np.sign(refs['log']['scale']):return result
    result['refs']=refs;return result

def force_state(x,ref):
    if ref is None or len(x)!=5 or any(v is None for v in x):return 'unknown'
    k=ref['scale'];x=(np.asarray(x)-ref['baseline'])/k
    if not np.isfinite(x).all():return 'unknown'
    lo=ref['q95']/abs(k);hi=ref['q99']/abs(k)
    if (abs(x)<=lo).sum()>=4 and (abs(x)<=hi).all():return 'quiet'
    if (x>=0).all() and ((x>=max(.05,hi))&(x<.25)).sum()>=4 and np.quantile(x,.75)-np.quantile(x,.25)<=.10:return 'weak'
    if (x>=0).all() and (x>=max(.25,hi)).sum()>=4:return 'stronger'
    return 'unknown'

def force_external(root,plan):
    assets=m.verified(root,root/'manifest-source.json',plan['paths'])
    work={};refs={}
    for pre in plan['prefixes']:
        su,grasp,cond=re.search(r'(sub-[A-D])_task-(pinch|power)(executed|imagined)_run-',pre).groups()
        a,t,d,ev,scale,err=read_force(root,pre,plan['logs'][pre])
        w,cut=force_windows(a,t,d,ev)
        work[pre]={'subject':su,'grasp':grasp,'condition':cond,'seconds':len(a)/2000,'resolution_mv':scale,'log_alignment_max_error_s':err,'cut':cut,'events':len(ev),'rows':w}
        if cond=='executed':refs[(su,grasp)]=force_fit(w)
        print('force loaded',pre,len(w),flush=True)
    out=[];locks=[]
    for pre,r in work.items():
        fit=refs[(r['subject'],r['grasp'])] if r['condition']=='executed' else force_fit(r['rows'],refs[(r['subject'],r['grasp'])])
        res={k:v for k,v in r.items() if k!='rows'};res.update(run=pre,fit=fit)
        agg=defaultdict(Counter);rows=[];targetcodes=sorted({q['code'] for q in r['rows'] if q['code']>BASELINE_CODE})
        for q in r['rows']:
            if q['fold']!='eval':continue
            x,y=[force_state(q[v],None if fit['refs'] is None else fit['refs'][v]) for v in ('raw','log')]
            paired=x if x==y and x!='unknown' else 'unresolved'
            phase='baseline_cue' if q['code']==BASELINE_CODE else 'target_lowest' if targetcodes and q['code']==targetcodes[0] else 'target_other'
            z=agg[phase];z['windows']+=1;z['raw_'+x]+=1;z['log_'+y]+=1;z['paired_'+paired]+=1;z['raw_weak_unconfirmed']+=int(x=='weak' and paired!='weak')
            z['paired_bins_finite']+=sum(a is not None and b is not None for a,b in zip(q['raw'],q['log']))
            rows.append({k:q[k] for k in ('period','start','code') }|{'raw':x,'log':y,'paired':paired})
        res['counts']={k:dict(v) for k,v in agg.items()};res['excluded_periods']=r['events']-len({q['period'] for q in r['rows']});out.append(res);locks.append({'run':pre,'rows':rows})
    return {'assets':assets,'records':out,'reserved_runs':34},locks

def emg_external(root,plan):
    first=json.loads((root/'selected-runs.json').read_text());pres=plan['prefixes']
    entries=json.loads((root/'manifest-source.json').read_text());paths=sorted(set(plan['paths']+[a['path'] for a in entries if any(a['path'].startswith(p+'_') for p in first)]))
    assets=m.verified(root,root/'manifest-source.json',paths)
    groups=defaultdict(list)
    for pre in first+pres:groups[tuple(pre.split('/')[:2])].append(pre)
    records=[];locks=[]
    for (su,se),ps in sorted(groups.items()):
        rest=next(x for x in ps if 'task-rest_' in x);a,e=old.read_300(root,rest);ref,start=emg_reference(a);base_ref,start2=old.emg_ref(a);assert start==start2
        for pre in ps:
            task=re.search(r'task-([^_]+)',pre)[1];cohort='reused_rest' if pre==rest else 'fresh_motor' if pre in pres else 'reused_motor'
            if pre==rest:
                raw,ev=a,e;ix=list(range(start,len(a)-149,150));edge=drop=0;supported=True
            else:
                raw,ev=old.read_300(root,pre);ix,edge,drop=old.triggers(ev);supported=ix is not None;ix=ix or []
            cnt=Counter();side=[Counter(),Counter()];base=Counter();cross=Counter();blocks={2:Counter(),10:Counter()};rs=[];target=task[6:] if task!='rest' else None
            for i in ix:
                w=raw[i:i+150] if pre==rest else raw[i-90:i+60]
                s,states=emg_state(w,ref);b,active=old.emg_decision(w,base_ref);cnt[s]+=1;base[b]+=1;cross[b+'->'+s]+=1
                for j,k in enumerate(states):side[j][k]+=1
                if target is not None:
                    j=0 if target=='left' else 1
                    cnt['instructed_active']+=int(states[j] in ACTIVE);cnt['instructed_only']+=int(s==target);cnt['opposite_only']+=int(s==('right' if j==0 else 'left'))
                rs.append({'sample':i,'state':s,'sides':states,'v280':b})
            if pre==rest:
                for n,C in blocks.items():
                    for k in range(0,len(rs)-n+1,n):
                        ss=[q['state'] for q in rs[k:k+n]]
                        C['blocks']+=1;C['any_active']+=int(any(x in ('left','right','bilateral_unresolved','common_waveform') for x in ss));C['all_quiet']+=int(all(x=='quiet' for x in ss));C['uncertain_or_active']+=int(any(x!='quiet' for x in ss))
            records.append({'subject':su,'session':se,'run':pre,'task':task,'cohort':cohort,'seconds':len(raw)/300,'reference_valid':ref is not None,'events':len(ix),'trigger_supported':supported,'raw_edges':edge,'boundary_drop':drop,'counts':dict(cnt),'sides':[dict(c) for c in side],'v280':dict(base),'cross':dict(cross),'rest_blocks':{str(k/2):dict(c) for k,c in blocks.items()} if pre==rest else {}})
            locks.append({'run':pre,'rows':rs})
        print('emg',su,se,flush=True)
    return {'assets':assets,'records':records,'reserved_runs':61},locks

def previous_risk(result,lock):
    assert digest(result)==PRIOR_RESULT and digest(lock)==PRIOR_LOCK
    p=json.loads(result.read_text());r=p['invasive']['runs']
    out=[]
    for a in r:
        e=a['evaluation']
        if e:out.append({'run':a['run'],'phase_gates':a['phase_gates'],'evaluation':e})
    return {'source_sha256':digest(result),'lock_sha256':digest(lock),'prior_run_evaluations':out,'prior_cross':p['invasive']['cross'],'risk_budget':.01,'min_recall':.10,'new_commands':0,'status':'unchanged_prior_policy_no_certificate'}

def main():
    p=argparse.ArgumentParser()
    for k in ('force','emg','prior-result','prior-lock','output','lock'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();assert not a.output.exists() and not a.lock.exists()
    plan=json.loads((ROOT/'docs/v290-selection.json').read_text());risk=previous_risk(a.prior_result,a.prior_lock)
    force,fl=force_external(a.force,plan['nm000397-v250']);emg,el=emg_external(a.emg,plan['nm000416-v270'])
    a.lock.write_text(json.dumps({'force':fl,'emg':el},indent=2,allow_nan=False)+'\n')
    a.output.write_text(json.dumps({'risk':risk,'force':force,'emg':emg,'lock_sha256':digest(a.lock),'seal':{str(k.relative_to(ROOT)):digest(k) for k in (Path(__file__).resolve(),ROOT/'docs/v290-protocol.md',ROOT/'docs/v290-selection.json')}},indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
