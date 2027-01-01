"""Causal recovery of localized reference eligibility, not a command decoder."""
import numpy as np
from .local_reference import LocalReference

class ReversibleReference(LocalReference):
    """A unit can return to its original qualified reference, never learn a new high threshold."""
    def __init__(self,refs,qualified,step=1024,fs=2048):
        super().__init__(refs,np.array(qualified,bool,copy=True),step,fs)
        self.support=[[] for _ in refs]
        self.support_age=120*fs
        self.recovered=np.zeros(len(refs),int)
    def consume(self,views,eligible,start,end,segment):
        old=self.alert.copy()
        base=super().consume(views,eligible,start,end,segment)
        actions=[];used=[];n=[]
        for j,r in enumerate(self.refs):
            prior=self.support[j]
            self.support[j]=buf=[x for x in prior if end-x['start']<=self.support_age]
            chosen=[];action='not_alerted'
            if not self.qualified[j]:
                buf.clear();action='initially_unqualified'
            elif not old[j]:
                buf.clear();action='new_alert' if self.alert[j] else 'not_alerted'
            else:
                good=np.asarray(eligible,bool)&np.logical_and.reduce([np.isfinite(views[k][:,:,j]).all(1) for k in r])
                if good.sum()<2:
                    action='insufficient_external'
                else:
                    z={k:views[k][good,:,j].ravel() for k in r}
                    qr=np.array([np.median(z[k])/r[k]['median'] for k in r])
                    ok=bool(np.isfinite(qr).all() and ((qr>=.8)&(qr<=1.25)).all() and
                            all(np.mean(z[k]<=r[k]['q75'])>=.6 and np.max(z[k])<=r[k]['high'] for k in r))
                    if not ok:
                        buf.clear();action='contradiction'
                    else:
                        buf.append({'start':int(start),'end':int(end),'segment':int(segment),'windows':int(good.sum()),'ratios':qr.tolist()})
                        q=np.array([v['ratios'] for v in buf])
                        if (q.max(0)/q.min(0)>1.25).any():
                            buf.clear();action='inconsistent_blocks'
                        elif len(buf)>=3 and sum(v['windows'] for v in buf)>=6 and len({v['segment'] for v in buf})>=3:
                            chosen=buf.copy();buf.clear()
                            self.alert[j]=False;self.history[j]=[];self.recovered[j]+=1;action='released'
                        else:action='supported_buffered'
            actions.append(action);used.append(chosen);n.append(len(buf))
        return base|{'after':self.alert.tolist(),'recovery_actions':actions,'recovery_used':used,'recovery_buffered':n,'release_count':self.recovered.tolist()}

def paired_stream(views,index,segments,eligible,refs,qualified,step,fs):
    """Matched permanent and dynamic stream. External evidence used only AFTER block predictions."""
    idx=np.asarray(index,int);seg=np.asarray(segments,int);eligible=np.asarray(eligible,bool)
    if len(idx)!=len(seg) or len(idx)!=len(eligible) or len(idx)!=len(views['full']) or not (np.diff(idx)>0).all() or (np.diff(seg)<0).any():
        raise ValueError('invalid time axis')
    if not len(idx):return [],[],[],[]
    perm=LocalReference(refs,np.array(qualified,bool,copy=True),step,fs)
    dyn=ReversibleReference(refs,qualified,step,fs)
    old=[];new=[];ob=[];nb=[]
    cuts=np.r_[0,np.flatnonzero((np.diff(idx)!=step)|(np.diff(seg)!=0))+1,len(idx)]
    for lo,hi in zip(cuts[:-1],cuts[1:]):
        for start in range(lo,hi,4):
            end=min(start+4,hi)
            for i in range(start,end):
                f={k:a[i] for k,a in views.items()}
                ident={'sample':int(idx[i]),'segment':int(seg[i])}
                a=perm.activity(f);z=dyn.activity(f)
                assert a['fixed_units']==z['fixed_units'] and set(a['ordinary_units'])<=set(z['ordinary_units'])
                old.append(ident|a);new.append(ident|z|{'recovery_counts':dyn.recovered.tolist()})
            if end-start==4:
                args=({k:a[start:end] for k,a in views.items()},eligible[start:end],idx[start],idx[end-1],seg[start])
                ob.append(perm.consume(*args));nb.append(dyn.consume(*args))
            else:
                b={'start':int(idx[start]),'end':int(idx[end-1]),'segment':int(seg[start]),'partial':int(end-start)}
                ob.append(b);nb.append(b.copy())
    return old,new,ob,nb
