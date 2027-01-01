"""Offline cross-view alignment and bilateral evidence. Never a command generator."""
import argparse,json,re
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from . import local_force_baseline as l,force_fluctuation as v,force_reengagement as q,force_phases as p,force_drift as fd,motion_alignment as m,intent_evidence as ie,temporal as t,sequential as s,calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
REST,HOLD,TARGET,RELEASE,UNKNOWN=l.REST,l.HOLD,l.TARGET,l.RELEASE,l.UNKNOWN
PRIOR270='4342b1b98564ab7c0e2cb498f54850651975f44a4fe5819dfd7bbf9e5330387c'
METHODS=('fixed17','aligned17')
def fit_scale(x,z):
    """Zero-anchored bounded gain; qualification on disjoint second half of fit prefix."""
    x,z=np.asarray(x,float),np.asarray(z,float);mid=len(x)//2
    def matched(a,b):
        return np.isfinite(a)&np.isfinite(b)&(a>=.2)&(b>=.2)&(a<=1.5)&(b<=1.5)
    a=matched(x[:mid],z[:mid]);b=matched(x[mid:],z[mid:])
    ba=len(np.unique(np.flatnonzero(a)//20));bb=len(np.unique(np.flatnonzero(b)//20))
    r={'fit_bins':int(a.sum()),'qualification_bins':int(b.sum()),'fit_blocks':ba,'qualification_blocks':bb,
       'gain':1.,'proposed_gain':None,'status':'insufficient','before':None,'after':None,'qual_low_bins':0,'low_before':None,'low_after':None}
    if a.sum()<60 or b.sum()<30 or ba<3 or bb<2:return r
    k=float(np.median(x[:mid][a]/z[:mid][a]));r['proposed_gain']=k
    if not .5<=k<=2.:r['status']='gain_outside';return r
    xx,zz=x[mid:][b],z[mid:][b];d0=abs(xx-zz);d1=abs(xx-k*zz)
    b0=np.quantile(d0,[.5,.9]);b1=np.quantile(d1,[.5,.9])
    low=xx<.5;r.update(before=b0.tolist(),after=b1.tolist(),qual_low_bins=int(low.sum()))
    if low.sum()>=20:r.update(low_before=float(np.median(d0[low])),low_after=float(np.median(d1[low])))
    good=b1[0]<=b0[0]+1e-12 and b1[1]<=min(.2,b0[1])+1e-12 and (r['low_before'] is None or r['low_after']<=r['low_before']+1e-12)
    if not good:r['status']='qualification_failed'
    elif abs(k-1)<.02:r['status']='identity'
    else:r.update(gain=k,status='qualified')
    return r

def low_bins(x,z):
    good=np.isfinite(x)&np.isfinite(z);raw=good&(x>=.2)&(x<.5);clean=good&(z>=.2)&(z<.5)
    return {'finite':int(good.sum()),'raw_low':int(raw.sum()),'clean_low':int(clean.sum()),'raw_low_clean_below12':int((raw&(z<.12)).sum()),
            'raw_low_clean_zero':int((raw&(z==0)).sum()),'matched_low':int((raw&clean).sum())}

def coupled(a,b,min_sd=.005,threshold=.90):
    """Row-wise correlation of signed signals; constant/missing signals cannot establish coupling."""
    a,b=np.asarray(a,float),np.asarray(b,float);a=a-a.mean(1,keepdims=True);b=b-b.mean(1,keepdims=True)
    sa=np.sqrt(np.mean(a*a,axis=1));sb=np.sqrt(np.mean(b*b,axis=1));ok=(sa>=min_sd)&(sb>=min_sd)&(sa>0)&(sb>0)
    r=np.zeros(len(a));r[ok]=np.mean(a[ok]*b[ok],axis=1)/(sa[ok]*sb[ok]);return ok&(abs(r)>=threshold)

def bilateral(x,z,original_z,old,refs):
    """Diagnostic classification plus conservative same original-other-side quiet guard."""
    idx=np.asarray([r['deadline']//50 for r in old['recovered_rows']],int);n=len(idx)
    ints=[tuple(w) for k in ('raw_intervals','clean_intervals','release_intervals') for w in old[k]]
    avail=(idx>=10)&(idx+7<=len(x))&np.array([not q.blocked(int(i)-10,int(i)+7,ints) for i in idx],bool)
    for key in ('raw_rows','clean_rows','recovered_rows'):avail&=np.isin([r['category'] for r in old[key]],[HOLD,UNKNOWN])
    ps=[];qs=[];bothquiet=[];paired=[]
    for j,(a,b) in enumerate(refs):
        A=l.metrics(x[:,j],idx,a,10);B=l.metrics(z[:,j],idx,b,10);C=l.metrics(original_z[:,j],idx,None,10)
        ps.append(A);qs.append(B);bothquiet.append(A['quiet']&B['quiet']&C['quiet'])
        paired.append(avail&A['ongoing']&B['ongoing']&l.agreement(x[:,j],z[:,j],idx,10))
    P=np.stack(paired,axis=1);cnt=P.sum(1);both=cnt>=2;one=cnt==1
    quiet_other=np.ones(n,bool)
    for j in range(P.shape[1]):quiet_other &= P[:,j]|bothquiet[j]
    common=np.zeros(n,bool)
    if x.shape[1]==2 and both.any():
        ids=np.flatnonzero(both);a=sliding_window_view(x,17,axis=0)[idx[ids]-10];b=sliding_window_view(z,17,axis=0)[idx[ids]-10]
        da=np.diff(a,axis=2);db=np.diff(b,axis=2);common[ids]=coupled(da[:,0],da[:,1])&coupled(db[:,0],db[:,1])
    return {'eligible':int(avail.sum()),'bilateral_paired_ongoing':int(both.sum()),'common_mode_suspect':int(common.sum()),
            'bilateral_unresolved':int((both&~common).sum()),'unilateral_quiet_other':int((one&quiet_other).sum()),
            'one_active_other_not_quiet':int((one&~quiet_other).sum())},bothquiet

def annotate(x,z,orig,old,refs):
    rows,eps,_=l.annotate(x,z,old,refs,[None]*x.shape[1],'fixed17')
    diag,quiet=bilateral(x,z,orig,old,refs);reject=0;out=[];new_eps=[]
    for i,h in enumerate(rows):
        d=dict(h)
        if h['category']==HOLD or h['change']:
            j=h['pair']
            if not all(quiet[k][i] for k in range(len(quiet)) if k!=j):
                reject+=1;d.update(category=UNKNOWN,interval=None,change=False,level=None,pair=None,change_direction=None,fluctuating=False)
        if d['change']:
            j=d['pair'];sign=d['change_direction']
            if new_eps and new_eps[-1]['pair']==j and new_eps[-1]['direction']==sign and new_eps[-1]['end_deadline']+200==d['deadline']:new_eps[-1]['end_deadline']=d['deadline'];new_eps[-1]['slots']+=1
            else:new_eps.append({'pair':j,'direction':sign,'start_deadline':d['deadline'],'end_deadline':d['deadline'],'slots':1})
        out.append(d)
    diag['additional_original_quiet_rejections']=reject
    return out,new_eps,diag

def evaluate(folds):
    pp={k:[[d[k] for _,d in g] for g in folds] for k in METHODS}
    rows={k:[[r for a in f for r in a] for f in z] for k,z in pp.items()};gates={k:p.phase_gate(z) for k,z in rows.items()}
    primary=pp['aligned17'];ys=[q.labels(a) for a in rows['aligned17']];counts=[v.multis(y,a,np.zeros(len(y)),2.) for y,a in zip(ys,primary)]
    result={'phase_gates':gates,'counts':[a[0] for a in counts],'partial_blocks':[a[1] for a in counts],'clusters':[v.clusters([(sp,{'new_rows':d['aligned17']}) for sp,d in g]) for g in folds],'models':{}}
    if not any(g['passed'] for g in gates.values()):return result
    X=[np.vstack([p.features(sp,d) for sp,d in g if d['recovered_rows']]) for g in folds];train=np.vstack(X[:2])
    for k in METHODS:
        if not gates[k]['passed']:continue
        y=q.labels(rows[k][0]+rows[k][1]);ok=np.isin(y,[REST,HOLD,RELEASE,TARGET])
        model=ie.model(train[ok],(y[ok]==TARGET).astype(int));scores=[t.predict(model,z,(1,0))[:,0] for z in X]
        z=v.risk_eval(ys,primary,scores);z['released_test']=z['test'] if z['gate'] else {k:(0,n) for k,(_,n) in z['test'].items()};result['models'][k]=z
    return result

def invasive(root,prior240,prior260,prior270):
    if digest(prior240)!=q.PRIOR or digest(prior260)!=l.PRIOR260 or digest(prior270)!=PRIOR270:raise ValueError('prior locks')
    old={r['run']:r['parts'] for r in json.loads(prior240.read_text())};old26={r['run']:r['parts'] for r in json.loads(prior260.read_text())['invasive']};old27={r['run']:r['parts'] for r in json.loads(prior270.read_text())['invasive']}
    man=root/'manifest-source.json';ent=json.loads(man.read_text());anchors,pres=p.primary_order(ent)
    assets=m.verified(root,man,[a['path'] for a in ent if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(w+'_') for w in pres)])
    records=[];locks=[];groups=defaultdict(list)
    for pre in pres:
        info,lk,sp=p.one_record(root,pre);parts=lk['parts'];assert json.loads(json.dumps(parts))==old[pre]
        x,z=q.force_pairs(root,pre,sp,parts);fit=parts[0]['end_bin'];models=[fit_scale(x[:fit,j],z[:fit,j]) for j in range(x.shape[1])]
        za=z*np.asarray([r['gain'] for r in models]);refs=lambda b:[(v.noise_fit(x[:fit,j]),v.noise_fit(b[:fit,j])) for j in range(x.shape[1])]
        rr,ra=refs(z),refs(za);newparts=[];sums=[];lkparts=[]
        losses={tag:[{'original':low_bins(x[a:b,j],z[a:b,j]),'aligned':low_bins(x[a:b,j],za[a:b,j])} for j in range(x.shape[1])] for tag,a,b in [('fit',0,fit),('suffix',fit,len(x))]}
        for i,d in enumerate(parts):
            a,b=d['start_bin'],d['end_bin'];fixed,ep,bd0=annotate(x[a:b],z[a:b],z[a:b],d,rr)
            before=old26[pre][i]['new_rows'];assert json.loads(json.dumps(fixed))==before and ep==old26[pre][i]['change_episodes']
            assert [[r['category'],r['level'],r['pair'],r['change_direction']] for r in fixed]==old27[pre][i]['ablation']['fixed17']
            ar,ae,bd=annotate(x[a:b],za[a:b],z[a:b],d,ra)
            idx=np.array([r['deadline']//50 for r in fixed]);common=(idx>=10)&(idx+7<=b-a)
            sums.append({'fixed17':l.summarize(fixed,ep,fixed,common,bd0),'aligned17':l.summarize(ar,ae,fixed,common,bd)})
            newparts.append(d|{'fixed17':fixed,'aligned17':ar});lkparts.append({'start_bin':a,'end_bin':b,'new_rows':ar,'change_episodes':ae})
        item={'run':pre,'subject':info['subject'],'hemisphere':info['hemisphere'],'seconds':info['seconds'],'anchor':pre in anchors,
              'scale':models,'losses':losses,'parts':sums,'phase_gates':{k:p.phase_gate([d[k] for d in newparts])['passed'] for k in METHODS},'evaluation':None}
        if pre in anchors:item['evaluation']=evaluate([[(sp,d)] for d in newparts])
        records.append(item);locks.append({'run':pre,'parts':lkparts});groups[info['subject']].append((item,{'parts':newparts},sp));print('verified',pre,item['phase_gates'],flush=True)
    cross={}
    for su,vals in sorted(groups.items()):
        g=p.choose_group(vals)
        if g is None:cross[su]={'eligible':False};continue
        a=g[0];cut=1+(len(g)-1)//2;aud=g[1:cut];test=g[cut:]
        folds=[[(a[2],a[1]['parts'][i])] for i in range(3)]+[[(w[2],d) for w in gg for d in w[1]['parts'][1:]] for gg in (aud,test)]
        cross[su]={'eligible':True,'source':a[0]['run'],'audit_runs':[w[0]['run'] for w in aud],'test_runs':[w[0]['run'] for w in test],'evaluation':evaluate(folds)}
    return {'dataset':'nm000405','assets':assets,'alpha':v.ALPHA,'nominal_independent_zero_error_n':cal.zero_needed(s.BUDGET,v.ALPHA),'runs':records,'cross':cross},locks

def phase_bins(events,n,trial):
    phase=np.zeros(n,np.int8);by=defaultdict(dict)
    for e in events:
        i=int(e['sample'])//50
        if 0<=i<n and trial[i]>=0:by[int(trial[i])].setdefault(e['trial_type'],int(e['sample']))
        # boundary marker may be trimmed; use chronological full-trial parser below instead
    current=None
    for e in events:
        kind=e['trial_type'];sm=int(e['sample'])
        if kind=='trial_start':current={'trial_start':sm}
        elif current is not None:
            current.setdefault(kind,sm)
            if kind=='trial_stop':
                for code,a,b in [(1,'fixation_reached_first','target_go'),(2,'target_reached_last','fixation_return_go')]:
                    if a not in current or b not in current:continue
                    lo=(current[a]+49)//50+1;hi=current[b]//50-1
                    if 0<=lo<hi<=n and trial[lo]>=0 and np.all(trial[lo:hi]==trial[lo]):phase[lo:hi]=code
                current=None
    return phase

def emg_force(root,prior270):
    prev={w['run']:w for w in json.loads(prior270.read_text())['external']}
    man=root/'manifest-source.json';ent=json.loads(man.read_text());pres=sorted(prev)
    assets=m.verified(root,man,[a['path'] for a in ent if a['path'] in ('README.md','dataset_description.json') or any(a['path'].startswith(w+'_') for w in pres)])
    result=[];locks=[]
    for pre in pres:
        P=lambda k:root/'raw'/(pre+k);ch=m.table(P('_channels.tsv'));me=json.loads(P('_emg.json').read_text())
        em=[i for i,w in enumerate(ch) if w['type']=='EMG' and w['status']=='good'];assert len(em)==13 and me['SamplingFrequency']==1000
        raw,di=v.read_bdf(P('_emg.bdf'),ch,me['RecordingDuration']);e=raw[:,:,em].std(1);fit=int(len(raw)*.4);events=m.table(P('_events.tsv'));trial,complete,unmatched=v.trial_bins(events,len(raw))
        phase=phase_bins(events,len(raw),trial);good=trial[:fit]>=0;er=np.quantile(e[:fit][good],.2,axis=0);ev=er>0
        qfit=(phase[:fit]==1)&good;nt=len(np.unique(trial[:fit][qfit]));ref=np.quantile(e[:fit][qfit][:,ev],.95,axis=0) if qfit.sum()>=40 and nt>=3 and ev.sum()>=2 else None
        idx=np.array(prev[pre]['deadline'])//50+fit;codes=[];support=[]
        for i in idx:
            phasew=phase[i-2:i+3];code=int(phasew[0]) if len(phasew)==5 and phasew[0]!=0 and np.all(phasew==phasew[0]) and np.all(trial[i-2:i+3]==trial[i]) else 0
            codes.append(code);support.append(None if ref is None or code==0 else bool((np.median(e[i-2:i+3,ev],axis=0)>np.maximum(ref,1.5*er[ev])).sum()>=2))
        res={}
        for method in ('fixed17','adaptive17'):
            a=np.array([w['methods'][method] for w in prev[pre]['axes']],int);low=a[:,:,1].astype(bool)
            res[method]={str(c):{'windows':int(np.sum(np.array(codes)==c)),'emg_supported_windows':None if ref is None or c==0 else sum(k==c and h is True for k,h in zip(codes,support)),
                    'low_axis_slots':int(low[:,np.array(codes)==c].sum()),'low_axis_supported':None if ref is None or c==0 else int(low[:,np.array([k==c and h is True for k,h in zip(codes,support)])].sum())} for c in (0,1,2)}
        result.append({'run':pre,'fit_fixation_bins':int(qfit.sum()),'fit_fixation_trials':nt,'reference_valid':ref is not None,'grid':len(idx),'methods':res,'complete_trials':complete,'unmatched':unmatched})
        locks.append({'run':pre,'deadline':prev[pre]['deadline'],'phase':codes,'emg_support':support})
    return {'dataset':'nm001093','reused':True,'assets':assets,'records':result},locks

def selection(entries):
    g=defaultdict(list)
    for a in entries:
        path=a['path']
        if not path.endswith('_ieeg.eeg') or not path.startswith('sub-'):continue
        k=tuple(path.split('/')[:2])+(re.search(r'task-([^_]+)',path)[1],)
        if k[2] in ('rest','simpleleft','simpleright'):g[k].append(path[:-len('_ieeg.eeg')])
    out=[min(a,key=lambda w:int(re.search(r'run-(\d+)',w)[1])) for k,a in sorted(g.items())]
    assert len(out)==42 and len(g)==42 and len({k[0] for k in g})==7;return out

def read_300(root,pre):
    P=lambda s:root/'raw'/(pre+s);ch=m.table(P('_channels.tsv'));head=P('_ieeg.vhdr').read_text();meta=json.loads(P('_ieeg.json').read_text())
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',head,re.M)
    names=[r['name'] for r in ch];assert [r[1] for r in h]==names and 'MULTIPLEXED' in head and 'IEEE_FLOAT_32' in head
    assert int(re.search(r'NumberOfChannels=(\d+)',head)[1])==len(ch) and abs(float(re.search(r'SamplingInterval=([\d.]+)',head)[1])-1e6/300)<.001 and meta['SamplingFrequency']==300
    assert 'DataFile='+P('_ieeg.eeg').name in head and 'MarkerFile='+P('_ieeg.vmrk').name in head
    assert sum(r['type']=='DBS' and r['status']=='good' for r in ch)==6
    assert all(ch[names.index(k)]['type']=='EMG' for k in ('EMG_L','EMG_R')) and ch[names.index('event')]['type']=='TRIG'
    path=P('_ieeg.eeg');assert path.stat().st_size%(4*len(ch))==0
    raw=np.memmap(path,dtype='<f4',mode='r').reshape(-1,len(ch))
    assert abs((len(raw)-1)/300-meta['RecordingDuration'])<.01 or abs(len(raw)/300-meta['RecordingDuration'])<.01
    return np.asarray(raw[:,[names.index('EMG_L'),names.index('EMG_R')]],float),np.asarray(raw[:,names.index('event')],float)

def emg_ref(raw):
    n=len(raw)//30;f=int(n*.4);a=raw[:f*30].reshape(f,30,2).std(1);a=a[np.isfinite(a).all(1)]
    if len(a)<40:return None,f*30
    md,lo,hi=np.quantile(a,[.5,.95,.99],axis=0)
    if (md<=0).any():return None,f*30
    return (lo,np.maximum(hi,1.5*md)),f*30

def emg_decision(raw,ref):
    if ref is None or raw.shape!=(150,2) or not np.isfinite(raw).all():return 'unknown',[False,False]
    lo,hi=ref;amp=raw.reshape(5,30,2).std(1);active=(amp>hi).sum(0)>=2;quiet=((amp<=lo).sum(0)>=4)&~active
    if active.all():
        c=coupled(raw[:,0][None,:],raw[:,1][None,:],0.,.85)[0]
        return ('common_mode' if c else 'bilateral'),active.tolist()
    if active[0] and quiet[1]:return 'left',active.tolist()
    if active[1] and quiet[0]:return 'right',active.tolist()
    if quiet.all():return 'quiet',active.tolist()
    return 'unknown',active.tolist()

def triggers(e):
    if not np.isfinite(e).all() or np.mean(e==0)<.75:return None,0,0
    nz=e!=0;edges=np.flatnonzero(nz&~np.r_[False,nz[:-1]])
    accepted=[]
    for i in edges:
        if not accepted or i-accepted[-1]>=150:accepted.append(int(i))
    keep=[i for i in accepted if i>=90 and i+60<=len(e)]
    return keep,int(len(edges)),len(accepted)-len(keep)

def external(root):
    man=root/'manifest-source.json';ent=json.loads(man.read_text());pres=selection(ent)
    frozen=json.loads((root/'selected-runs.json').read_text());assert pres==frozen
    names=[a['path'] for a in ent if a['path'] in ('README.md','dataset_description.json') or any(a['path'].startswith(w+'_') for w in pres)]
    assets=m.verified(root,man,names);recs=[];locks=[];group=defaultdict(dict)
    for pre in pres:
        su,session=pre.split('/')[:2];task=re.search(r'task-([^_]+)',pre)[1];group[(su,session)][task]=pre
    for (su,session),tasks in sorted(group.items()):
        raw,e=read_300(root,tasks['rest']);ref,start=emg_ref(raw);base={'subject':su,'session':session,'ref_valid':ref is not None,'fit_seconds':start/300,'ref':None if ref is None else [z.tolist() for z in ref],'records':[]}
        for task in ('rest','simpleleft','simpleright'):
            pre=tasks[task];a,b=(raw,e) if task=='rest' else read_300(root,pre);dro=0;edge=0
            if task=='rest':indices=list(range(start,len(a)-149,150));ready=True
            else:
                tr,edge,dro=triggers(b);ready=tr is not None;indices=[] if tr is None else tr
            cnt=Counter();naive=0;rows=[];target=task[6:] if task!='rest' else None
            for i in indices:
                window=a[i:i+150] if task=='rest' else a[i-90:i+60]
                status,active=emg_decision(window,ref);cnt[status]+=1
                if target is not None:naive+=int(active[0 if target=='left' else 1])
                rows.append({'sample':i,'status':status,'active':active})
            rec={'run':pre,'task':task,'seconds':len(a)/300,'events':len(indices),'trigger_supported':ready,'trigger_edges':edge,
                 'boundary_drop':dro,'zero_fraction':float(np.mean(b==0)),'counts':dict(cnt),'naive_intended_active':naive}
            base['records'].append(rec);locks.append({'run':pre,'rows':rows})
        recs.append(base);print('external new',su,session,flush=True)
    return {'dataset':'nm000416','version':'v1.0.3','assets':assets,'selected':pres,'subjects':7,'sessions':14,'unread_runs':89,'records':recs},locks

def main():
    a=argparse.ArgumentParser()
    for name in ('root','prior240','prior260','prior270','force-emg','external','lock','output'):a.add_argument('--'+name,type=Path,required=True)
    args=a.parse_args()
    if args.lock.exists() or args.output.exists():raise ValueError('existing results')
    r,lk=invasive(args.root,args.prior240,args.prior260,args.prior270);em,el=emg_force(args.force_emg,args.prior270);ex,xl=external(args.external)
    args.lock.write_text(json.dumps({'invasive':lk,'force_emg':el,'external':xl},indent=2)+'\n')
    paths=[Path(__file__),ROOT/'docs/v280-protocol.md',ROOT/'neuroimplant/local_force_baseline.py',args.external/'selected-runs.json']
    args.output.write_text(json.dumps({'seal':{str(x.relative_to(ROOT) if x.is_absolute() else x):digest(x) for x in paths},
                 'prior270_sha256':digest(args.prior270),'lock_sha256':digest(args.lock),'invasive':r,'force_emg':em,'external':ex},indent=2)+'\n')
if __name__=='__main__':main()
