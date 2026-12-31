"""v1.7: event-balanced pairwise Fisher projection and rare-class regularized prototypes."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scipy.special import expit
from . import active as a,conditional as old,contrastive as c,coverage as cv,fewshot as f,risk as r,sequential as s,support as v
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
SHRINK=4.
MAX_RANK=4
METHODS=('legacy_direct','v150_full','v160_margin','base_soft','raw_soft','raw_margin','pca_soft','binary_soft',
         'multi_unreg_soft','multi_fixed_soft','multi_soft','multi_margin','multi_target','multi_soft4','multi_soft8')
PRIMARY='multi_soft'

def signfix(w):
    w=w.copy()
    for j in range(w.shape[1]):
        if w[np.argmax(np.abs(w[:,j])),j]<0:w[:,j]*=-1
    return w

def metric_fit(rows,kind,regularize=True,rank=None):
    """Class phase rows from source-fitting events ONLY; pairwise contrasts, not test labels."""
    keys=sorted(k for k,x in rows.items() if len(x));p=rows[keys[0]].shape[1]
    if r.LEFT not in keys or len(keys)<2:raise ValueError('need target/background')
    pool=np.concatenate([rows[k] for k in keys]);bg=np.concatenate([rows[k] for k in keys if k!=r.LEFT])
    means={k:rows[k].mean(0) for k in keys};centers={};count={};weights={}
    for k in keys:
        n=len(rows[k]);w=n/(n+SHRINK) if regularize else 1.
        prior=pool.mean(0) if k==r.LEFT else bg.mean(0)
        centers[k]=w*means[k]+(1-w)*prior;count[k]=n;weights[k]=w
    # Equally weight within-class covariance estimates from classes with >=2 phases.
    covs=[]
    for k in keys:
        if len(rows[k])>=2:
            x=rows[k]-means[k];covs.append(x.T@x/(len(x)-1))
    within=np.mean(covs,axis=0) if covs else np.zeros((p,p))
    cov=.4*within+.6*np.diag(np.diag(within))+.1*np.eye(p)
    maxrank=min(MAX_RANK,len(keys)-1,p) if rank is None else min(rank,p)
    if kind=='raw':W=np.eye(p)
    elif kind=='pca':
        _,_,vv=np.linalg.svd(pool-pool.mean(0),full_matrices=False);W=vv[:maxrank].T
    elif kind in ('binary','multi'):
        L=np.linalg.cholesky(cov)
        if kind=='binary':
            b=np.mean([centers[k] for k in keys if k!=r.LEFT],axis=0)
            diff=(centers[r.LEFT]-b)[:,None];maxrank=1
        else:
            # Pairwise target-vs-background AND between-background contrasts, including stop outcomes.
            diff=np.stack([centers[k]-centers[j] for i,k in enumerate(keys) for j in keys[i+1:]],axis=1)
        wh=np.linalg.solve(L,diff);u,sing,_=np.linalg.svd(wh,full_matrices=False)
        effective=min(maxrank,max(1,int(np.sum(sing>1e-9))))
        W=np.linalg.solve(L.T,u[:,:effective])
    else:raise ValueError('metric')
    W=signfix(W)
    return W,{k:centers[k]@W for k in keys},{'source_counts':count,'shrink_weight':weights,'rank':W.shape[1],'kind':kind,'regularized':regularize}

def xs(model,d,W):return f.features(model,d)@W

def means_in(x,d,keys):
    q={k:[] for k in keys}
    for lo,hi in zip(d.offsets,d.offsets[1:]):
        for k in keys:
            m=d.category[lo:hi]==k
            if m.any():q[k].append(x[lo:hi][m].mean(0))
    return {k:np.asarray(rr) for k,rr in q.items()}

def residuals(x,d,centers,keys):
    ks,ds=a.distances(x,centers);ds=np.sqrt(ds);q={k:[] for k in keys}
    for lo,hi in zip(d.offsets,d.offsets[1:]):
        for j,k in enumerate(ks):
            m=d.category[lo:hi]==k
            if m.any():q[k].append(float(ds[lo:hi,j][m].max()))
    return q

def gap(x,centers):
    keys,d=a.distances(x,centers);i=keys.index(r.LEFT);bg=[j for j,k in enumerate(keys) if k!=r.LEFT]
    return d[:,bg].min(1)-d[:,i]

def construct(z,source_fit,keys,kind,regularize=True,rank=None):
    model=z['model'];rows=old.phase_means(model,source_fit,keys)
    W,centers,info=metric_fit(rows,kind,regularize,rank)
    reserve=xs(model,z['prob'],W);ss=residuals(reserve,z['prob'],centers,keys)
    fitx=xs(model,source_fit,W);scale=max(.05,float(np.median(np.abs(gap(fitx,centers)))))
    return {'W':W,'centers':centers,'source':ss,'scale':scale,'info':info}

def adapt(z,metric,pool,keys,budget,variant='all'):
    n=min(budget,len(pool.offsets)-1);nf=n//2
    if nf<1:raise ValueError('early pool')
    fit=r.subset(pool,0,nf);val=r.subset(pool,nf,n);m=z['model'];W=metric['W'];cent=metric['centers']
    xf=xs(m,fit,W);xv=xs(m,val,W)
    cf,info=old.shift_centers(cent,means_in(xf,fit,keys),residuals(xf,fit,cent,keys),metric['source'],keys,variant)
    rv=old.verify_radii(metric['source'],residuals(xv,val,cent,keys),residuals(xv,val,cf,keys),info,keys)
    for k in info:
        # Fit-side update does not change metric or expand radii; retain count and shrinkage.
        info[k]['source_shrink_weight']=metric['info']['shrink_weight'].get(k)
    return cf,rv,info,{'budget':n,'fit':nf,'verify':n-nf}

def pair_auc(x,d,centers,classes):
    keys,dist=a.distances(x,centers);t=keys.index(r.LEFT);result={}
    def phase_values(sc,k):
        return [float(sc[lo:hi][d.category[lo:hi]==k].mean()) for lo,hi in zip(d.offsets,d.offsets[1:]) if (d.category[lo:hi]==k).any()]
    g=gap(x,centers);result['all_background']=c.auc(phase_values(g,r.LEFT),[p for k in classes for p in phase_values(g,k)])
    for k in classes:
        if k in keys:
            gg=dist[:,keys.index(k)]-dist[:,t];result['target_vs_'+str(k)]=c.auc(phase_values(gg,r.LEFT),phase_values(gg,k))
        else:result['target_vs_'+str(k)]=None
    for i,k in enumerate(classes):
        for j in classes[i+1:]:
            if k in keys and j in keys:
                gg=dist[:,keys.index(j)]-dist[:,keys.index(k)]
                result[f'background_{k}_vs_{j}']=c.auc(phase_values(gg,k),phase_values(gg,j))
            else:result[f'background_{k}_vs_{j}']=None
    return result

def evaluate(z,met,cent,rad,info,bud,mode,tune,audit,test,classes,alpha):
    m=z['model'];t=z['temp'];W=met['W'];keys=[r.LEFT,*classes]
    def sc(d):
        x=xs(m,d,W);logit=c.logits(m,t,d,z['ref'])
        if mode!='base':
            logit=logit+np.clip(gap(x,cent)/met['scale'],-2,2)
        sc=r.causal_mean(expit(logit)[:,None],d.offsets,3)[:,0]
        if mode in ('margin','target'):
            mask,*_=old.geometry(x,cent,rad,mode);sc=np.where(mask,sc,0.)
        return sc
    pol,th,tq=c.operating(tune,sc(tune),classes);au,_=f.evaluate(audit,sc(audit),th,classes);bounds=f.bounds(au,alpha)
    rg=f.audit_gate(pol,au,bounds);eg=old.evidence_ok(rad,keys);gate=rg and eg
    ts=sc(test);obs,_=f.evaluate(test,ts,th,classes);diag,_=f.evaluate(test,ts,pol['threshold'],classes)
    x=xs(m,test,W);masks=old.geometry(x,cent,rad,'union')
    h=hashlib.sha256(cv.identity(m,t,z['ref'],met['centers'],cent,th,classes,rad,'discriminant_'+mode).encode())
    h.update(np.asarray(W,dtype='<f8').tobytes());h.update(str(met['scale']).encode())
    return {'policy':pol,'operating_threshold':th,'tune_operating':tq,'fingerprint':h.hexdigest(),'audit':au,'audit_bounds':bounds,'audit_alpha':alpha,
            'risk_gate':rg,'evidence_gate':eg,'gate':gate,'test':obs,'gated_test':obs if gate else f.zero_counts(obs),'diagnostic_test':diag,
            'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs),'ranking':c.discrimination(test,ts,classes),
            'pair_auc':pair_auc(x,test,cent,classes),'geometry':{k:old.mask_counts(test,mask,classes) for k,mask in zip(('union','target_inside','background_inside','overlap'),masks)},
            'complete_radii':all(rad[k]['radius'] is not None for k in keys),'radii':rad,'update':info,'budget':bud,'rank':met['W'].shape[1]}

def run_person(days,key,required_classes=()):
    hist,_=s.split(days[1],.5);classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,hist.category[hist.y==0]))|set(required_classes))
    keys=[r.LEFT,*classes];leg=v.source_fit(days[0],keys,'legacy');z=v.source_fit(days[0],keys,'balanced50')
    sourcefit=a.selected_data(days[0],sorted(set(range(len(days[0].offsets)-1))-set(z['audit']['reserve_indices'])))
    multi=construct(z,sourcefit,keys,'multi');metrics={'multi':multi,'raw':construct(z,sourcefit,keys,'raw'),
        'pca':construct(z,sourcefit,keys,'pca',rank=multi['W'].shape[1]),'binary':construct(z,sourcefit,keys,'binary'),
        'multi_unreg':construct(z,sourcefit,keys,'multi',False)}
    alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)));rows=[]
    for idx,day in enumerate(days[2:],2):
        pool,tune,audit,test=f.partition(day);n=len(pool.offsets)-1;methods={}
        methods['legacy_direct']=v.eval_method(leg,None,tune,audit,test,classes,alpha,'direct')
        ev,log=v.acquire(z['source'],lambda i:v.distances_by_event(z['model'],r.subset(pool,i,i+1),z['centers'])[0],keys,n,False)
        methods['v150_full']=v.eval_method(z,ev,tune,audit,test,classes,alpha,current_required=True);methods['v150_full']['budget']={'budget':n}
        co,rr,inf,b=old.prepare(z,pool,keys,'all',n);methods['v160_margin']=old.evaluate(z,co,rr,inf,b,'margin',tune,audit,test,classes,alpha)
        for metname,mode,names,variant,budget in [
            ('raw','base','base_soft','all',n),('raw','soft','raw_soft','all',n),('raw','margin','raw_margin','all',n),
            ('pca','soft','pca_soft','all',n),('binary','soft','binary_soft','all',n),('multi_unreg','soft','multi_unreg_soft','all',n),
            ('multi','soft','multi_fixed_soft','fixed',n),('multi','soft','multi_soft','all',n),('multi','margin','multi_margin','all',n),
            ('multi','target','multi_target','all',n),('multi','soft','multi_soft4','all',4),('multi','soft','multi_soft8','all',8)]:
            met=metrics[metname];cent,rad,info,bud=adapt(z,met,pool,keys,budget,variant)
            methods[names]=evaluate(z,met,cent,rad,info,bud,mode,tune,audit,test,classes,alpha)
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('pool','tune','audit','test'),(pool,tune,audit,test))},'methods':methods})
        print(key,day.key,'rank',multi['info']['rank'],'primary',methods[PRIMARY]['test']['recall'],methods[PRIMARY]['test']['all'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'key':key,'classes':classes,'source':z['audit'],'metrics':{k:q['info'] for k,q in metrics.items()},'dates':rows}

def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'fold_events':{k:sum(d['fold_events'][k] for d in rows) for k in ('pool','tune','audit','test')},'methods':{}}
    for k in METHODS:
        mm=[d['methods'][k] for d in rows];q={'test':s.rates(mm,'test'),'gated_test':s.rates(mm,'gated_test'),'diagnostic_test':s.rates(mm,'diagnostic_test'),
             'gate_passes':sum(d['gate'] for d in mm),'risk_gate_passes':sum(d['risk_gate'] for d in mm),'evidence_passes':sum(d['evidence_gate'] for d in mm),
             'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in mm),'empirical_pass':sum(d['empirical_pass'] for d in mm),'breach_dates':sum(d['empirical_breach'] for d in mm),
             'rank_auc':r.avg([d['ranking']['all_background'] for d in mm]),'budget':sum(d.get('budget',{}).get('budget',0) for d in mm)}
        if 'pair_auc' in mm[0]:
            keys=sorted(set().union(*(d['pair_auc'] for d in mm)))
            q['pair_auc']={k:{'mean':r.avg([d['pair_auc'].get(k) for d in mm]),'assessable':sum(d['pair_auc'].get(k) is not None for d in mm)} for k in keys}
            q['complete_radius_dates']=sum(d['complete_radii'] for d in mm);q['target_radius_dates']=sum(d['radii'][r.LEFT]['radius'] is not None for d in mm)
            q['rank_mean']=r.avg([d['rank'] for d in mm])
            q['geometry']={}
            for prop in ('union','target_inside','background_inside','overlap'):
                q['geometry'][prop]={}
                for lab in ('target','background'):
                    vals=[v for d in mm for cl,v in d['geometry'][prop].items() if (cl==r.LEFT)==(lab=='target')]
                    q['geometry'][prop][lab]=[sum(xx[i] for xx in vals) for i in (0,1)]
        out['methods'][k]=q
    # Common-complete support subset, so missing radii cannot masquerade as better separation.
    common=[d for d in rows if d['methods']['raw_soft']['complete_radii'] and d['methods'][PRIMARY]['complete_radii']]
    out['common_complete_geometry']={'dates':len(common)}
    for k in ('raw_soft',PRIMARY):
        out['common_complete_geometry'][k]={}
        for lab in ('target','background'):
            vals=[v for d in common for cl,v in d['methods'][k]['geometry']['overlap'].items() if (cl==r.LEFT)==(lab=='target')]
            out['common_complete_geometry'][k][lab]=[sum(v[i] for v in vals) for i in (0,1)]
    out['paired_primary']={k:sum(f.strict_empirical(d['methods'][PRIMARY]['test'],d['methods'][k]['test']) for d in rows) for k in ('raw_soft','v150_full','v160_margin','base_soft')}
    out['target_pair_auc_gain_dates_vs_raw']=sum(d['methods'][PRIMARY]['pair_auc']['all_background'] is not None and d['methods']['raw_soft']['pair_auc']['all_background'] is not None and d['methods'][PRIMARY]['pair_auc']['all_background']>d['methods']['raw_soft']['pair_auc']['all_background'] for d in rows)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--input-spec',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    paths=[Path(__file__),ROOT/'docs/v170-protocol.md',*(ROOT/'neuroimplant'/x for x in ('diesburg_prepare.py','conditional.py','support.py','coverage.py','active.py','contrastive.py','fewshot.py','sequential.py','risk.py','calibration.py')),ROOT/'requirements-research.txt']
    out={'seal':{str(q.relative_to(ROOT)):digest(q) for q in paths},'spec_sha256':digest(args.input_spec),'primary':PRIMARY,'methods':list(METHODS),'people':[],'input_hashes':{}}
    for item in json.loads(args.input_spec.read_text()):
        q=ROOT/item['manifest'];lock=ROOT/item['lock'];m=json.loads(q.read_text())
        if m['dataset']!=item['dataset'] or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][item['key']]={'manifest':digest(q),'lock':digest(lock)}
        v0=run_person([s.load(q,m,k) for k in item['days']],item['key'],item.get('required_classes',[]));v0['cohort']=item['cohort'];out['people'].append(v0)
    groups=sorted(set(d['cohort'] for d in out['people']));out['summary']={k:summarize([d for d in out['people'] if d['cohort']==k]) for k in groups};out['summary']['all']=summarize(out['people'])
    write(args.output,out);print('saved',args.output,digest(args.output),flush=True)
if __name__=='__main__':main()
