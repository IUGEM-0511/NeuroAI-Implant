"""Explicit behavioural stop labels joined to verified TTL pulses; auxiliary only."""
import argparse,csv,json,re
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from . import ecog_prepare as e,longitudinal_prepare as lp,risk as r
from .falcon_reference import digest
RATE=2000
BINS=400
WINDOWS=4
FAILED=5
# Predeclared first three ordinary 2 kHz candidate records; special-rate and multi-run excluded.
CANDIDATES=(109,110,112)

def pulses(x):
    """Authors' threshold, last sample of each high pulse minus three samples."""
    z=np.flatnonzero(x>1)
    if not len(z):return np.array([],int)
    return z[np.r_[np.diff(z)>1,True]]-3

def align(trialseq,triggers,n_samples):
    a=np.asarray(trialseq,float);n=len(a)
    if a.shape!=(n,10) or not np.isfinite(a).all() or not np.array_equal(a[:,0],np.arange(1,n+1)) or not np.isin(a[:,3],[0,1]).all():raise ValueError('trialseq')
    if len(triggers)!=n+int(a[:,3].sum()) or np.any(np.diff(triggers)<=0):raise ValueError('TTL count/order')
    k=0;gos=[];stops=[]
    for row in a:
        gos.append(int(triggers[k]));k+=1
        if row[3]==1:stops.append(int(triggers[k]));k+=1
        else:stops.append(None)
    gos=np.asarray(gos);dt=np.abs(np.diff(gos)/RATE-np.diff(a[:,9]))
    if len(dt)==0 or np.max(dt)>.25 or np.median(dt)>.03:raise ValueError('TTL/behavioral relative go timing')
    ssd=np.maximum(0.,a[np.arange(n),np.where(a[:,2]==1,4,5)])
    if not np.isin(a[:,2],[1,2]).all():raise ValueError('direction codes')
    # Fixed pseudo-stop delay from the first third only; no use of test labels.
    stop_source=(a[:,3]==1)&(np.arange(n)<n//3)
    if not stop_source.any():raise ValueError('no source stop')
    pseudo=float(np.median(ssd[stop_source]));edges=[i*n//3 for i in range(4)]
    parts=[];exclude={};stop_diffs=[]
    def reject(k):exclude[k]=exclude.get(k,0)+1
    for lo,hi in zip(edges,edges[1:]):
        tab=[]
        for i in range(lo,hi):
            row=a[i];g=gos[i];end=gos[i+1] if i+1<n else n_samples
            if row[3]==0 and row[8]==1 and row[7]>0:cat=r.LEFT;anchor=g+round(pseudo*RATE/1000)
            elif row[3]==1 and row[8] in (3,4):
                # Source code corrects stop timing using direction-specific SSD rather than relying on imperfect stop TTL.
                stop=stops[i]
                if stop is None or not g<=stop<end:raise ValueError('stop trigger interval')
                anchor=g+round(ssd[i]*RATE/1000);stop_diffs.append(abs(stop-anchor)/RATE)
                if row[8]==3 and row[7]==0:cat=r.OTHER
                elif row[8]==4 and row[7]>ssd[i]:cat=FAILED
                else:reject('ambiguous stop response timing');continue
            else:reject('other trial outcome');continue
            if anchor<0 or anchor+WINDOWS*BINS>end or anchor+WINDOWS*BINS>n_samples:reject('outside trial');continue
            tab.append({'trial':i,'first_sample':int(anchor),'category':cat})
        parts.append(tab)
    info={'trials':n,'triggers':len(triggers),'go_timing_median_abs_sec':float(np.median(dt)),'go_timing_max_abs_sec':float(np.max(dt)),
          'stop_marker_ssd_median_abs_sec':float(np.median(stop_diffs)) if stop_diffs else None,
          'stop_marker_ssd_max_abs_sec':float(np.max(stop_diffs)) if stop_diffs else None,'pseudo_ssd_ms':pseudo,'excluded':exclude,
          'counts':[{k:sum(t['category']==k for t in q) for k in (r.LEFT,r.OTHER,FAILED)} for q in parts]}
    return parts,info

def features(x):
    # Source units unspecified, so this fixed numeric scaling is not a physical conversion.
    w=x.reshape(WINDOWS,BINS,-1).astype(float)*1e6;center=w-w.mean(1,keepdims=True)
    p=np.abs(np.fft.rfft(center*np.hanning(BINS)[None,:,None],axis=1))**2/np.sum(np.hanning(BINS)**2)
    hz=np.fft.rfftfreq(BINS,1/RATE);vals=[np.mean(center**2,axis=1),np.mean(np.diff(w,axis=1)**2,axis=1)]
    for lo,hi in ((5,12),(13,30),(35,55),(65,100)):
        vals.append(p[:,(hz>=lo)&(hz<=hi)].mean(1))
    return np.log1p(np.concatenate(vals,axis=1)).astype(np.float32)

def inventory(root,manifest):
    raw=json.loads(manifest.read_text());out=[];rejected=[]
    # Metadata and author documentation were inspected before any signals.
    for subj in CANDIDATES:
        pre=f'sub-{subj}/ieeg/sub-{subj}_task-stopsignal'
        beh=f'sourcedata/dryad-gf1vhhmq0/behav/Subject_{subj}.mat'
        assets=[q for q in raw if q['path'] in [beh,*(pre+s for s in ('_ieeg.eeg','_ieeg.vhdr','_channels.tsv','_ieeg.json','_events.tsv'))]]
        if len(assets)!=6:raise ValueError('incomplete record')
        for a in assets:
            if not a['path'].endswith('.eeg'):e.get_small(root,a)
        hdr=(root/'raw'/(pre+'_ieeg.vhdr')).read_text()
        if not all(q in hdr for q in ('SamplingInterval=500.0','DataOrientation=MULTIPLEXED','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('not ordinary 2kHz')
        n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1]);sig=next(a for a in assets if a['path'].endswith('.eeg'))
        with (root/'raw'/(pre+'_channels.tsv')).open() as f:ch=list(csv.DictReader(f,delimiter='\t'))
        good=[i for i,c in enumerate(ch) if c['type']=='DBS' and c['status']=='good'];trig=[i for i,c in enumerate(ch) if c['type']=='TRIG' and c['name']=='Inpt_RZ2_chn001']
        if len(ch)!=n or not good or len(trig)!=1 or sig['size']%(4*n):raise ValueError('channel mapping')
        trial=loadmat(root/'raw'/beh,simplify_cells=True)['trialseq']
        preliminary=[{int(k):int(np.sum((q[:,3]==st)&(q[:,8]==ac))) for k,st,ac in ((r.LEFT,0,1),(r.OTHER,1,3),(FAILED,1,4))} for q in np.array_split(trial,3)]
        if not all(q[r.LEFT]>=9 and q[r.OTHER]>=2 and q[FAILED]>=1 for q in preliminary):
            rejected.append({'subject':subj,'reason':'metadata coverage','counts':preliminary});continue
        e.get_small(root,sig);data=np.memmap(root/'raw'/sig['path'],dtype='<f4',mode='r').reshape(-1,n)
        try:parts,info=align(trial,pulses(data[:,trig[0]]),len(data))
        except ValueError as exc:
            rejected.append({'subject':subj,'reason':str(exc),'counts':preliminary});print('alignment rejected',subj,str(exc),flush=True);continue
        if not all(q[r.LEFT]>=9 and q[r.OTHER]>=2 and q[FAILED]>=1 for q in info['counts']):
            rejected.append({'subject':subj,'reason':'post-alignment coverage','counts':info['counts']});continue
        out.append({'subject':subj,'assets':assets,'channels':n,'good':good,'trigger_index':trig[0],'parts':parts,'alignment':info});print('aligned',subj,info,flush=True)
    if not out:raise ValueError('no aligned records')
    docs=[a for a in raw if a['path'] in ('README.md','sourcedata/dryad-gf1vhhmq0/DataREADME.txt','sourcedata/zenodo-4784092/functions.zip')]
    for a in docs:e.get_small(root,a)
    return {'dataset':'nm000465','version':'v1.0.2','license':'CC0-1.0','selection':'first three ordinary 2kHz records 109,110,112; exact TTL count/order, relative timing; labels from source trialseq; source median SSD for go pseudo-anchor; complete file SHA256','documentation':docs,'entries':out,'rejected':rejected}

def prepare(root,out,lock,lock_path):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for pi,q in enumerate(lock['entries']):
        for a in q['assets']:e.get_small(root,a)
        sig=next(a for a in q['assets'] if a['path'].endswith('.eeg'))
        raw=np.memmap(root/'raw'/sig['path'],dtype='<f4',mode='r').reshape(-1,q['channels'])
        for di,part in enumerate(q['parts']):
            xs=[];cats=[];rejected=0
            for t in part:
                i=t['first_sample'];v=raw[i:i+WINDOWS*BINS,q['good']]
                if not np.isfinite(v).all():rejected+=1;continue
                xs.append(features(v));cats.extend([t['category']]*WINDOWS)
            x=np.concatenate(xs);cat=np.asarray(cats,np.int8);tr=np.repeat(np.arange(len(xs),dtype=np.int32),WINDOWS);off=np.arange(0,len(x)+1,WINDOWS)
            if not (cat==r.LEFT).any() or not (cat!=r.LEFT).any():raise ValueError('missing binary class')
            key=f'p{pi:02}-b{di:02}';file=out/(key+'.npz');np.savez_compressed(file,x=x,category=cat,trial=tr,offsets=off)
            rows.append(dict(id=key,file=file.name,sha256=digest(file),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=7).tolist(),rejected=rejected))
            print(key,len(xs),'rejected',rejected,flush=True)
    lp.manifest(out,dict(dataset='nm000465-v170-stop',lock_sha256=digest(lock_path),window_bins=WINDOWS,days=rows))

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.manifest:
        if a.lock.exists():raise ValueError('existing lock')
        lock=inventory(a.root,a.manifest);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    else:lock=json.loads(a.lock.read_text())
    prepare(a.root,a.output,lock,a.lock)
if __name__=='__main__':main()
