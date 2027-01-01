"""Window-wise reference recovery using immutable thresholds and only elapsed evidence."""
import numpy as np
from .local_reference import LocalReference
from .reference_recovery import paired_stream

class WindowRecovery(LocalReference):
    def __init__(self,refs,qualified,step=1024,fs=2048):
        super().__init__(refs,np.array(qualified,bool,copy=True),step,fs)
        self.support=[[] for _ in refs];self.support_age=120*fs
        self.recovered=np.zeros(len(refs),int)
    def consume(self,views,eligible,start,end,segment):
        eligible=np.asarray(eligible,bool);n=len(eligible)
        if n not in (1,2,3,4) or end-start!=(n-1)*self.step or start<=self.last or segment<self.segment:
            raise ValueError('invalid block')
        if any(a.shape!=(n,5,len(self.refs)) for a in views.values()):raise ValueError('invalid features')
        old=self.alert.copy()
        if n==4:base=super().consume(views,eligible,start,end,segment)
        else:
            self.last=end;self.segment=segment
            base={'start':int(start),'end':int(end),'segment':int(segment),'partial':n,
                  'events':['partial']*len(self.refs),'before':old.tolist(),'after':self.alert.tolist()}
        actions=[];used=[];counts=[];detail=[]
        for j,r in enumerate(self.refs):
            self.support[j]=buf=[x for x in self.support[j] if end-x['sample']<=self.support_age]
            choice=[];act='not_alerted';window_actions=[]
            if not self.qualified[j]:
                buf.clear();act='initially_unqualified'
            elif not old[j]:
                buf.clear();act='new_alert' if self.alert[j] else 'not_alerted'
            elif base['events'][j] in ('excursion','repeated_discrepancy','ambiguous_view_conflict'):
                buf.clear();act='block_contradiction'
            else:
                for i,flag in enumerate(eligible):
                    if not flag or not all(np.isfinite(views[k][i,:,j]).all() for k in r):
                        window_actions.append('insufficient_external');continue
                    z={k:views[k][i,:,j] for k in r}
                    q=np.array([np.median(z[k])/r[k]['median'] for k in r])
                    ok=bool(np.isfinite(q).all() and ((q>=.8)&(q<=1.25)).all() and
                            all(np.mean(z[k]<=r[k]['q75'])>=.6 and np.max(z[k])<=r[k]['high'] for k in r))
                    if not ok:
                        buf.clear();window_actions.append('contradiction');continue
                    buf.append({'sample':int(start+i*self.step),'segment':int(segment),'ratios':q.tolist()})
                    qq=np.array([x['ratios'] for x in buf])
                    if (qq.max(0)/qq.min(0)>1.25).any():
                        buf.clear();window_actions.append('inconsistent');continue
                    window_actions.append('supported')
                if len(buf)>=6 and len({v['segment'] for v in buf})>=3:
                    choice=buf.copy();buf.clear();self.alert[j]=False;self.history[j]=[];self.recovered[j]+=1;act='released'
                elif 'contradiction' in window_actions or 'inconsistent' in window_actions:act='window_contradiction'
                elif 'supported' in window_actions:act='supported_buffered'
                else:act='insufficient_external'
            actions.append(act);used.append(choice);counts.append(len(buf));detail.append(window_actions)
        return base|{'after':self.alert.tolist(),'recovery_actions':actions,'recovery_used':used,'recovery_buffered':counts,
                     'release_count':self.recovered.tolist(),'window_actions':detail}

def candidate_stream(views,index,segments,eligible,refs,qualified,step,fs):
    idx=np.asarray(index,int);seg=np.asarray(segments,int);good=np.asarray(eligible,bool)
    if len(idx)!=len(seg) or len(idx)!=len(good) or any(len(a)!=len(idx) for a in views.values()) or not (np.diff(idx)>0).all() or (np.diff(seg)<0).any():
        raise ValueError('invalid time axis')
    if not len(idx):return [],[]
    acc=WindowRecovery(refs,qualified,step,fs);rows=[];blocks=[]
    cuts=np.r_[0,np.flatnonzero((np.diff(idx)!=step)|(np.diff(seg)!=0))+1,len(idx)]
    for lo,hi in zip(cuts[:-1],cuts[1:]):
        for i in range(lo,hi,4):
            j=min(i+4,hi)
            for k in range(i,j):
                rows.append({'sample':int(idx[k]),'segment':int(seg[k])}|acc.activity({v:x[k] for v,x in views.items()})|{'recovery_counts':acc.recovered.tolist()})
            blocks.append(acc.consume({v:x[i:j] for v,x in views.items()},good[i:j],idx[i],idx[j-1],seg[i]))
    return rows,blocks
