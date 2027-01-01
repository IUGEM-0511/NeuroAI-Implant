"""Causal, disjoint segment evidence and non-command activity diagnostics."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from . import background_sufficiency as prev, background_drift as b,motion_alignment as m
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
PRIOR_RESULT='c71c93791b48eff829ac2108ec130b74d35861f27bcbf99bf5d2ed821848b2c8'
PRIOR_LOCK='4fbce3fa775d59972413854f7d1772191354c2d6f0ba51bf35e23db2e39a1874'
VIEWS=prev.VIEWS
BLOCK=4
MAX_AGE=60*2048
def valid_anchor(ref):
    return ref is not None and all(ref[k] is not None for k in VIEWS)
def ratios(feat,mask,ref):
    return np.stack([np.median(feat[k][mask].reshape(-1,4),axis=0)/ref[k]['median'] for k in VIEWS])
def corroborated_excursion(q):
    # Same array and direction in three feature views, not causal sensor/physiology identification.
    return tuple((j,d) for j in range(4) for d,t in ((-1,q[:,j]<.75),(1,q[:,j]>1.25)) if bool(t.all()))
def strong_consensus(features,ref):
    sides=[b.states(features[k],ref[k]) for k in VIEWS]
    return any(all(s[j] in prev.STRONG for s in sides) for j in range(4))
def classify(features,ref,status,scale):
    if not valid_anchor(ref):return 'unqualified'
    state=b.peripheral_state(prev.candidate_states(features['full'],ref['full'],scale))
    if status=='qualified':return state
    if state=='strong_or_burst':
        return 'provisional_strong' if strong_consensus(features,ref) else 'unqualified'
    if status=='recovered_lower':return state
    return 'unqualified'
def block_evidence(feat,force,stable,ref):
    if not valid_anchor(ref):return {'reason':'no_anchor','stable':0,'supported':0}
    if any(feat[k].shape!=(BLOCK,5,4) for k in VIEWS) or len(force)!=BLOCK or len(stable)!=BLOCK:
        return {'reason':'partial','stable':0,'supported':0}
    finite=np.logical_and.reduce([np.isfinite(feat[k]).all((1,2)) for k in VIEWS])
    external=(np.asarray(force)=='quiet')&np.asarray(stable,dtype=bool)&finite
    n=int(external.sum())
    support=np.array([prev.support(f,s,{k:feat[k][i] for k in VIEWS},ref)=='supported_quiet' for i,(f,s) in enumerate(zip(force,stable))])&external
    ns=int(support.sum());base={'stable':n,'supported':ns}
    if n<2:return base|{'reason':'insufficient_external'}
    q=ratios(feat,external,ref)
    if not np.isfinite(q).all():return base|{'reason':'ambiguous_view_conflict'}
    excursion=corroborated_excursion(q)
    if excursion:return base|{'reason':'excursion','directions':[list(x) for x in excursion],'external_ratios':q.tolist()}
    if ((q<.75)|(q>1.25)).any():return base|{'reason':'ambiguous_view_conflict','external_ratios':q.tolist()}
    if ns<2:return base|{'reason':'insufficient_concordance'}
    q=ratios(feat,support,ref)
    if not np.isfinite(q).all() or ((q<.75)|(q>1.25)).any():return base|{'reason':'ambiguous_view_conflict'}
    return base|{'reason':'support','ratios':q.tolist()}
class Accumulator:
    def __init__(self,anchor,qualified):
        self.ref=anchor if valid_anchor(anchor) else None
        self.status=('qualified' if qualified else 'unqualified') if self.ref is not None else 'no_anchor'
        self.scale=np.ones(4);self.buffer=[];self.excursions=[];self.last=-1;self.last_segment=-1
    def observe(self,feature):return classify(feature,self.ref,self.status,self.scale)
    def consume(self,evidence,start,end,segment):
        # Only disjoint completed blocks in chronological order.
        if start<=self.last or end-start!=(BLOCK-1)*1024 or segment<self.last_segment:raise ValueError('non-disjoint, incomplete or out-of-order evidence')
        self.last=end;self.last_segment=segment
        old=self.status;old_scale=self.scale.copy()
        before=len(self.buffer);self.buffer=[x for x in self.buffer if end-x['start']<=MAX_AGE];expired=before-len(self.buffer)
        self.excursions=[x for x in self.excursions if end-x['start']<=MAX_AGE]
        r=evidence['reason'];event=r;used=[];repeated=False;cleared=0
        if r=='excursion':
            directions={tuple(x) for x in evidence['directions']}
            repeated=any(x['segment']!=segment and directions.intersection(x['directions']) for x in self.excursions)
            self.excursions.append({'start':start,'segment':segment,'directions':directions})
            cleared=len(self.buffer);self.buffer=[]
            if repeated:
                event='repeated_discrepancy'
                if self.status in ('qualified','recovered_lower'):self.status='suspended'
        elif r=='ambiguous_view_conflict':
            cleared=len(self.buffer);self.buffer=[]
        elif r=='support':
            self.buffer.append({'start':start,'end':end,'segment':segment,'supported':evidence['supported'],'ratios':np.asarray(evidence['ratios'])})
            if len(self.buffer)>6:
                expired+=len(self.buffer)-6;self.buffer=self.buffer[-6:]
            n=sum(x['supported'] for x in self.buffer)
            segs={x['segment'] for x in self.buffer}
            qs=np.stack([x['ratios'] for x in self.buffer])
            if (qs.max(0)/qs.min(0)>1.25).any():
                event='conflicting_blocks';cleared=len(self.buffer);self.buffer=[]
            elif len(self.buffer)>=3 and n>=8 and len(segs)>=2:
                target=np.clip(np.median(qs[:,0,:],axis=0),.9,1.1)
                ref=self.ref['full'];cap=np.minimum(1.1,(ref['q75']+ref['high'])/(2*ref['q75']))
                self.scale=np.clip(self.scale+np.clip(target-self.scale,-.025,.025),.9,cap)
                if self.status in ('unqualified','suspended'):self.status='recovered_lower'
                updated=bool(np.any(np.abs(self.scale-old_scale)>1e-12))
                event='accepted_changed' if updated else 'accepted_nochange'
                used=[{'start':x['start'],'end':x['end'],'segment':x['segment'],'supported':x['supported']} for x in self.buffer]
                self.buffer=[];self.excursions=[]
            else:event='support_buffered'
        return {'start':start,'end':end,'segment':segment,'evidence':evidence,'event':event,'before':old,'after':self.status,
                'scale_before':old_scale.tolist(),'scale_after':self.scale.tolist(),'expired':expired,'cleared':cleared,'buffered':len(self.buffer),
                'used':used,'promotion':old in ('unqualified','suspended') and self.status=='recovered_lower'}
def segmented_stream(data,mask,anchor,qualified):
    idx=data['index'][mask];feat={k:data['features'][k][mask] for k in VIEWS};force=data['force'][mask];stable=data['stable'][mask]
    assert len(idx)==len(force) and (np.diff(idx)>0).all()
    acc=Accumulator(anchor,qualified);rows=[];blocks=[]
    cuts=np.r_[0,np.flatnonzero(np.diff(idx)!=1024)+1,len(idx)]
    for segment,(lo,hi) in enumerate(zip(cuts[:-1],cuts[1:])):
        for st in range(lo,hi,BLOCK):
            stop=min(st+BLOCK,hi)
            for i in range(st,stop):
                w={k:feat[k][i] for k in VIEWS}
                # Current force is a diagnostic label only, never a decision input.
                state=acc.observe(w)
                support=prev.support(force[i],stable[i],w,acc.ref)
                rows.append({'sample':int(idx[i]),'segment':segment,'state':state,'reference':acc.status,'scale':acc.scale.tolist(),'anchor_support':support})
            if stop-st==BLOCK:
                info=block_evidence({k:feat[k][st:stop] for k in VIEWS},force[st:stop],stable[st:stop],acc.ref)
                blocks.append(acc.consume(info,int(idx[st]),int(idx[stop-1]),segment))
            else:
                blocks.append({'start':int(idx[st]),'end':int(idx[stop-1]),'segment':segment,'event':'partial','before':acc.status,'after':acc.status,'promotion':False,'used':[],'count':int(stop-st)})
    return rows,blocks
def record_audit(data,local,source=None,is_mvc=False):
    prior,old=prev.record_audit(data,local,source,is_mvc)
    ev=np.ones(len(data['index']),bool) if is_mvc else data['index']>=.4*data['n']
    anchor=local['fixed'] if local else None
    qualified=local['qualified'] if local else False
    rows,blocks=segmented_stream(data,ev,anchor,qualified)
    assert len(rows)==len(old)==int(ev.sum())
    counts=defaultdict(Counter);reference_counts=Counter()
    for a,z in zip(old,rows):
        assert a['sample']==z['sample']
        st=z['state'];oldst=a['candidate'];fix=a['fixed'];phase=z['reference']
        assert st not in ('strong_or_burst','provisional_strong') or fix=='strong_or_burst'
        if phase=='qualified':assert (st=='strong_or_burst')==(fix=='strong_or_burst')
        c=counts[a['force']];c['windows']+=1
        for name,value in [('fixed',fix),('old_dynamic',a['old_dynamic']),('v310',oldst),('v320',st),('reference',phase),('support',z['anchor_support'])]:c[name+'_'+value]+=1
        c['v310->v320_'+oldst+'->'+st]+=1
        reference_counts[phase]+=1
    events=Counter(u['event'] for u in blocks)
    return prior|{'segmented_counts':{k:dict(v) for k,v in counts.items()},'reference_counts':dict(reference_counts),
                  'segmented_events':dict(events),'promotions':sum(x['promotion'] for x in blocks),
                  'ever_recovered_lower':any(x['promotion'] for x in blocks),'expired_blocks':sum(x.get('expired',0) for x in blocks),
                  'cleared_blocks':sum(x.get('cleared',0) for x in blocks)},[dict(a)|{'v320':z} for a,z in zip(old,rows)],blocks
def audit(root,selection,av):
    results=[];locks=[];assets={}
    for cohort in ('development','prospective'):
        plan=selection[cohort];avail=av[cohort]
        assert set(avail['prefixes']).isdisjoint(avail['unavailable'])
        assert set(avail['prefixes'])|set(avail['unavailable'])==set(plan['prefixes'])
        assert set(avail['paths'])<=set(plan['paths'])
        assets[cohort]=m.verified(root,root/'manifest-source.json',avail['paths'])
        data={};fit={};bad={}
        for pre in avail['prefixes']:
            try:data[pre]=prev.read_record(root,pre)
            except (AssertionError,ValueError,KeyError,OSError) as e:bad[pre]={'status':'structural_failure','detail':type(e).__name__}
            if pre in data and pre.endswith('-random'):
                fit[pre]=prev.fit_local(data[pre]);fit[pre]['session2']='/ses-2/' in pre
        for pre in plan['prefixes']:
            base={'run':pre,'cohort':cohort,'task':pre.rsplit('-',1)[-1],'subject':pre.split('/')[0],'session':pre.split('/')[1]}
            if pre in avail['unavailable']:results.append(base|{'status':'unavailable','detail':avail['unavailable'][pre]});continue
            if pre in bad:results.append(base|bad[pre]);continue
            is_mvc=pre.endswith('-mvc');rand=pre.rsplit('-',1)[0]+'-random'
            local=fit.get(rand)
            source=fit.get(rand.replace('/ses-2/','/ses-1/').replace('_ses-2_','_ses-1_')) if '/ses-2/' in pre and not is_mvc else None
            r,rows,blocks=record_audit(data[pre],local,source,is_mvc)
            results.append(base|{'status':'analyzed'}|r);locks.append(base|{'rows':rows,'blocks':blocks})
            print(pre,r['reference_status'],r['segmented_events'],r['promotions'],flush=True)
    return {'assets':assets,'records':results},locks
def main():
    p=argparse.ArgumentParser()
    for k in ('data','availability','prior-result','prior-lock','output','lock'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();assert not a.output.exists() and not a.lock.exists()
    assert digest(a.prior_result)==PRIOR_RESULT and digest(a.prior_lock)==PRIOR_LOCK
    prior=json.loads(a.prior_result.read_text())['risk']
    assert prior['risk_budget']==.01 and prior['min_recall']==.1
    sel=json.loads((ROOT/'docs/v320-selection.json').read_text());av=json.loads(a.availability.read_text())
    r,l=audit(a.data,sel,av)
    a.lock.write_text(json.dumps(l,indent=2,allow_nan=False)+'\n')
    out={'risk':prior|{'v310_result_sha256':PRIOR_RESULT,'v310_lock_sha256':PRIOR_LOCK,'status':'unchanged_prior_policy_no_certificate','new_commands':0},
         'audit':r,'availability':av,'availability_sha256':digest(a.availability),'lock_sha256':digest(a.lock),
         'seal':{str(x.relative_to(ROOT)):digest(x) for x in (Path(__file__).resolve(),ROOT/'docs/v320-protocol.md',ROOT/'docs/v320-selection.json')}}
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
