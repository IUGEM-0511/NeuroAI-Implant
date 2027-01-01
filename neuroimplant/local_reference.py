"""Independent local reference alerts and high-activity evidence; offline diagnostics only."""
from collections import Counter
import numpy as np
from . import background_drift as b, background_sufficiency as p, segmented_evidence as s

class LocalReference:
    """One independent eligibility state per physiological unit; thresholds immutable."""
    def __init__(self,refs,qualified,step=1024,fs=2048):
        # refs[j] maps views to a scalar reference; missing unit is never accepted.
        self.refs=refs
        self.qualified=np.asarray(qualified,bool)
        if len(refs)!=len(self.qualified):raise ValueError('reference count')
        self.qualified &= np.array([r is not None for r in refs])
        self.alert=np.zeros(len(refs),bool)
        self.history=[[] for _ in refs];self.last=-1;self.segment=-1
        self.step=step;self.age=60*fs
    def activity(self,views):
        fixed=[];ordinary=[];provisional=[]
        for j,r in enumerate(self.refs):
            if r is None:continue
            state=b.prev.side_state(views['full'][:,j],r['full']['q75'],r['full']['high'])
            if state not in p.STRONG:continue
            fixed.append(j)
            if self.qualified[j] and not self.alert[j]:ordinary.append(j)
            elif all(b.prev.side_state(views[k][:,j],r[k]['q75'],r[k]['high']) in p.STRONG for k in r):provisional.append(j)
        global_ok=bool(self.qualified.all() and not self.alert.any())
        return {'fixed_units':fixed,'ordinary_units':ordinary,'provisional_units':provisional,
                'fixed':bool(fixed),'global':bool(fixed and global_ok),'local':bool(ordinary),
                'provisional_only':bool(not ordinary and provisional),'qualified':self.qualified.tolist(),
                'alert':self.alert.tolist()}
    def consume(self,views,eligible,start,end,segment):
        if start<=self.last or end-start!=3*self.step or segment<self.segment:raise ValueError('non-disjoint, incomplete or out-of-order block')
        self.last=end;self.segment=segment
        if any(v.shape!=(4,5,len(self.refs)) for v in views.values()) or len(eligible)!=4:raise ValueError('incomplete block')
        outcomes=[];before=self.alert.tolist()
        for j,r in enumerate(self.refs):
            self.history[j]=[x for x in self.history[j] if end-x[0]<=self.age]
            if r is None:outcomes.append('no_anchor');continue
            good=np.asarray(eligible,bool)&np.logical_and.reduce([np.isfinite(views[k][:,:,j]).all(1) for k in r])
            if good.sum()<2:outcomes.append('insufficient_external');continue
            q=np.array([np.median(views[k][good,:,j])/r[k]['median'] for k in r])
            if not np.isfinite(q).all():outcomes.append('ambiguous');continue
            direction=1 if (q>1.25).all() else -1 if (q<.75).all() else 0
            if direction:
                repeat=any(seg!=segment and d==direction for _,seg,d in self.history[j])
                self.history[j].append((start,segment,direction))
                if repeat:self.alert[j]=True
                outcomes.append('repeated_discrepancy' if repeat else 'excursion')
            else:outcomes.append('ambiguous_view_conflict' if ((q<.75)|(q>1.25)).any() else 'anchor_consistent')
        return {'start':int(start),'end':int(end),'segment':int(segment),'events':outcomes,'before':before,'after':self.alert.tolist()}

def scalar_refs(fixed,first,second,counts):
    """Retain per-unit valid full anchors, qualify per half ratios across genuine views."""
    keys=tuple(fixed)
    n=next((len(x['median']) for x in fixed.values() if x is not None),0)
    refs=[];q=[]
    for j in range(n):
        if any(fixed[k] is None for k in keys):refs.append(None);q.append(False);continue
        r={k:{t:float(x[t][j]) for t in ('median','q75','high')} for k,x in fixed.items()}
        ok=min(counts)>=10 and all(first[k] is not None and second[k] is not None and
                   .8<=second[k]['median'][j]/first[k]['median'][j]<=1.25 for k in keys)
        refs.append(r);q.append(bool(ok))
    return refs,q

def stream(views,index,segments,eligible,refs,qualified,step,fs):
    idx=np.asarray(index,int);seg=np.asarray(segments,int)
    if len(idx)!=len(seg) or len(idx)!=len(eligible) or not (np.diff(idx)>0).all():raise ValueError('invalid time axis')
    if (np.diff(seg)<0).any():raise ValueError('invalid segment order')
    if not len(idx):return [],[]
    acc=LocalReference(refs,qualified,step,fs);rows=[];blocks=[]
    cuts=np.r_[0,np.flatnonzero((np.diff(idx)!=step)|(np.diff(seg)!=0))+1,len(idx)]
    for lo,hi in zip(cuts[:-1],cuts[1:]):
        for start in range(lo,hi,4):
            end=min(start+4,hi)
            for i in range(start,end):
                rows.append({'sample':int(idx[i]),'segment':int(seg[i])}|acc.activity({k:a[i] for k,a in views.items()}))
            if end-start==4:
                blocks.append(acc.consume({k:a[start:end] for k,a in views.items()},eligible[start:end],idx[start],idx[end-1],seg[start]))
            else:blocks.append({'start':int(idx[start]),'end':int(idx[end-1]),'segment':int(seg[start]),'partial':int(end-start)})
    return rows,blocks

def hyser_record(data,local,source,is_mvc,locked_rows,locked_blocks):
    _,old,blocks=s.record_audit(data,local,source,is_mvc)
    if old!=locked_rows or blocks!=locked_blocks:raise ValueError('v320 replay mismatch')
    if local and s.valid_anchor(local['fixed']):
        refs,q=scalar_refs(local['fixed'],local['first'],local['second'],local['common_counts'])
    else:refs,q=[None]*4,[False]*4
    ev=np.ones(len(data['index']),bool) if is_mvc else data['index']>=.4*data['n']
    idx=data['index'][ev];seg=np.r_[0,np.cumsum(np.diff(idx)!=1024)] if len(idx) else np.array([],int)
    rows,alerts=stream({k:v[ev] for k,v in data['features'].items()},idx,seg,(data['force'][ev]=='quiet')&data['stable'][ev],refs,q,1024,2048)
    out=[]
    for a,r in zip(old,rows):
        if a['sample']!=r['sample'] or r['fixed']!=(a['fixed']=='strong_or_burst'):raise ValueError('fixed comparator mismatch')
        out.append(r|{'force':a['force'],'v320':a['v320']['state']})
    return out,alerts,q
