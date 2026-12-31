"""v1.9 independent ECoG/EMG movement-onset proxy. EMG is label-only."""
import argparse,csv,json,re
from pathlib import Path
import numpy as np
from . import intent_evidence as ie,temporal as t,risk as r,contrastive as c,sequential as s,fewshot as f,ecog_prepare as e
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
RATE=1000; BIN=50
ENDPOINT_CLASSES=[r.REST,r.OTHER,5]
PARTS=((0,90000),(90000,135000),(135000,165000),(165000,195000),(195000,270800))
def emg_rms(x,center):
    z=np.asarray(x,float)-center
    if len(z)%BIN or not np.isfinite(z).all():raise ValueError('invalid EMG')
    return np.sqrt(np.mean(z.reshape(-1,BIN)**2,axis=1))
def emg_threshold(x):
    center=float(np.median(x));q=emg_rms(x,center);med=float(np.median(q));mad=float(np.median(abs(q-med)))
    if mad<=0:raise ValueError('zero EMG variation')
    return {'center':center,'median':med,'mad':mad,'high':med+6*mad,'low':med+3*mad}
def emg_qc(x,params):
    """Descriptive amplitude drift checks only; no retuning or label changes."""
    q=emg_rms(x,params['center']);z=np.asarray(x,float).reshape(-1,BIN)
    return {'median_signal':float(np.median(z)), 'rms_quantiles_10_50_90':np.quantile(q,[.1,.5,.9]).tolist(),
            'demeaned_rms_quantiles_10_50_90':np.quantile(z.std(1),[.1,.5,.9]).tolist(),
            'fraction_low':float(np.mean(q<=params['low'])),'fraction_high':float(np.mean(q>=params['high']))}
def bouts(q,high,low):
    """Retrospective onset proxy; isolated split detection; unknown initial state conservative."""
    q=np.asarray(q);hi=q>=high;lo=q<=low;armed=False;quiet=0;i=0;start=None;on=[];active=np.ones(len(q),bool)
    while i<len(q):
        if start is not None:
            if i+20<=len(q) and lo[i:i+20].all():
                start=None;armed=True;active[i:i+20]=False;i+=20;quiet=20;continue
            active[i]=True;i+=1;continue
        if lo[i]:quiet+=1
        else:quiet=0
        if quiet>=20:
            armed=True;active[i-19:i+1]=False
        if armed:
            if i+3<=len(q) and hi[i:i+3].all():
                on.append(i*BIN);start=i;armed=False;active[i:i+3]=True;i+=3;continue
            active[i]=False
        i+=1
    return np.array(on,int),active,lo

def neural_features(x):
    x=np.asarray(x,float)
    if x.ndim!=2 or len(x)<100 or not np.isfinite(x).all():raise ValueError('bad ECoG')
    z=x-x.mean(0);h=np.hanning(len(x));p=abs(np.fft.rfft(z*h[:,None],axis=0))**2/(h@h)
    hz=np.fft.rfftfreq(len(x),1/RATE)
    return np.log1p(np.concatenate([np.mean(z*z,axis=0),np.mean(np.diff(x,axis=0)**2,axis=0),*[p[(hz>=a)&(hz<=b)].mean(0) for a,b in ((10,30),(40,70),(80,150))]]))
def plan(q,high,low):
    on,active,quiet=bouts(q,high,low);n=len(q)*BIN;rows=[]
    for d in range(400,n-350+1,200):
        near=on[(on>=d+150)&(on<d+350)];prior=quiet[(d-100)//BIN:d//BIN]
        if len(near) and prior.all():cat=r.LEFT;target=int(near[0])
        elif active[(d-200)//BIN:d//BIN].any():cat=r.OTHER;target=None
        elif np.any((on>=d)&(on<d+150)) or not prior.all():cat=5;target=None
        else:cat=r.REST;target=None
        rows.append({'deadline':d,'category':cat,'onset':target})
    targets=[v['onset'] for v in rows if v['onset'] is not None]
    assert len(targets)==len(set(targets))
    return rows,on,active
def prepare(root,manifest,lock,cache):
    src=json.loads(manifest.read_text());pre='sub-01/ieeg/sub-01_task-grasp'
    paths={pre+x for x in ('_ieeg.eeg','_ieeg.vhdr','_ieeg.vmrk','_channels.tsv','_ieeg.json')}|{'README.md','dataset_description.json','LICENSE'}
    assets=[a for a in src if a['path'] in paths]
    if len(assets)!=len(paths):raise ValueError('missing assets')
    for a in assets:e.get_small(root,a)
    header=(root/'raw'/(pre+'_ieeg.vhdr')).read_text()
    if not all(q in header for q in ('SamplingInterval=1000.0','NumberOfChannels=20','DataOrientation=MULTIPLEXED','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('header')
    with (root/'raw'/(pre+'_channels.tsv')).open() as h:ch=list(csv.DictReader(h,delimiter='\t'))
    rows=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',header,re.M)
    if len(rows)!=20 or [v[1] for v in rows]!=[v['name'] for v in ch]:raise ValueError('channel mapping')
    scales=np.array([float(v[2]) for v in rows]);neural=[i for i,v in enumerate(ch) if v['type']=='ECOG' and v['status']=='good'];emg=[i for i,v in enumerate(ch) if v['type']=='EMG' and v['status']=='good']
    if len(neural)!=19 or len(emg)!=1:raise ValueError('channel selection')
    raw=np.memmap(root/'raw'/(pre+'_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,20)
    if len(raw)!=PARTS[-1][-1]:raise ValueError('sample count')
    sig=raw[:,emg[0]].astype(float)*scales[emg[0]]
    params=emg_threshold(sig[:90000]);parts=[];features={str(w):[] for w in (100,200,400)};pairs=[];pre_features=[];post_features=[]
    for lo,hi in PARTS:
        q=emg_rms(sig[lo:hi],params['center']);slots,on,active=plan(q,params['high'],params['low'])
        for v in slots:
            d=v['deadline']+lo
            for w in (100,200,400):features[str(w)].append(neural_features(raw[d-w:d,neural]*scales[neural]))
        # Same detected-onset pairs, both windows must be within split.
        valid_on=[int(i) for i in on if i>=350 and i+200<=hi-lo]
        for i in valid_on:
            g=lo+i
            pre_features.append(neural_features(raw[g-350:g-150,neural]*scales[neural]))
            post_features.append(neural_features(raw[g:g+200,neural]*scales[neural]))
        pairs.append(len(valid_on))
        parts.append(dict(start=lo,end=hi,label_qc=emg_qc(sig[lo:hi],params),slots=slots,onsets=on.tolist(),target_covered=sum(v['category']==r.LEFT for v in slots),phase_pairs=len(valid_on),
                          counts={str(k):sum(v['category']==k for v in slots) for k in [r.LEFT,*ENDPOINT_CLASSES]}))
        print('EMG split',lo,hi,'onsets',len(on),'counts',parts[-1]['counts'],flush=True)
    cache.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(cache,**{k:np.asarray(v) for k,v in features.items()},pre=np.asarray(pre_features),post=np.asarray(post_features))
    lock.write_text(json.dumps(dict(dataset='nm000608',version='v1.0.5',license='CC-BY-4.0',manifest_sha256=digest(manifest),assets=assets,
        signal_sha256=digest(root/'raw'/(pre+'_ieeg.eeg')),neural_channels=neural,emg_channel=emg[0],scales=scales.tolist(),threshold=params,parts=parts,cache_sha256=digest(cache)),indent=2)+'\n')
def emg_run(lock_path,cache):
    m=json.loads(lock_path.read_text())
    if digest(cache)!=m['cache_sha256']:raise ValueError('changed EMG cache')
    with np.load(cache,allow_pickle=False) as z:a={k:z[k] for k in z.files}
    p=m['parts'];y=np.array([v['category'] for part in p for v in part['slots']]);edges=np.r_[0,np.cumsum([len(q['slots']) for q in p])]
    i0,i1,i2,i3,i4=[np.arange(lo,hi) for lo,hi in zip(edges,edges[1:])]
    def score(fit_ids):
        out={}
        yy=(y[fit_ids]==r.LEFT).astype(int)
        for w in (100,200,400):
            x=a[str(w)];reg=ie.model(x[fit_ids],yy)
            if reg is None:raise ValueError('no target exposure in fit')
            out[w]=t.predict(reg,x,(1,0))[:,0]
        return out
    h=score(i0);win,choice=ie.window_choice(y[i1],{w:v[i1] for w,v in h.items()},ENDPOINT_CLASSES)
    sc=score(np.r_[i0,i1]);scores={'fixed'+str(k):v for k,v in sc.items()};scores['adaptive']=sc[win]
    alpha=.05/(len(ie.EMG_METHODS)*6)
    methods=ie.risk_eval(y,scores,i2,i3,i4,ENDPOINT_CLASSES,alpha)
    e=np.r_[0,np.cumsum([q['phase_pairs'] for q in p])]
    train=np.arange(e[2]);test=np.arange(e[4],e[5])
    pre,post=a['pre'],a['post'];mdl=ie.model(np.concatenate([pre[train],post[train]]),np.repeat([0,1],len(train)))
    q=t.predict(mdl,pre[test],(0,1))[:,1];z=t.predict(mdl,post[test],(0,1))[:,1]
    phase={'train_pairs':len(train),'test_pairs':len(test),'auc':c.auc(z,q) if np.isfinite(q).all() and np.isfinite(z).all() else None,
           'paired_order':float(np.mean(z>q)+.5*np.mean(z==q)) if len(test) and np.isfinite(q).all() else None}
    return dict(alpha=alpha,selected_ms=win,historical_worst_auc=choice,split_counts=[q['counts'] for q in p],onsets=[len(q['onsets']) for q in p],
                covered=[q['target_covered'] for q in p],label_qc=[q['label_qc'] for q in p],methods=methods,movement_phase=phase)
def main():
    p=argparse.ArgumentParser();p.add_argument('--stop-lock',type=Path,required=True);p.add_argument('--stop-cache',type=Path,required=True)
    p.add_argument('--emg-root',type=Path,required=True);p.add_argument('--emg-manifest',type=Path);p.add_argument('--emg-lock',type=Path,required=True)
    p.add_argument('--emg-cache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.emg_manifest:
        if a.emg_lock.exists():raise ValueError('existing EMG lock')
        prepare(a.emg_root,a.emg_manifest,a.emg_lock,a.emg_cache)
    stop=ie.stop_run(a.stop_lock,a.stop_cache);emg=emg_run(a.emg_lock,a.emg_cache)
    seal={str(q.relative_to(ROOT)):digest(q) for q in [Path(__file__),ROOT/'neuroimplant/intent_evidence.py',ROOT/'neuroimplant/temporal.py',ROOT/'neuroimplant/calibration.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/contrastive.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/sequential.py',ROOT/'docs/v190-protocol.md',ROOT/'requirements-research.txt']}
    a.output.write_text(json.dumps(dict(seal=seal,stop_lock_sha256=digest(a.stop_lock),emg_lock_sha256=digest(a.emg_lock),stop=stop,emg=emg),indent=2)+'\n')
if __name__=='__main__':main()
