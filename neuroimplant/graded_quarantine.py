"""Offline local waveform grading, instantaneous decisions distinct from isolation."""
import numpy as np
from . import way_physiology as w

MODES=('instant','graded_legacy','graded_strict')

def stream(sd,ratio,fault,idx,segments,eligible,refs,qualified,line,slow,mode):
    sd=np.asarray(sd,float);ratio=np.asarray(ratio,float);fault=np.asarray(fault,bool)
    idx=np.asarray(idx,int);seg=np.asarray(segments,int);eligible=np.asarray(eligible,bool)
    n,m=len(idx),len(refs)
    if (sd.shape!=(n,5,m) or ratio.shape!=(n,m) or fault.shape!=(n,m) or len(slow)!=n
        or len(seg)!=n or len(eligible)!=n or (np.diff(idx)<w.STEP).any() or (np.diff(seg)<0).any()
        or mode not in MODES or len(line)!=m or len(qualified)!=m):raise ValueError('invalid stream')
    q=np.asarray(qualified,bool);state=np.zeros(m,bool)
    recent=[[] for _ in refs];watch=[[] for _ in refs];support=[[] for _ in refs];rows=[];events=[]
    graded=mode!='instant';strict=mode=='graded_strict'
    lo,hi,spread,need,nseg=(.9,1.1,1.15,6,3) if strict else (.8,1.25,1.25,3,2)
    for i,t in enumerate(idx):
        end=int(t+w.STEP);s=int(seg[i]);before=state.copy();hard=np.zeros(m,bool);grade=['unqualified']*m
        rms=np.median(sd[i],axis=0)
        contiguous=i>0 and t-idx[i-1]==w.STEP and seg[i]==seg[i-1]
        for j,r in enumerate(refs):
            if not q[j] or r is None:continue
            a=r['full'];severe=bool(fault[i,j] or not np.isfinite(rms[j]) or not np.isfinite(ratio[i,j]))
            spectral=bool(not severe and ratio[i,j]>line[j] and rms[j]>1.25*a['median'])
            hard[j]=severe or spectral;grade[j]='severe' if severe else 'spectral' if spectral else 'normal'
            if not contiguous:recent[j].clear()
            recent[j].append(grade[j]);recent[j]=recent[j][-4:]
            watch[j]=[x for x in watch[j] if end-x[0]<=60*w.FS]
            support[j]=[x for x in support[j] if end-x[0]<=120*w.FS]
            if hard[j]:support[j].clear()
        applied=before|hard
        ordinary=[j for j in slow[i]['ordinary_units'] if not applied[j]]
        for j,r in enumerate(refs):
            if not graded or not q[j] or r is None:continue
            a=r['full'];qr=rms[j]/a['median'];z=sd[i,:,j];cause=None
            v=recent[j]
            if len(v)>=2 and v[-2:]==['severe','severe']:cause='confirmed_severe'
            elif hard[j] and len(v)==4 and sum(x!='normal' for x in v)>=3 and v.count('spectral')>=2:cause='confirmed_spectral'
            if eligible[i] and not hard[j] and np.isfinite(qr):
                direction=1 if qr>1.5 else -1 if qr<2/3 else 0
                if direction:
                    repeat=any(old_dir==direction and old_seg!=s for _,old_seg,old_dir in watch[j])
                    watch[j]=[x for x in watch[j] if x[2]==direction]
                    watch[j].append((end,s,direction))
                    if repeat:cause=cause or 'confirmed_quiet'
                    if not before[j]:grade[j]='quiet_watch'
                elif .8<=qr<=1.25:watch[j].clear()
            if cause is not None:
                state[j]=True;support[j].clear();watch[j].clear()
                if not before[j]:events.append({'sample':end,'channel':j,'kind':'isolate','cause':cause})
            elif before[j] and eligible[i] and not hard[j]:
                ok=np.isfinite(qr) and lo<=qr<=hi and np.mean(z<=a['q75'])>=.6 and np.max(z)<=a['high']
                if not ok:support[j].clear()
                else:
                    support[j].append((end,s,float(qr)))
                    v=[x[2] for x in support[j]]
                    if max(v)/min(v)>spread:support[j].clear()
                    elif len(v)>=need and len({x[1] for x in support[j]})>=nseg:
                        state[j]=False;events.append({'sample':end,'channel':j,'kind':'release','cause':'quiet','support':support[j].copy()})
                        support[j].clear();watch[j].clear();recent[j].clear()
        rows.append({'sample':int(t),'ordinary_units':ordinary,'local':bool(ordinary),
                     'fast_before':before.tolist(),'fast_applied':applied.tolist(),'fast_after':state.tolist(),
                     'hard_mask':hard.tolist(),'grade':grade,
                     'alert':[bool(a or b) for a,b in zip(slow[i]['alert'],applied)]})
    return rows,events
