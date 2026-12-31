"""v1.8 retrospective temporal controls; no hardware interface or action output."""
import argparse,csv,hashlib,json,re
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from sklearn.linear_model import LogisticRegression
from . import diesburg_prepare as dp,risk as r,sequential as s,fewshot as f,contrastive as c
from . import ecog_prepare as e
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
CANDIDATES=(109,110,112,113,114,115)
CLS=(r.LEFT,r.OTHER,dp.FAILED)
RATE=2000; WIN=200; BUFFER=100
METHODS=('baseline','stationary_raw','stationary_relative','dynamic_raw','single100','single200','single300','single400','dynamic_relative')
PRIMARY='dynamic_relative'

def trial_plan(trialseq,trigger,n_samples):
    """Verify old alignment, retain original trial IDs and independent Go anchor."""
    parts,info=dp.align(trialseq,trigger,n_samples)
    a=np.asarray(trialseq,float);g=[];st=[];i=0
    for row in a:
        g.append(int(trigger[i]));i+=1
        st.append(int(trigger[i]) if row[3] else -1);i+=int(row[3])
    out=[];excluded=0
    for part in parts:
        tab=[]
        for t in part:
            k=t['trial'];row=a[k];go=g[k];end=g[k+1] if k+1<len(g) else n_samples
            if go-2*WIN<0 or (k and go-2*WIN<g[k-1]) or go+4*WIN>end:excluded+=1;continue
            ss=max(0.,row[4 if row[2]==1 else 5]) if row[3] else None
            rt=float(row[7]) if row[7]>0 else None
            button=go+round(rt*RATE/1000) if rt is not None else None
            stop=go+round(ss*RATE/1000) if ss is not None else None
            tab.append(dict(trial=k,category=t['category'],go=go,end=int(end),direction=int(row[2]),rt_ms=rt,ssd_ms=ss,
                            stop_sample=stop,raw_stop_sample=st[k] if st[k]>=0 else None,button_sample=button))
        out.append(tab)
    info['v180_boundary_excluded']=excluded
    return out,info

def features(x):
    """Exactly one 100-ms window, no padding/filtering using future signal."""
    a=np.asarray(x,dtype=float)*1e6
    if a.ndim!=2 or len(a)!=WIN or not np.isfinite(a).all():raise ValueError('bad window')
    y=a-a.mean(0);h=np.hanning(WIN);p=np.abs(np.fft.rfft(y*h[:,None],axis=0))**2/(h@h)
    hz=np.fft.rfftfreq(WIN,1/RATE)
    return np.log1p(np.concatenate([np.mean(y*y,axis=0),np.mean(np.diff(a,axis=0)**2,axis=0),*[p[(hz>=lo)&(hz<=hi)].mean(0) for lo,hi in ((10,30),(40,70),(80,150))]])).astype(float)

def interval(raw,t,start,good):
    if start<0 or start+WIN>t['end'] or start+WIN>len(raw):return None
    q=raw[start:start+WIN,good]
    return features(q) if np.isfinite(q).all() else None

def extract(raw,t,good):
    g=t['go'];xs=[interval(raw,t,g+j*WIN,good) for j in (-2,-1,0,1,2,3)]
    if any(x is None for x in xs):return None
    base=np.mean(xs[:2],axis=0);x=np.asarray(xs[2:])
    button=t['button_sample'];stop=t['stop_sample'];bpre=bpost=sst=None
    if button is not None:
        if button-2*WIN>=g:bpre=interval(raw,t,button-2*WIN,good)
        bpost=interval(raw,t,button,good)
    if stop is not None and (button is None or button-stop>=2*WIN):
        sst=interval(raw,t,stop,good)
    return dict(base=base,raw=x,relative=x-base,response_pre=bpre,response_post=bpost,stop_relative=sst-base if sst is not None else None)

def prepare(root,manifest,old_lock,lock_path,out):
    m=json.loads(manifest.read_text());prior=json.loads(old_lock.read_text());rows=[];rejected=[]
    for subj in CANDIDATES:
        pre=f'sub-{subj}/ieeg/sub-{subj}_task-stopsignal';beh=f'sourcedata/dryad-gf1vhhmq0/behav/Subject_{subj}.mat'
        assets=[a for a in m if a['path'] in (beh,*(pre+x for x in ('_ieeg.eeg','_ieeg.vhdr','_channels.tsv','_ieeg.json','_events.tsv')))]
        if len(assets)!=6:raise ValueError('record inventory')
        for a in assets:e.get_small(root,a)
        header=(root/'raw'/(pre+'_ieeg.vhdr')).read_text()
        if not all(q in header for q in ('SamplingInterval=500.0','DataOrientation=MULTIPLEXED','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('unsupported signal')
        n=int(re.search(r'NumberOfChannels=(\d+)',header)[1])
        with (root/'raw'/(pre+'_channels.tsv')).open() as h:ch=list(csv.DictReader(h,delimiter='\t'))
        good=[i for i,v in enumerate(ch) if v['type']=='DBS' and v['status']=='good'];trigger=[i for i,v in enumerate(ch) if v['type']=='TRIG' and v['name']=='Inpt_RZ2_chn001']
        if len(ch)!=n or not good or len(trigger)!=1:raise ValueError('channel layout')
        signal=next(a for a in assets if a['path'].endswith('.eeg'));raw=np.memmap(root/'raw'/signal['path'],dtype='<f4',mode='r').reshape(-1,n)
        trial=loadmat(root/'raw'/beh,simplify_cells=True)['trialseq']
        try:parts,info=trial_plan(trial,dp.pulses(raw[:,trigger[0]]),len(raw))
        except ValueError as ex:rejected.append({'subject':subj,'reason':str(ex)});continue
        if subj in CANDIDATES[:3]:
            prev=next(q for q in prior['entries'] if q['subject']==subj)
            assert digest(root/'raw'/signal['path'])==next(q['checksum'] for q in prev['assets'] if q['path']==signal['path'])
            assert all(set(t['trial'] for t in a)<=set(t['trial'] for t in b) for a,b in zip(parts,prev['parts']))
        final=[];feat=[];bad=0
        for part in parts:
            tab=[];ft=[]
            for t in part:
                q=extract(raw,t,good)
                if q is None:bad+=1;continue
                tab.append(t);ft.append(q)
            final.append(tab);feat.append(ft)
        counts=[{str(k):sum(t['category']==k for t in p) for k in CLS} for p in final]
        if any(q[str(r.LEFT)]<9 or q[str(r.OTHER)]<2 or q[str(dp.FAILED)]<1 for q in counts):
            rejected.append({'subject':subj,'reason':'class coverage','counts':counts});continue
        # Private compact trial-feature cache. Does not leave workspace/archive.
        datafile=out/f'sub-{subj}.npz';out.mkdir(parents=True,exist_ok=True)
        keys=('base','raw','relative','response_pre','response_post','stop_relative')
        flat=[x for p in feat for x in p];d=len(flat[0]['base'])
        arr={k:np.stack([x[k] if x[k] is not None else np.full(d,np.nan) for x in flat]) for k in keys}
        np.savez_compressed(datafile,**arr)
        rows.append(dict(subject=subj,cohort='reused' if subj in CANDIDATES[:3] else 'new',assets=assets,signal_sha256=digest(root/'raw'/signal['path']),good_channels=good,
                         parts=final,alignment=info,counts=counts,nonfinite_rejected=bad,cache=datafile.name,cache_sha256=digest(datafile)))
        print('prepared',subj,counts,'nonfinite',bad,flush=True)
    if not rows:raise ValueError('no participants')
    lock={'dataset':'nm000465','version':'v1.0.2','license':'CC0-1.0','selection':list(CANDIDATES),'source_manifest_sha256':digest(manifest),'v170_lock_sha256':digest(old_lock),'entries':rows,'rejected':rejected}
    lock_path.write_text(json.dumps(lock,indent=2)+'\n')

def fit(x,y):
    x=np.asarray(x,float);y=np.asarray(y)
    if len(set(y))<2 or not len(x) or not np.isfinite(x).all():return None
    mu=x.mean(0);sd=x.std(0).clip(.01);model=LogisticRegression(C=.1,class_weight='balanced',max_iter=500,solver='lbfgs').fit(((x-mu)/sd).clip(-5,5),y)
    if max(model.n_iter_)>=500:raise ValueError('solver convergence')
    return mu,sd,model

def predict(model,x,classes=CLS):
    if model is None or len(x)==0:return np.full((len(x),len(classes)),np.nan)
    mu,sd,m=model
    q=m.predict_proba(((x-mu)/sd).clip(-5,5));out=np.zeros((len(x),len(classes)))
    for i,k in enumerate(m.classes_):out[:,classes.index(k)]=q[:,i]
    return out

def phase_prob(x,y,fit_ids):
    return np.stack([predict(fit(x[fit_ids,j],y[fit_ids]),x[:,j]) for j in range(x.shape[1])],axis=1)

def model_scores(a,y,fit_ids):
    raw,rel=a['raw'],a['relative'];yr=np.repeat(y[fit_ids],2)
    sr=predict(fit(raw[fit_ids,:2].reshape(-1,raw.shape[-1]),yr),raw[:,:2].reshape(-1,raw.shape[-1])).reshape(len(y),2,-1).mean(1)
    sd=predict(fit(rel[fit_ids,:2].reshape(-1,rel.shape[-1]),yr),rel[:,:2].reshape(-1,rel.shape[-1])).reshape(len(y),2,-1).mean(1)
    pr=phase_prob(raw,y,fit_ids);pd=phase_prob(rel,y,fit_ids);base=predict(fit(a['base'][fit_ids],y[fit_ids]),a['base'])
    scores={'baseline':base[:,0],'stationary_raw':sr[:,0],'stationary_relative':sd[:,0],'dynamic_raw':pr[:,:2,0].mean(1),
            PRIMARY:pd[:,:2,0].mean(1),**{f'single{100*(j+1)}':pd[:,j,0] for j in range(4)}}
    return scores,pd,pr,base

def one_data(y,key):
    return r.Data(np.ones((len(y),1)),np.asarray(y),np.arange(len(y)),tuple(range(len(y)+1)),key)

def counts(y,q):
    return {str(k):int(np.sum(np.asarray(y)[q]==k)) for k in CLS}

def aucs(y,p,mask):
    yy=y[mask];a=p[mask]
    sep=lambda i,j,c1,c2:c.auc((a[:,i]/(a[:,i]+a[:,j]+1e-12))[yy==c1],(a[:,i]/(a[:,i]+a[:,j]+1e-12))[yy==c2])
    return dict(counts=counts(y,mask),target_background=c.auc(a[yy==r.LEFT,0],a[yy!=r.LEFT,0]),target_success=sep(0,1,r.LEFT,r.OTHER),target_fail=sep(0,2,r.LEFT,dp.FAILED),
                success_fail=sep(1,2,r.OTHER,dp.FAILED))

def diagnostic_binary(a,y,fit_ids,test_ids,keys,classes,extra=None):
    valid=np.isin(y,classes)
    for k in keys:valid &= np.isfinite(a[k]).all(1)
    if extra is not None:valid &= extra
    train=fit_ids[valid[fit_ids]];test=test_ids[valid[test_ids]]
    out={'train':counts(y,train),'test':counts(y,test),'auc':{}}
    scores={}
    for k in keys:
        m=fit(a[k][train],y[train]);p=predict(m,a[k][test],classes)[:,0]
        scores[k]=p
        out['auc'][k]=c.auc(p[y[test]==classes[0]],p[y[test]==classes[1]]) if m is not None else None
    return out,test,scores

def response_phase_control(a,y,fit_ids,test_ids):
    """Exploratory paired pre-/post-button classifier; retrospective only."""
    valid=np.isin(y,[r.LEFT,dp.FAILED])&np.isfinite(a['response_pre']).all(1)&np.isfinite(a['response_post']).all(1)
    train=fit_ids[valid[fit_ids]];test=test_ids[valid[test_ids]]
    x=np.concatenate([a['response_pre'][train],a['response_post'][train]])
    model=fit(x,np.repeat([0,1],len(train)))
    if model is None or not len(test):return {'train_pairs':len(train),'test_pairs':len(test),'auc':None,'paired_order':None}
    pre=predict(model,a['response_pre'][test],(0,1))[:,1];post=predict(model,a['response_post'][test],(0,1))[:,1]
    return {'train_pairs':len(train),'test_pairs':len(test),'auc':c.auc(post,pre),'paired_order':float(np.mean(post>pre)+.5*np.mean(post==pre))}

def matched_auc(y,score,groups,positive,negative):
    win=0.;n=0;strata=0
    for k in sorted(set(groups)):
        ix=np.asarray([g==k for g in groups]);p=score[ix&(y==positive)];q=score[ix&(y==negative)]
        if len(p) and len(q) and np.isfinite(p).all() and np.isfinite(q).all():
            v=c.auc(p,q);n+=len(p)*len(q);win+=v*len(p)*len(q);strata+=1
    return {'auc':win/n if n else None,'pairs':n,'strata':strata}

def run_person(row,cache,alpha):
    trials=[t for p in row['parts'] for t in p];y=np.asarray([t['category'] for t in trials]);offset=sum(len(p) for p in row['parts'][:2]);n=len(y)-offset
    early=min(16,int(.2*n));tune_end=int(.35*n);audit_end=int(.5*n)
    assert 0<early<tune_end<audit_end<n
    fit_ids=np.arange(offset+early);tune=np.arange(offset+early,offset+tune_end);audit=np.arange(offset+tune_end,offset+audit_end);test=np.arange(offset+audit_end,len(y))
    a={k:cache[k] for k in cache.files};len0=len(y)
    scores,pd,pr,base=model_scores(a,y,fit_ids);rt=np.asarray([t['rt_ms'] if t['rt_ms'] is not None else np.inf for t in trials])
    methods={}
    for k in METHODS:
        sc=scores[k];td=one_data(y[tune],'tune');ad=one_data(y[audit],'audit');ts=one_data(y[test],'test')
        pol,th,_=c.operating(td,sc[tune],list(CLS[1:]));au,_=f.evaluate(ad,sc[audit],th,list(CLS[1:]));bounds=f.bounds(au,alpha);gate=f.audit_gate(pol,au,bounds)
        obs,_=f.evaluate(ts,sc[test],th,list(CLS[1:]));diag,_=f.evaluate(ts,sc[test],pol['threshold'],list(CLS[1:]))
        methods[k]=dict(policy=pol,threshold=th,audit=au,audit_bounds=bounds,gate=gate,test=obs,gated_test=obs if gate else f.zero_counts(obs),diagnostic_test=diag,empirical_pass=s.observed_pass(obs),
                        score_auc=c.auc(sc[test][y[test]==r.LEFT],sc[test][y[test]!=r.LEFT]))
    common=rt[test]>=500;early_mask=rt[test]>=300
    windows={str(100*(i+1)):dict(all=aucs(y[test],pd[test,i],np.ones(len(test),bool)),matched_prebutton=aucs(y[test],pd[test,i],common)) for i in range(4)}
    early_diagnostic=aucs(y[test],pd[test,:2].mean(1),early_mask)
    response,_,_=diagnostic_binary(a,y,fit_ids,test,('response_pre','response_post'),(r.LEFT,dp.FAILED))
    stop,st,sc=diagnostic_binary(a,y,fit_ids,test,('stop_relative',),(r.OTHER,dp.FAILED))
    score=sc['stop_relative'];groups=[(trials[i]['direction'],int(trials[i]['ssd_ms']//100)) for i in st]
    stop['matched']=matched_auc(y[st],score,groups,r.OTHER,dp.FAILED)
    agree=np.array([abs(trials[i]['raw_stop_sample']-trials[i]['stop_sample'])<=100 for i in st],bool)
    stop['timing_agreement_counts']=counts(y[st],agree)
    stop['timing_agreement_matched']=matched_auc(y[st][agree],score[agree],[groups[i] for i in np.flatnonzero(agree)],r.OTHER,dp.FAILED)
    return dict(subject=row['subject'],cohort=row['cohort'],counts=row['counts'],split=dict(source=offset,early=early,tune=len(tune),audit=len(audit),test=len(test)),test_counts=counts(y,test),
                methods=methods,windows=windows,early_prebutton=early_diagnostic,response_locked=response,response_phase_control=response_phase_control(a,y,fit_ids,test),stop_locked=stop,
                strict_vs_raw=f.strict_empirical(methods[PRIMARY]['test'],methods['stationary_raw']['test']),
                strict_vs_relative=f.strict_empirical(methods[PRIMARY]['test'],methods['stationary_relative']['test']))

def summarize(rows):
    if not rows:return {}
    return {'subjects':len(rows),'test_counts':{str(k):sum(x['test_counts'][str(k)] for x in rows) for k in CLS},'split':{k:sum(x['split'][k] for x in rows) for k in rows[0]['split']},
            'methods':{k:dict(test=s.rates([x['methods'][k] for x in rows],'test'),gated_test=s.rates([x['methods'][k] for x in rows],'gated_test'),gate_passes=sum(x['methods'][k]['gate'] for x in rows),tune_feasible=sum(x['methods'][k]['policy']['risk_recall_feasible'] for x in rows),auc=r.avg([x['methods'][k]['score_auc'] for x in rows])) for k in METHODS},
            'strict_vs_raw':sum(x['strict_vs_raw'] for x in rows),'strict_vs_relative':sum(x['strict_vs_relative'] for x in rows),
            'windows':{k:{m:{'auc':{n:r.avg([x['windows'][k][m][n] for x in rows]) for n in ('target_background','target_success','target_fail','success_fail')},'counts':{str(v):sum(x['windows'][k][m]['counts'][str(v)] for x in rows) for v in CLS}} for m in ('all','matched_prebutton')} for k in ('100','200','300','400')},
            'response_phase_auc':r.avg([x['response_phase_control']['auc'] for x in rows]),'response_phase_pairs':sum(x['response_phase_control']['test_pairs'] for x in rows),
            'response_auc':{k:r.avg([x['response_locked']['auc'][k] for x in rows]) for k in ('response_pre','response_post')},
            'stop_auc':r.avg([x['stop_locked']['auc']['stop_relative'] for x in rows]),'matched_stop_pairs':sum(x['stop_locked']['matched']['pairs'] for x in rows),'matched_stop_macro_auc':r.avg([x['stop_locked']['matched']['auc'] for x in rows]),'timing_agreement_pairs':sum(x['stop_locked']['timing_agreement_matched']['pairs'] for x in rows)}

def run(lock_path,cache_dir,output):
    lock=json.loads(lock_path.read_text());alpha=.05/(len(METHODS)*len(s.endpoint_names(list(CLS[1:])))*len(CANDIDATES))
    rows=[]
    for row in lock['entries']:
        p=cache_dir/row['cache']
        if digest(p)!=row['cache_sha256']:raise ValueError('changed feature cache')
        with np.load(p,allow_pickle=False) as a:q=run_person(row,a,alpha)
        rows.append(q);print('completed',q['subject'],q['methods'][PRIMARY]['test'],flush=True)
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'docs/v180-protocol.md',ROOT/'neuroimplant/diesburg_prepare.py',ROOT/'neuroimplant/sequential.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/contrastive.py',ROOT/'requirements-research.txt']}
    output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(lock_path),'alpha':alpha,'primary':PRIMARY,'subjects':rows,'summaries':{k:summarize([r for r in rows if r['cohort']==k]) for k in ('reused','new')}},indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--source-manifest',type=Path);p.add_argument('--old-lock',type=Path);p.add_argument('--lock',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.source_manifest:
        if a.lock.exists():raise ValueError('existing lock')
        prepare(a.root,a.source_manifest,a.old_lock,a.lock,a.cache)
    run(a.lock,a.cache,a.output)
if __name__=='__main__':main()
