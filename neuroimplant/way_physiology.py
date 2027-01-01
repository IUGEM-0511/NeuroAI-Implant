"""BDF multimodal cross-apparatus audit; no neural/intent outputs."""
import json
from collections import defaultdict,Counter
import numpy as np
from . import motion_alignment as m, background_drift as b
from .local_reference import stream
EMG=('EMG_AD','EMG_BR','EMG_FD','EMG_CED','EMG_FDI')
FORCE=tuple(f'F{axis}{j}' for axis in 'XYZ' for j in (1,2))
POS=tuple(f'P{axis}{j}' for j in range(1,5) for axis in 'xyz')
SELECT=EMG+FORCE+POS+('ParticipantLED',)
FS=500;STEP=250
def read_bdf(path,names,select):
    with path.open('rb') as f:
        h=f.read(256)
        if len(h)!=256 or h[:8]!=b'\xffBIOSEMI':raise ValueError('BDF magic')
        n=int(h[252:256]);hb=int(h[184:192]);nr=int(h[236:244]);dur=float(h[244:252])
        if hb!=256*(n+1) or nr<=0 or dur<=0:raise ValueError('BDF header')
        meta=f.read(hb-256)
        body=f.read()
    cur=0
    def field(w):
        nonlocal cur
        a=[meta[cur+i*w:cur+(i+1)*w].decode('ascii').strip() for i in range(n)];cur+=n*w
        return a
    label=field(16);field(80);unit=field(8)
    pmin=np.array(field(8),float);pmax=np.array(field(8),float)
    dmin=np.array(field(8),float);dmax=np.array(field(8),float)
    field(80);ns=np.array(field(8),int);field(32)
    if [x for x in label if x!='BDF Annotations']!=names or len(set(label))!=n:raise ValueError('channel order')
    if len(body)!=nr*int(ns.sum())*3:raise ValueError('BDF record size')
    offsets=np.r_[0,np.cumsum(ns)]
    rec=np.frombuffer(body,np.uint8).reshape(nr,-1,3)
    out={}
    for k in select:
        j=label.index(k)
        if ns[j]/dur!=FS or pmax[j]<=pmin[j] or dmax[j]<=dmin[j]:raise ValueError('channel scale')
        if k in FORCE and unit[j] not in ('','N'):raise ValueError('force units conflict')
        # Blank BDF dimension is allowed only with source channels.tsv verified as N by read_record.
        z=rec[:,offsets[j]:offsets[j+1],:].astype(np.int32)
        x=z[:,:,0]+(z[:,:,1]<<8)+(z[:,:,2]<<16)
        x=np.where(x>=2**23,x-2**24,x)
        if (x<dmin[j]).any() or (x>dmax[j]).any():raise ValueError('digital bounds')
        out[k]=((x.ravel()-dmin[j])*(pmax[j]-pmin[j])/(dmax[j]-dmin[j])+pmin[j])
    return out

def read_record(root,pre):
    P=lambda suffix:root/'raw'/(pre+suffix)
    ch=m.table(P('_channels.tsv'));meta=json.loads(P('_eeg.json').read_text())
    names=[a['name'] for a in ch];types={a['name']:a for a in ch}
    if len(ch)!=81 or meta['SamplingFrequency']!=FS or any(types[k]['type']!='EMG' for k in EMG) or any(types[k]['units']!='N' for k in FORCE):raise ValueError('metadata')
    if any(float(types[k]['sampling_frequency'])!=FS for k in SELECT):raise ValueError('rate')
    x=read_bdf(P('_eeg.bdf'),names,SELECT)
    n=int(round(meta['RecordingDuration']*FS))
    if not 0<n<=len(x[EMG[0]]) or len(x[EMG[0]])-n>=FS:raise ValueError('padding')
    events=defaultdict(dict);invalid=set();qc=Counter()
    for row in m.table(P('_events.tsv')):
        t=int(row['sample']);lift=int(row['lift']);kind=row['trial_type']
        if abs(t-FS*float(row['onset']))>1.001 or not 0<=t<n or kind in events[lift]:
            invalid.add(lift);qc['invalid_event']+=1
        events[lift][kind]=t
    names=('led_on','hand_start','first_digit_touch','lift_off','led_off','hand_stop')
    cue=x['ParticipantLED'][:n]
    threshold=(float(cue.max())+float(cue.min()))/2
    if cue.max()<=cue.min():raise ValueError('constant cue')
    rises=np.flatnonzero((cue[1:]>threshold)&(cue[:-1]<=threshold))+1
    falls=np.flatnonzero((cue[1:]<=threshold)&(cue[:-1]>threshold))+1
    out=[];last=-1
    emg=np.stack([x[k][:n] for k in EMG],1)
    pos=np.stack([x[k][:n] for k in POS],1).reshape(n,4,3)
    force=np.stack([-.5*(x['FZ1'][:n]+x['FZ2'][:n]),x['FX1'][:n]+x['FX2'][:n]],1)
    for lift,t in sorted(events.items(),key=lambda x:x[1].get('led_on',-1)):
        if lift in invalid or any(k not in t for k in names):qc['invalid_trial']+=1;continue
        a,h,touch,l,off,stop=[t[k] for k in names]
        if not (0<=a<=h<=touch<=l<=off<=stop<n):qc['phase_order']+=1;continue
        if not ((np.abs(rises-a)<=1).any() and (np.abs(falls-off)<=1).any()):qc['cue_mismatch']+=1;continue
        st=a-750
        if st<0 or st<last:qc['overlap_or_start']+=1;last=max(last,stop);continue
        if any(st<other.get('led_on',-1)<stop for k,other in events.items() if k!=lift):qc['overlap_or_start']+=1;last=max(last,stop);continue
        last=stop;qc['valid_trials']+=1
        phases={'rest':(st,a-125),'reach':(h,touch),'lift':(touch,l),'hold':(l+125,off-125),'return':(off,stop)}
        for i in range(st,stop-STEP+1,STEP):
            j=i+STEP
            phase=next((k for k,(lo,hi) in phases.items() if lo<=i and j<=hi),'transition')
            f=np.median(force[i:j].reshape(5,50,2),axis=1)
            motion=np.linalg.norm(np.ptp(pos[i:j],axis=0),axis=1)
            feat=emg[i:j].reshape(5,50,5).std(1)
            if not np.isfinite(f).all() or not np.isfinite(motion).all():qc['nonfinite_external']+=1;continue
            out.append({'sample':i,'trial':lift,'phase':phase,'force':f,'motion':motion,'emg':feat})
    return out,dict(qc)|{'source_trials':len(events),'duration_s':n/FS}

def external(row,offset,limit):
    f=np.abs(row['force']-offset);motion=row['motion']
    force_quiet=bool((f<=.5).all());motion_quiet=bool((motion<=limit).all())
    force_active=bool((f>=1).any());motion_active=bool((motion>2*limit).any())
    if row['phase']=='rest':stratum='rest_quiet' if force_quiet and motion_quiet else 'rest_discordant'
    elif row['phase'] in ('reach','lift','return') and motion_active:
        stratum='force_and_motion' if force_active else 'motion_supported'
    elif row['phase']=='hold' and force_active and motion_quiet:stratum='stationary_force'
    else:stratum='unsupported_or_transition'
    return stratum,force_quiet,motion_quiet,force_active,motion_active

def fit(rows,duration):
    rest=[r for r in rows if r['phase']=='rest']
    if len(rest)<20:return None
    offset=np.median(np.stack([r['force'] for r in rest]).reshape(-1,2),axis=0)
    lim=np.quantile(np.stack([r['motion'] for r in rest]),.95,axis=0)
    if not np.isfinite(lim).all() or (lim<=0).any():return None
    good=[r for r in rest if external(r,offset,lim)[0]=='rest_quiet']
    parts=[good,[r for r in good if r['sample']+STEP<=duration*FS/2],[r for r in good if r['sample']>=duration*FS/2]]
    refs=[];q=[];counts=[len(a) for a in parts]
    for j in range(5):
        f=[]
        for a in parts:
            x=np.asarray([r['emg'][:,j:j+1] for r in a]).reshape(-1,5,1)
            f.append(b.fit_reference(x,np.ones(len(x),bool)))
        r,a,c=f
        refs.append(None if r is None else {'full':{k:float(r[k][0]) for k in ('median','q75','high')}})
        q.append(bool(r is not None and a is not None and c is not None and .8<=c['median'][0]/a['median'][0]<=1.25))
    return {'offset':offset,'limit':lim,'refs':refs,'qualified':q,'rest':len(rest),'counts':counts}

def evaluate(rows,cal):
    if cal is None:
        return [],[],{'status':'calibration_external_reference_unavailable','windows':len(rows)}
    labs=[external(r,cal['offset'],cal['limit']) for r in rows]
    # Segment order is temporal even when source trial identifiers are not consecutive.
    seg=np.cumsum([i==0 or r['trial']!=rows[i-1]['trial'] for i,r in enumerate(rows)])-1
    z,blocks=stream({'full':np.asarray([r['emg'] for r in rows]).reshape(-1,5,5)},
                    [r['sample'] for r in rows],seg,[a[0]=='rest_quiet' for a in labs],
                    cal['refs'],cal['qualified'],STEP,FS)
    for out,r,l in zip(z,rows,labs):
        out.update({'trial':r['trial'],'phase':r['phase'],'stratum':l[0],'force_quiet':l[1],'motion_quiet':l[2],'force_active':l[3],'motion_active':l[4]})
    return z,blocks,{'status':'analyzed','calibration_rest':cal['rest'],'calibration_joint_rest_counts':cal['counts'],'qualified':cal['qualified'],
                      'offset_N':cal['offset'].tolist(),'motion_q95_native':cal['limit'].tolist(),'refs':cal['refs']}
