"""Offline, causal EMG quality overlay; never grants command acceptance."""
import numpy as np
from . import way_physiology as w

MODES=('slow','hard','soft','combined')

def waveform(waves, fs=w.FS):
    """Completed 0.5 s windows, channels last; preserve nonfinite fault flag."""
    x=np.asarray(waves,float)
    if x.ndim!=3 or x.shape[1]!=w.STEP:raise ValueError('wave shape')
    finite=np.isfinite(x).all(1)
    z=np.where(np.isfinite(x),x,0.)
    sd=z.reshape(len(z),5,50,z.shape[-1]).std(2)
    sd=np.where(finite[:,None,:],sd,np.nan)
    flat=(np.mean(np.diff(z,axis=1)==0,axis=1)>=.95)|(np.ptp(z,axis=1)==0)
    p=np.abs(np.fft.rfft((z-z.mean(1,keepdims=True))*np.hanning(w.STEP)[None,:,None],axis=1))**2
    f=np.fft.rfftfreq(w.STEP,1/fs)
    den=p[:,(f>=20)&(f<=200)].sum(1)
    ratio=np.divide(p[:,(f>=48)&(f<=52)].sum(1),den,out=np.zeros_like(den),where=den>0)
    return sd,ratio,flat|~finite

def thresholds(ratio):
    return np.maximum(.35,np.quantile(ratio,.99,axis=0)+.10)

def stream(sd,ratio,fault,idx,segments,eligible,refs,qualified,line,slow,mode):
    """Mask only previously accepted slow-reference units; postdecision quiet update."""
    sd=np.asarray(sd,float);ratio=np.asarray(ratio,float);fault=np.asarray(fault,bool)
    idx=np.asarray(idx,int);seg=np.asarray(segments,int);eligible=np.asarray(eligible,bool)
    n,m=len(idx),len(refs)
    if (sd.shape!=(n,5,m) or ratio.shape!=(n,m) or fault.shape!=(n,m) or len(slow)!=n
        or len(seg)!=n or len(eligible)!=n or (np.diff(idx)<w.STEP).any() or (np.diff(seg)<0).any()
        or mode not in MODES):raise ValueError('invalid stream')
    q=np.asarray(qualified,bool);state=np.zeros(m,bool);buf=[[] for _ in refs];rows=[];events=[]
    hard=mode in ('hard','combined');soft=mode in ('soft','combined')
    for i,t in enumerate(idx):
        end=int(t+w.STEP);before=state.copy();causes=['none']*m
        rms=np.median(sd[i],axis=0)
        for j,r in enumerate(refs):
            if not q[j] or r is None:continue
            a=r['full']
            ishard=bool(fault[i,j] or not np.isfinite(rms[j]) or not np.isfinite(ratio[i,j]) or
                        (ratio[i,j]>line[j] and rms[j]>1.25*a['median']))
            buf[j]=[v for v in buf[j] if end-v[0]<=120*w.FS]
            if hard and ishard:
                state[j]=True;buf[j].clear();causes[j]='hard'
                if not before[j]:events.append({'sample':end,'channel':j,'kind':'isolate','cause':'hard'})
        applied=state.copy()
        ordinary=[j for j in slow[i]['ordinary_units'] if not applied[j]]
        for j,r in enumerate(refs):
            if not q[j] or r is None or not eligible[i] or causes[j]=='hard':continue
            a=r['full'];z=sd[i,:,j];qr=rms[j]/a['median']
            if not np.isfinite(qr):buf[j].clear();continue
            if soft and (qr>1.5 or qr<2/3):
                state[j]=True;buf[j].clear();causes[j]='soft'
                if not applied[j]:events.append({'sample':end,'channel':j,'kind':'isolate','cause':'soft'})
            elif applied[j]:
                ok=.8<=qr<=1.25 and np.mean(z<=a['q75'])>=.6 and np.max(z)<=a['high']
                # Soft-only ablation does not trigger on hard evidence but cannot use bad waveform to recover.
                ok=ok and not fault[i,j] and np.isfinite(ratio[i,j]) and not (ratio[i,j]>line[j] and rms[j]>1.25*a['median'])
                if not ok:buf[j].clear()
                else:
                    buf[j].append((end,int(seg[i]),float(qr)))
                    v=[x[2] for x in buf[j]]
                    if max(v)/min(v)>1.25:buf[j].clear()
                    elif len(v)>=3 and len({x[1] for x in buf[j]})>=2:
                        state[j]=False;causes[j]='released';events.append({'sample':end,'channel':j,'kind':'release','cause':'quiet','support':buf[j].copy()});buf[j].clear()
        rows.append({'sample':int(t),'ordinary_units':ordinary,'local':bool(ordinary),
                     'fast_before':before.tolist(),'fast_applied':applied.tolist(),'fast_after':state.tolist(),
                     'alert':[bool(a or b) for a,b in zip(slow[i]['alert'],applied)],'causes':causes})
    return rows,events

def perturb(x,idx,duration,scenario,anchor,seed):
    """Synthetic channel corruption of real sampled waveform, not device validation."""
    x=np.array(x,float,copy=True);idx=np.asarray(idx);n=len(x)
    transient=scenario.endswith('transient')
    mask=(idx>=.2*duration*w.FS)&((idx<.5*duration*w.FS) if transient else np.ones(n,bool))
    if scenario.startswith('sham'):pass
    elif scenario.startswith('up'):x[mask]*=2.
    elif scenario.startswith('down'):x[mask]*=.5
    elif scenario.startswith('gradual'):x[mask]*=(1+np.clip((idx[mask]/(duration*w.FS)-.2)/.3,0,1))[:,None,None]
    elif scenario.startswith('line'):
        t=(idx[mask,None]+np.arange(w.STEP)[None,:])/w.FS
        x[mask]+= (2*np.sqrt(2)*anchor*np.sin(2*np.pi*50*t))[:,:,None]
    elif scenario.startswith('broadband'):
        x[mask]+=np.random.default_rng(seed).normal(0,2*anchor,x[mask].shape)
    elif scenario.startswith('flat'):x[mask]=x[mask,:1,:]
    else:raise ValueError('scenario')
    return x,mask
