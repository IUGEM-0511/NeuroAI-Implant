"""v1.6.0: limited-label class-specific prototype repair and conditional rejection.
Offline comparison only; candidate scores are not authorization for physical control.
"""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from . import active as a,calibration as ca,contrastive as c,coverage as cv,fewshot as f,risk as r,sequential as s,support as v
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
MARGIN=.1
MIN_FIT=2
REBUILD_MIN=4
METHODS=('legacy_direct','v150_dynamic','v150_full','fixed_union','fixed_target','fixed_margin',
         'target_shift_union','target_shift_margin','all_shift_union','all_shift_target','all_shift_exclusive','all_shift_margin',
         'all_shift_margin4','all_shift_margin8')
PRIMARY='all_shift_margin'

def phase_means(model,d,keys):
    x=f.features(model,d);out={k:[] for k in keys}
    for lo,hi in zip(d.offsets,d.offsets[1:]):
        for k in keys:
            m=d.category[lo:hi]==k
            if m.any():out[k].append(x[lo:hi][m].mean(0))
    return {k:np.asarray(vv) for k,vv in out.items()}

def shift_centers(source,means,fit_dist,source_scores,keys,variant):
    """Shift only selected class; fit and verification are disjoint whole events."""
    updated={k:vv.copy() for k,vv in source.items()};info={}
    for k in keys:
        rows=means[k];n=len(rows);sr=cv.radius(source_scores[k],v.ALPHA);dd=fit_dist[k]
        outside=None if sr is None else sum(x>sr for x in dd)
        fail=None if outside is None else ca.lower(outside,len(dd),v.ALPHA)>v.ALPHA
        w=0.;mode='fixed' if k in source else 'missing_source_center'
        if k in source and n>=MIN_FIT and (variant=='all' or variant=='target' and k==r.LEFT):
            use_full=n>=REBUILD_MIN and (sr is None or fail)
            w=1. if use_full else n/(n+4.)
            updated[k]=source[k]+w*(rows.mean(0)-source[k]);mode='rebuild' if use_full else 'shrink'
        info[k]={'fit_n':n,'source_radius':sr,'fit_outside':outside,'fit_failure':fail,'weight':w,'mode':mode,
                 'shift_rms':float(np.sqrt(np.mean((updated[k]-source[k])**2))) if k in source else None}
    return updated,info

def verify_radii(source_scores,original,updated,info,keys):
    """Preserve source radii or cap missing-radius heuristic at observed source max.
    The held-out new-date verification data did not fit the moved centers.
    Small-n comparisons are descriptive, not coverage certificates.
    """
    ret={}
    for k in keys:
        ss=source_scores[k];old=original[k];new=updated[k];sr=cv.radius(ss,v.ALPHA)
        outside=None if sr is None else sum(x>sr for x in new)
        old_outside=None if sr is None else sum(x>sr for x in old)
        lo=None if outside is None else ca.lower(outside,len(new),v.ALPHA)
        hi=None if outside is None else ca.upper(outside,len(new),v.ALPHA)
        fail=lo is not None and lo>v.ALPHA
        rad=sr;mode='transferred' if sr is not None else 'missing'
        if fail:rad=None;mode='failed_verification'
        if sr is None and len(ss)>=2 and len(new)>=2 and len(ss)+len(new)>=v.MIN_RADIUS:
            # Rank heuristic mixes source residuals and held-out current residuals;
            # never extend beyond the largest observed source residual.
            proposed=cv.radius(ss+new,v.ALPHA)
            if proposed is not None:
                rad=min(proposed,max(ss));mode='historical_cap_heuristic'
                outside=sum(x>rad for x in new)
                lo=ca.lower(outside,len(new),v.ALPHA);hi=ca.upper(outside,len(new),v.ALPHA)
                if lo>v.ALPHA:rad=None;mode='failed_verification'
        if info[k]['mode']=='missing_source_center':rad=None;mode='missing_source_center'
        ret[k]={'radius':rad,'mode':mode,'source_radius':sr,'source_n':len(ss),'val_n':len(new),
                'old_outside':old_outside,'new_outside':outside,'exceedance_lcb':lo,'exceedance_ucb':hi,
                'mean_old_distance':float(np.mean(old)) if len(old) else None,'mean_new_distance':float(np.mean(new)) if len(new) else None}
    return ret

def geometry(x,centers,radii,mode,margin=MARGIN):
    """Union baseline, target-only, strict exclusive, or normalized distance margin.
    Missing radii permit diagnostic scoring only; independent evidence gate fails closed.
    """
    keys,ds=a.distances(x,centers);ds=np.sqrt(ds)
    target=np.zeros(len(x),bool);bg=np.zeros(len(x),bool);td=np.full(len(x),np.inf);bd=np.full(len(x),np.inf)
    for j,k in enumerate(keys):
        rad=radii[k]['radius']
        if rad is None:continue
        d=ds[:,j];inside=d<=rad
        # A zero-radius ball accepts only an exact center.
        nd=d/max(rad,1e-12)
        if k==r.LEFT:target=inside;td=nd
        else:bg|=inside;bd=np.minimum(bd,nd)
    rt=radii.get(r.LEFT,{}).get('radius')
    if rt is None:accept=np.zeros(len(x),bool)
    elif mode=='union':accept=target|bg
    elif mode=='target':accept=target
    elif mode=='exclusive':accept=target&~bg
    elif mode=='margin':
        # Relative separation plus target-radius criterion. No available bg means no margin evidence.
        accept=target&np.isfinite(bd)&(td+margin<bd)
    else:raise ValueError('geometry mode')
    return accept,target,bg,target&bg

def evidence_ok(radii,keys):
    return all(radii[k]['radius'] is not None and radii[k]['val_n']>=2 for k in keys)

def mask_counts(d,mask,classes):
    ans={}
    for cl in [r.LEFT,*classes]:
        k=n=0
        for lo,hi in zip(d.offsets,d.offsets[1:]):
            m=d.category[lo:hi]==cl
            if m.any():n+=1;k+=int(mask[lo:hi][m].any())
        ans[cl]=[k,n]
    return ans

def prepare(z,pool,keys,variant,budget):
    # Pool labels may be used only up to declared budget; chronological half fit, half verify.
    n=min(budget,len(pool.offsets)-1);nf=n//2
    if nf<1 or n-nf<1:raise ValueError('need two disjoint early events')
    fit=r.subset(pool,0,nf);val=r.subset(pool,nf,n)
    m=z['model'];source=z['centers'];means=phase_means(m,fit,keys)
    oldfit=v.per_class(v.distances_by_event(m,fit,source),keys)
    centers,info=shift_centers(source,means,oldfit,z['source'],keys,variant)
    old=v.per_class(v.distances_by_event(m,val,source),keys)
    new=v.per_class(v.distances_by_event(m,val,centers),keys)
    radii=verify_radii(z['source'],old,new,info,keys)
    return centers,radii,info,{'budget':n,'fit':nf,'verify':n-nf}

def evaluate(z,center,rad,info,budget,mode,tune,audit,test,classes,alpha):
    m=z['model'];t=z['temp'];keys=[r.LEFT,*classes]
    def sc(d):
        # Frozen discriminative score for all geometry ablations; only region changes.
        mask,*_=geometry(f.features(m,d),center,rad,mode)
        return np.where(mask,a.score(m,t,d,z['ref'],z['centers'],z['centers']),0.)
    pol,th,tq=c.operating(tune,sc(tune),classes)
    au,_=f.evaluate(audit,sc(audit),th,classes);lim=f.bounds(au,alpha);rg=f.audit_gate(pol,au,lim)
    eg=evidence_ok(rad,keys);gate=rg and eg
    ts=sc(test);obs,_=f.evaluate(test,ts,th,classes);diag,_=f.evaluate(test,ts,pol['threshold'],classes)
    masks=geometry(f.features(m,test),center,rad,mode)
    ident=hashlib.sha256(cv.identity(m,t,z['ref'],z['centers'],center,th,classes,rad,'conditional_'+mode).encode()).hexdigest()
    return {'policy':pol,'operating_threshold':th,'tune_operating':tq,'fingerprint':ident,'audit':au,'audit_bounds':lim,'audit_alpha':alpha,
            'risk_gate':rg,'evidence_gate':eg,'gate':gate,'test':obs,'diagnostic_test':diag,'gated_test':obs if gate else f.zero_counts(obs),
            'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs),'ranking':c.discrimination(test,ts,classes),
            'radii':rad,'update':info,'budget':budget,'geometry':{k:mask_counts(test,mask,classes) for k,mask in zip(('accepted','target_inside','background_inside','overlap'),masks)}}

def run_person(days,key,required_classes=()):
    hist,_=s.split(days[1],.5)
    classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,hist.category[hist.y==0]))|set(required_classes))
    keys=[r.LEFT,*classes]
    leg=v.source_fit(days[0],keys,'legacy');z=v.source_fit(days[0],keys,'balanced50')
    srcmeans=phase_means(z['model'],z['prob'],keys)
    alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)))
    rows=[]
    for idx,day in enumerate(days[2:],2):
        pool,tune,audit,test=f.partition(day);n=len(pool.offsets)-1
        # Very short pools cannot separate fit and verification (no operation instead).
        if n<2:raise ValueError('early pool too short for two disjoint roles')
        methods={}
        methods['legacy_direct']=v.eval_method(leg,None,tune,audit,test,classes,alpha,'direct')
        def oracle(i):return v.distances_by_event(z['model'],r.subset(pool,i,i+1),z['centers'])[0]
        for name,dyn in [('v150_dynamic',True),('v150_full',False)]:
            ev,log=v.acquire(z['source'],oracle,keys,n,dyn)
            methods[name]=v.eval_method(z,ev,tune,audit,test,classes,alpha,current_required=True)
            methods[name]['budget']={'budget':log[-1]['queried']}
        variants={'fixed':('union','target','margin'),'target':('union','margin'),'all':('union','target','exclusive','margin')}
        for variant,modes in variants.items():
            center,rad,info,bud=prepare(z,pool,keys,variant,n)
            for mode in modes:
                name=('fixed' if variant=='fixed' else variant+'_shift')+'_'+mode
                methods[name]=evaluate(z,center,rad,info,bud,mode,tune,audit,test,classes,alpha)
        for b in (4,8):
            center,rad,info,bud=prepare(z,pool,keys,'all',b)
            methods[f'all_shift_margin{b}']=evaluate(z,center,rad,info,bud,'margin',tune,audit,test,classes,alpha)
        # Drift in source-calibration versus early fitting labels, independent per class.
        curmeans=phase_means(z['model'],r.subset(pool,0,n//2),keys)
        drift={k:s.drift_test(srcmeans[k],curmeans[k],16000+idx*10+k) for k in keys}
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('pool','tune','audit','test'),(pool,tune,audit,test))},
                     'drift':drift,'methods':methods})
        print(key,day.key,'target update',methods[PRIMARY]['update'][r.LEFT]['mode'],'target radius',methods[PRIMARY]['radii'][r.LEFT]['mode'],
              'recall',methods[PRIMARY]['test']['recall'],'error',methods[PRIMARY]['test']['all'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'key':key,'classes':classes,'source':z['audit'],'dates':rows}

def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'fold_events':{k:sum(d['fold_events'][k] for d in rows) for k in ('pool','tune','audit','test')},'methods':{},
         'target_drift':{'assessable':sum(d['drift'][r.LEFT]['p'] is not None for d in rows),'flags':sum(d['drift'][r.LEFT]['flag'] for d in rows)},
         'background_drift':{'assessable':sum(q['p'] is not None for d in rows for k,q in d['drift'].items() if k!=r.LEFT),'flags':sum(q['flag'] for d in rows for k,q in d['drift'].items() if k!=r.LEFT)}}
    for k in METHODS:
        mm=[d['methods'][k] for d in rows]
        q={'test':s.rates(mm,'test'),'gated_test':s.rates(mm,'gated_test'),'diagnostic_test':s.rates(mm,'diagnostic_test'),
           'gate_passes':sum(d['gate'] for d in mm),'risk_gate_passes':sum(d['risk_gate'] for d in mm),'evidence_passes':sum(d['evidence_gate'] for d in mm),
           'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in mm),'empirical_pass':sum(d['empirical_pass'] for d in mm),'breach_dates':sum(d['empirical_breach'] for d in mm),
           'macro_auc':r.avg([d['ranking']['all_background'] for d in mm]),
           'budget':sum(d.get('budget',{}).get('budget',0) for d in mm)}
        if 'radii' in mm[0]:
            q['geometry']={}
            for prop in ('accepted','target_inside','background_inside','overlap'):
                q['geometry'][prop]={}
                for lab in ('target','background'):
                    vals=[vv for d in mm for cl,vv in d['geometry'][prop].items() if (cl==r.LEFT)==(lab=='target')]
                    q['geometry'][prop][lab]=[sum(vv[i] for vv in vals) for i in (0,1)]
            q['target_update_modes']={mode:sum(d['update'][r.LEFT]['mode']==mode for d in mm) for mode in ('fixed','missing_source_center','shrink','rebuild')}
            q['target_radius_dates']=sum(d['radii'][r.LEFT]['radius'] is not None for d in mm)
            q['target_val_pairs']=sum(d['radii'][r.LEFT]['mean_old_distance'] is not None for d in mm)
            q['target_val_distance_decreased']=sum(d['radii'][r.LEFT]['mean_old_distance'] is not None and d['radii'][r.LEFT]['mean_new_distance']<d['radii'][r.LEFT]['mean_old_distance'] for d in mm)
            q['target_val_old_outside']=sum(d['radii'][r.LEFT]['old_outside'] or 0 for d in mm)
            q['target_val_new_outside_source_only']=sum(d['radii'][r.LEFT]['new_outside'] or 0 for d in mm if d['radii'][r.LEFT]['source_radius'] is not None)
            q['fit']=sum(d['budget']['fit'] for d in mm);q['verify']=sum(d['budget']['verify'] for d in mm)
        out['methods'][k]=q
    out['paired_primary_vs_v150_full']=sum(f.strict_empirical(d['methods'][PRIMARY]['test'],d['methods']['v150_full']['test']) for d in rows)
    out['paired_primary_vs_v150_dynamic']=sum(f.strict_empirical(d['methods'][PRIMARY]['test'],d['methods']['v150_dynamic']['test']) for d in rows)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--input-spec',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    paths=[Path(__file__),ROOT/'docs/v160-protocol.md',*(ROOT/'neuroimplant'/x for x in ('stop_prepare.py','support.py','coverage.py','active.py','contrastive.py','fewshot.py','sequential.py','risk.py','calibration.py')),ROOT/'requirements-research.txt']
    out={'seal':{str(q.relative_to(ROOT)):digest(q) for q in paths},'spec_sha256':digest(args.input_spec),'primary':PRIMARY,'methods':list(METHODS),'people':[],'input_hashes':{}}
    for item in json.loads(args.input_spec.read_text()):
        q=ROOT/item['manifest'];lock=ROOT/item['lock'];m=json.loads(q.read_text())
        if m['dataset']!=item['dataset'] or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][item['key']]={'manifest':digest(q),'lock':digest(lock)}
        z=run_person([s.load(q,m,k) for k in item['days']],item['key'],item.get('required_classes',[]));z['cohort']=item['cohort'];out['people'].append(z)
    groups=sorted(set(d['cohort'] for d in out['people']));out['summary']={k:summarize([d for d in out['people'] if d['cohort']==k]) for k in groups};out['summary']['all']=summarize(out['people'])
    write(args.output,out);print('saved',args.output,digest(args.output),flush=True)
if __name__=='__main__':main()
