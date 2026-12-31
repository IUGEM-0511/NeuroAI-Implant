"""Offline, force-supported plateau/change proxies and conservative block risk (v2.5)."""
import argparse,json,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from . import force_phases as p, force_drift as fd, motion_alignment as m, risk as r, intent_evidence as ie, temporal as t, fewshot as f, sequential as s, calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
REST,HOLD,TARGET,RELEASE,UNKNOWN=p.REST,p.HOLD,p.TARGET,p.RELEASE,p.UNKNOWN
CHANGE=7
ALPHA=.05/(16*2*3*16)
PRIOR='5cb4ce55a2d6d76ec1890db7503e0b87ca1ea169017f3aafcc436a6a1ce53832'
def engagement(x):
    """Offline support: witnessed rest, sustained entry, no extrapolation over missing/low bins."""
    x=np.asarray(x,float);out=np.full(len(x),-1,int);anchors=[];quiet=0;armed=False;active=-1
    for i,q in enumerate(x):
        if not np.isfinite(q):quiet=0;armed=False;active=-1;continue
        if q<.15:active=-1
        if q<=.1:
            quiet+=1
            if quiet>=10:armed=True
        else:quiet=0
        if active<0 and armed and q>=.2:
            armed=False
            if i+10<=len(x) and np.all(x[i:i+10]>=.2):
                active=i;anchors.append(i)
        if active>=0:out[i]=active
    return out,np.asarray(anchors,int)

def paired_engagement(x,z):
    a,aa=engagement(x);b,bb=engagement(z);out=np.full(len(x),-1,int)
    for v in aa:
        q=bb[abs(bb-v)<=2]
        if len(q)==1 and np.sum(abs(aa-q[0])<=2)==1:out[(a==v)&(b==q[0])]=max(v,q[0])
    return out

def plateau(v):
    return len(v)>0 and np.isfinite(v).all() and np.min(v)>=.2 and np.ptp(v)<=.08+1e-12

def other_quiet(x,z,j,a,b):
    ids=[k for k in range(x.shape[1]) if k!=j]
    return not ids or bool(np.all(x[a:b,ids]<=.1) and np.all(z[a:b,ids]<=.1))

def support(e,a,b):
    return a>=0 and b<=len(e) and a<b and e[a]>=0 and bool(np.all(e[a:b]==e[a]))

def blocked(a,b,intervals):
    return any(a*50 < hi and b*50 > lo for lo,hi in intervals)

def change_candidates(x,z,e,quiet,intervals):
    """Plateau-to-plateau step candidates in an ongoing episode; reference is POST-gap, not onset."""
    x=np.asarray(x);z=np.asarray(z);n=len(x)
    if n<24:return []
    X=sliding_window_view(x,24);Z=sliding_window_view(z,24)
    a,b=X[:,:10],X[:,14:];c,d=Z[:,:10],Z[:,14:]
    valid=lambda q:np.isfinite(q).all(1)&(q.min(1)>=.2)&(np.ptp(q,axis=1)<=.08+1e-12)
    diff=np.median(b,axis=1)-np.median(a,axis=1);difz=np.median(d,axis=1)-np.median(c,axis=1)
    ids=sliding_window_view(e,24);ok=valid(a)&valid(b)&valid(c)&valid(d)&(ids[:,0]>=0)&np.all(ids==ids[:,:1],axis=1)
    ok &= ((diff>=.15)&(difz>=.15))|((diff<=-.15)&(difz<=-.15))
    # Exclude competing hand and known onset/release intervals for entire support.
    raw=[]
    for j in np.flatnonzero(ok):
        i=int(j+14)
        if quiet(j,j+24) and not blocked(j,j+24,intervals):
            raw.append((i,1 if diff[j]>0 else -1))
    # Collapse contiguous reference bins; discard ambiguous near opposite directions;
    # suppress near duplicate same-direction candidates, keep earliest.
    groups=[]
    for i,d0 in raw:
        if not groups or i>groups[-1][2]+1 or groups[-1][1]!=d0:groups.append([i,d0,i])
        else:groups[-1][2]=i
    bad=set()
    for k,g in enumerate(groups):
        for l in range(k+1,len(groups)):
            h=groups[l]
            if h[0]-g[0]>=10:break
            if g[1]!=h[1]:bad.update((k,l))
    out=[]
    for k,(i,d0,_) in enumerate(groups):
        if k not in bad and (not out or i-out[-1][0]>=10):out.append((i,d0))
    return out

def annotate(x,z,old):
    """Same paired channel evidence. Preserve quiet/target/release, annotate possible changes as unknown intent."""
    n,c=x.shape
    intervals=[tuple(v) for k in ('raw_intervals','clean_intervals','release_intervals') for v in old[k]]
    ee=[paired_engagement(x[:,j],z[:,j]) for j in range(c)]
    changes=[]
    for j,e in enumerate(ee):
        for i,d in change_candidates(x[:,j],z[:,j],e,lambda a,b:other_quiet(x,z,j,a,b),intervals):
            changes.append({'reference_bin':i,'direction':d,'pair':j,'assigned':False})
    changes.sort(key=lambda q:(q['reference_bin'],q['pair']))
    # Explicit force-change support overlap with hold forecast support.
    change_windows=[(v['reference_bin']-14,v['reference_bin']+10) for v in changes]
    rows=[]
    for a,b,o0 in zip(old['raw_rows'],old['clean_rows'],old['recovered_rows']):
        d=o0['deadline'];i=d//50;base=o0['category'];u=dict(o0);u.update(change=False,level=None,pair=None,change_direction=None)
        if base in (HOLD,UNKNOWN):
            u['category']=UNKNOWN;u['interval']=None
            ev=[q for q in changes if d+150<=q['reference_bin']*50 and (q['reference_bin']+1)*50<=d+350 and support(ee[q['pair']],i-4,i)]
            if len(ev)==1:
                q=ev[0];assert not q['assigned'];q['assigned']=True
                u.update(change=True,pair=q['pair'],change_direction=q['direction'])
            elif a['category'] in (HOLD,UNKNOWN) and b['category'] in (HOLD,UNKNOWN):
                left,right=i-20,i+7
                if left>=0 and right<=n and not blocked(left,right,intervals) and not any(left<v and right>u0 for u0,v in change_windows):
                    eligible=[]
                    for j,e in enumerate(ee):
                        xx=x[left:right,j];zz=z[left:right,j]
                        if support(e,left,right) and other_quiet(x,z,j,left,right) and plateau(xx) and plateau(zz) and abs(np.median(xx)-np.median(zz))<=.15:
                            eligible.append((j,'low' if max(np.median(xx),np.median(zz))<.5 else 'high_or_mixed'))
                    if len(eligible)==1:
                        j,l=eligible[0];u.update(category=HOLD,level=l,pair=j)
        rows.append(u)
    assert all(q['category']==b['category'] for q,b in zip(rows,old['recovered_rows']) if b['category'] in (REST,TARGET,RELEASE))
    return rows,changes

def labels(rows):
    return np.asarray([CHANGE if q.get('change',False) else q['category'] for q in rows],int)

def blocks(parts):
    ids=[];offset=0;short=0
    for a in parts:
        n=len(a);ids.extend((np.arange(n)//5+offset).tolist());offset+=(n+4)//5;short+=int(n%5!=0)
    return np.asarray(ids,int),short

def measure(y,group,score,threshold):
    y=np.asarray(y,int);score=np.asarray(score);group=np.asarray(group,int)
    if len(y)!=len(score) or len(group)!=len(y) or np.any(np.diff(group)<0):raise ValueError('grid')
    q={};cmd=(score>0)&(score>=threshold);bad=cmd&(y!=TARGET)
    masks={'all':np.ones(len(y),bool),'negative':y!=TARGET,'rest':y==REST,'hold':y==HOLD,'release':y==RELEASE,'unknown':(y==UNKNOWN)|(y==CHANGE),'change':y==CHANGE}
    # All or per-state risk in each block. Include blocks with target and background, so false
    # accepts surrounding otherwise valid targets remain errors.
    size=int(group[-1]+1) if len(group) else 0
    def any_group(mask):return np.bincount(group,weights=mask.astype(int),minlength=size)>0
    for k,v in masks.items():
        e=bad&v;q['slot_'+k]=(int(e.sum()),int(v.sum()))
        q['event_'+k]=(int(any_group(e).sum()),int(any_group(v).sum()))
    # Locked force onset intervals are unique: a single forecast slot per target.
    rc=int((cmd&(y==TARGET)).sum());nn=int((y==TARGET).sum())
    q['slot_recall']=q['event_recall']=(rc,nn)
    return q

def tune(y,g,score,joint):
    best=None;diag=None;bt=dt=2.
    for th in np.r_[2.,np.unique(score[score>0])[::-1]]:
        q=measure(y,g,score,th);q={k:v for k,v in q.items() if joint or k.startswith('slot_')}
        risk=[a/n if n else 0. for k,(a,n) in q.items() if not k.endswith('recall')]
        rc,n=q['slot_recall']
        if not n or rc<n*s.RECALL-1e-10:continue
        rank=(rc,-q['slot_all'][0],float(th))
        if max(risk)<=s.BUDGET+1e-12 and (best is None or rank>best):best=rank;bt=float(th)
        dr=(-max(risk),-q['slot_all'][0],rc,float(th))
        if diag is None or dr>diag:diag=dr;dt=float(th)
    return {'feasible':best is not None,'threshold':bt if best is not None else dt if diag is not None else 2.,'joint':joint}

def nominal_bounds(q):
    return {k:(f.bounds({'recall':v},ALPHA)['recall'] if k.endswith('recall') else f.bounds({'risk':v},ALPHA)['risk']) for k,v in q.items()}

def risk_eval(ys,gs,scores,joint):
    pol=tune(ys[2],gs[2],scores[2],joint);th=pol['threshold'] if pol['feasible'] else 2.
    auc=measure(ys[3],gs[3],scores[3],th);lim=nominal_bounds(auc)
    gate=bool(pol['feasible'] and all(n>0 for _,n in auc.values()) and all(v>=s.RECALL if k.endswith('recall') else v<=s.BUDGET for k,v in lim.items()))
    test=measure(ys[4],gs[4],scores[4],th);diag=measure(ys[4],gs[4],scores[4],pol['threshold'])
    return {'policy':pol,'tune':measure(ys[2],gs[2],scores[2],pol['threshold']),'audit':auc,'audit_bounds':lim,'gate':gate,
            'test':test,'released_test':test if gate else {k:(0,n) for k,(_,n) in test.items()},'diagnostic_test':diag,
            'audit_shortfall':{k:max(0,cal.zero_needed(s.BUDGET,ALPHA)-n) for k,(_,n) in auc.items() if not k.endswith('recall')}}

def eval_folds(folds):
    # Each item same montage (spec, partition); old and candidate labels use exactly same deadlines.
    newparts=[[q['new_rows'] for _,q in group] for group in folds];oldparts=[[q['recovered_rows'] for _,q in group] for group in folds]
    flatten=lambda pp:[[q for v in part for q in v] for part in pp]
    nr,orr=flatten(newparts),flatten(oldparts)
    oldgate=p.phase_gate(orr);gate=p.phase_gate(nr)
    gs=[];shorts=[];ys=[]
    for parts in newparts:
        g,sh=blocks(parts);gs.append(g);shorts.append(sh);ys.append(labels([q for part in parts for q in part]))
    candidates=[measure(y,g,np.zeros(len(y)),2.) for y,g in zip(ys,gs)]
    result={'old_gate':oldgate,'new_gate':gate,'candidate_counts':candidates,'partial_blocks':shorts,'models':{}}
    if not (oldgate['passed'] or gate['passed']):return result
    xx=[np.vstack([p.features(spec,q) for spec,q in group if q['recovered_rows']]) for group in folds]
    X=np.vstack(xx[:2])
    for name,enabled,fitparts,joints in [('baseline',oldgate['passed'],orr,[True]),('revised',gate['passed'],nr,[False,True])]:
        if not enabled:continue
        Y=labels(fitparts[0]+fitparts[1]);ok=np.isin(Y,[REST,HOLD,RELEASE,TARGET])
        model=ie.model(X[ok],(Y[ok]==TARGET).astype(int));scores=[t.predict(model,v,(1,0))[:,0] for v in xx]
        for joint in joints:
            result['models'][name+('_joint' if joint else '_window')]=risk_eval(ys,gs,scores,joint)
    return result

def force_pairs(root,run,spec,parts):
    pre=root/'raw'/run;ch=m.table(Path(str(pre)+'_channels.tsv'));names=[q['name'] for q in ch]
    pairs=[(names.index('MOV_'+ss),names.index('MOV_'+ss+'_CLEAN')) for ss in ('LEFT','RIGHT') if 'MOV_'+ss in names and 'MOV_'+ss+'_CLEAN' in names]
    raw=np.memmap(spec['file'],dtype='<f4',mode='r').reshape(-1,spec['channels']);n=len(raw)//50
    xf=np.median(raw[:n*50,[a for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
    cf=np.median(raw[:n*50,[b for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
    ra,rb,rv=fd.ranges(xf,parts[0]['end_bin']);ca,cb,cv=fd.ranges(cf,parts[0]['end_bin']);v=rv&cv
    # Invalid pairs remain NaN, so they cannot constitute quiet corroboration for another hand.
    x=np.full(xf.shape,np.nan);z=np.full(cf.shape,np.nan)
    x[:,v]=np.maximum(0,(abs(xf[:,v])-ra[v])/rb[v]);z[:,v]=np.maximum(0,(abs(cf[:,v])-ca[v])/cb[v])
    return x,z

def summary(old,rows,changes):
    base=old['recovered_rows'];return {'old':p.tally(base),'new':p.tally(rows),'changes':len(changes),'assigned_changes':sum(q['assigned'] for q in changes),
       'rising':sum(q['direction']==1 for q in changes),'falling':sum(q['direction']==-1 for q in changes),
       'recovered_hold':sum(b['category']==UNKNOWN and q['category']==HOLD for b,q in zip(base,rows)),
       'lost_hold':sum(b['category']==HOLD and q['category']!=HOLD for b,q in zip(base,rows)),
       'low_hold':sum(q['level']=='low' for q in rows),'high_mixed_hold':sum(q['level']=='high_or_mixed' for q in rows)}

def auxiliary(root):
    manifest=root/'manifest-source.json';entries=json.loads(manifest.read_text());pres=fd.select(entries)
    names=['README.md','LICENSE','dataset_description.json']+[a['path'] for a in entries if any(a['path'].startswith(v+'_') for v in pres)]
    assets=m.verified(root,manifest,names);results=[];locks=[]
    for pre in pres:
        P=lambda q:root/'raw'/(pre+q);ch=m.table(P('_channels.tsv'));ids=lambda s:[i for i,v in enumerate(ch) if v['name'].startswith(s) and v['status']=='good']
        emg,force,acc=(ids(s) for s in ('EMG','FORCE','ACC'));assert (len(emg),len(force),len(acc))==(12,6,36)
        (ex,fx,gx,gv),nm,seconds=fd.bdf_bins(P('_emg.bdf'),emg,force,acc)
        assert nm==[q['name'] for q in ch] and json.loads(P('_emg.json').read_text())['SamplingFrequency']==2000
        assert np.isfinite(ex).all() and np.isfinite(fx).all()
        edges=[int(len(ex)*f) for f in (0,.4,.55,.7,.85,1)];a,b,v=fd.ranges(fx,edges[1]);ref=np.quantile(ex[:edges[1]],.2,axis=0);ve=np.isfinite(ref)&(ref>0)
        assert ve.sum()>=2 and v.any();em=ex[:,ve]/ref[ve];force=(np.maximum(0,(abs(fx[:,v])-a[v])/b[v]))
        streams=[(str(j),force[:,k]) for k,j in enumerate(np.flatnonzero(v))]+[('aggregate',force.max(1))]
        details=[];recs=[]
        for stream,x in streams:
            for split,(a0,b0) in enumerate(zip(edges,edges[1:])):
                q=x[a0:b0];e,_=engagement(q);ev=change_candidates(q,q,e,lambda a,b:True,[]);em0=em[a0:b0];holds=[]
                for ms in range(400,len(q)*50-350+1,200):
                    i=ms//50;l,u=i-20,i+7
                    if l>=0 and u<=len(q) and support(e,l,u) and plateau(q[l:u]) and not any(l<j+10 and u>j-14 for j,_ in ev):
                        md=np.median(em0[l:u],axis=0);holds.append({'deadline':ms,'low':bool(np.median(q[l:u])<.5),'emg_supported':bool((md>=1.5).sum()>=2)})
                events=[]
                for i,d in ev:
                    before=np.median(em0[i-14:i-4],axis=0);after=np.median(em0[i:i+10],axis=0)
                    ratio=after/np.maximum(before,1e-12)
                    # require EMG activity both before and after; directional concordance independently.
                    active=bool((before>=1.5).sum()>=2 and (after>=1.5).sum()>=2)
                    directional=bool(((ratio>=1.2) if d==1 else (ratio<=1/1.2)).sum()>=2)
                    events.append({'reference_bin':i,'direction':d,'emg_active':active,'emg_directional':directional,'emg_supported':active and directional})
                details.append({'stream':stream,'split':split,'holds':len(holds),'low_holds':sum(h['low'] for h in holds),'hold_emg_supported':sum(h['emg_supported'] for h in holds),'low_hold_emg_supported':sum(h['low'] and h['emg_supported'] for h in holds),'changes':len(events),'changes_supported':sum(q['emg_supported'] for q in events),'rising':sum(q['direction']==1 for q in events),'falling':sum(q['direction']==-1 for q in events)})
                recs.append({'stream':stream,'split':split,'holds':holds,'changes':events})
        results.append({'run':pre,'seconds':seconds,'details':details});locks.append({'run':pre,'details':recs})
        print('auxiliary',pre,flush=True)
    return {'dataset':'nm001298','invasive':False,'assets':assets,'records':results},locks

def run(root,prior,aux):
    if digest(prior)!=PRIOR:raise ValueError('prior lock changed')
    old={q['run']:q['parts'] for q in json.loads(prior.read_text())};manifest=root/'manifest-source.json';entries=json.loads(manifest.read_text());anchors,pres=p.primary_order(entries)
    names=[a['path'] for a in entries if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(v+'_') for v in pres)]
    assets=m.verified(root,manifest,names);infos=[];locks=[];groups=defaultdict(list)
    for pre in pres:
        info,lk,sp=p.one_record(root,pre);parts=lk['parts'];assert json.loads(json.dumps(parts))==old[pre]
        x,z=force_pairs(root,pre,sp,parts);newparts=[];sm=[]
        for q in parts:
            a,b=q['start_bin'],q['end_bin'];rows,events=annotate(x[a:b],z[a:b],q)
            sm.append(summary(q,rows,events));newparts.append(q|{'new_rows':rows,'change_events':events})
        row={'run':pre,'subject':info['subject'],'hemisphere':info['hemisphere'],'seconds':info['seconds'],'anchor':pre in anchors,'parts':sm,'old_gate':p.phase_gate([q['recovered_rows'] for q in newparts]),'new_gate':p.phase_gate([q['new_rows'] for q in newparts]),'models':None}
        if pre in anchors:row['models']=eval_folds([[(sp,q)] for q in newparts])
        groups[info['subject']].append((row,{'parts':newparts},sp));infos.append(row)
        locks.append({'run':pre,'parts':[{'start_bin':q['start_bin'],'end_bin':q['end_bin'],'new_rows':q['new_rows'],'change_events':q['change_events']} for q in newparts]})
        print('verified',pre,row['new_gate']['passed'],flush=True)
    cross={}
    for su,vals in sorted(groups.items()):
        g=p.choose_group(vals)
        if g is None:cross[su]={'eligible':False};continue
        a=g[0];cut=1+(len(g)-1)//2;aud=g[1:cut];test=g[cut:]
        folds=[[(a[2],a[1]['parts'][i])] for i in range(3)]+[[(z0[2],q) for z0 in v for q in z0[1]['parts'][1:]] for v in (aud,test)]
        cross[su]={'eligible':True,'source':a[0]['run'],'audit_runs':[z0[0]['run'] for z0 in aud],'test_runs':[z0[0]['run'] for z0 in test],'results':eval_folds(folds)}
    auxres,auxlock=auxiliary(aux)
    return {'dataset':'nm000405','version':'v1.0.3','prior_sha256':digest(prior),'manifest_sha256':digest(manifest),'assets':assets,'alpha':ALPHA,'nominal_independent_zero_error_n':cal.zero_needed(s.BUDGET,ALPHA),'runs':infos,'cross':cross,'auxiliary':auxres}, {'invasive':locks,'auxiliary':auxlock}

def main():
    arg=argparse.ArgumentParser();arg.add_argument('--root',type=Path,required=True);arg.add_argument('--prior',type=Path,required=True);arg.add_argument('--aux',type=Path,required=True);arg.add_argument('--lock',type=Path,required=True);arg.add_argument('--output',type=Path,required=True);a=arg.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.prior,a.aux);a.lock.write_text(json.dumps(l,indent=2)+'\n')
    paths=[Path(__file__),ROOT/'neuroimplant/force_phases.py',ROOT/'neuroimplant/force_drift.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v250-protocol.md']
    a.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in paths},'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
