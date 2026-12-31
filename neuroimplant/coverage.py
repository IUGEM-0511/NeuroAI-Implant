"""Minimum-coverage acquisition and source-calibrated novelty; retrospective only."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from . import active as a,contrastive as c,fewshot as f,risk as r,sequential as s
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
MODES=('fixed','random','stratified','soft_active','constrained')
LEVELS=('low','mid','full')
METHODS=('direct','proto','proto_novel')+tuple(f'{m}_{b}_{kind}' for b in LEVELS for m in MODES for kind in ('candidate','trusted'))+('constrained_mid_raw',)
PRIMARY='constrained_mid_trusted'
MIN_COVER=2
def stratified_order(keys,af):
    strata=np.argmax(af,axis=1)
    groups=[sorted(np.where(strata==j)[0].tolist(),key=lambda i:(-af[i,j],i)) for j in range(len(keys))]
    out=[]
    while any(groups):
        for g in groups:
            if g:out.append(g.pop(0))
    return out
def constrained_order(keys,af,hard,budget,oracle):
    if not 0<budget<=len(af):raise ValueError('budget')
    cnt={int(k):0 for k in keys};selected=[]
    for _ in range(budget):
        deficit=np.asarray([max(0,MIN_COVER-cnt[k])/MIN_COVER if k!=r.LEFT else 0. for k in keys])
        gain=af@deficit
        tie=hard.copy()
        if r.LEFT in keys and not cnt[r.LEFT]:tie=tie+.25*af[:,keys.index(r.LEFT)]
        i=max((i for i in range(len(af)) if i not in selected),key=lambda i:(gain[i],tie[i],-i))
        selected.append(i)
        for k in set(oracle(i)):
            if k in cnt:cnt[k]+=1
    return selected

def orders(keys,af,hard,oracle,seed,budget):
    # Oracle access is incremental, separately budgeted for adaptive methods.
    n=len(af)
    return {'fixed':list(range(budget)),'random':np.random.default_rng(seed).permutation(n)[:budget].tolist(),
            'stratified':stratified_order(keys,af)[:budget],
            'soft_active':a.query_active(keys,af,hard,budget,oracle),
            'constrained':constrained_order(keys,af,hard,budget,oracle)}

def source_dispersion(model,temp,src,ref):
    X,_,cats,_=c.phase_rows(model,temp,src,ref);X=X[:,:-1]
    return {int(k):float(np.sqrt(np.mean(np.var(X[cats==k],axis=0,ddof=1)))) for k in np.unique(cats) if (cats==k).sum()>=2}
def uncertain_update(model,temp,d,ref,source,disp):
    X,_,C,H=c.phase_rows(model,temp,d,ref);X=X[:,:-1]
    updated=dict(source);stats={}
    for k in source:
        rows=X[C==k];n=len(rows);entry={'n':n,'rms_se':None,'loo_max_rms':None,'source_dispersion':disp.get(k),'weight':0.}
        if k!=r.LEFT and n>=2 and k in disp:
            mean=rows.mean(0);se=float(np.sqrt(np.mean(np.var(rows,axis=0,ddof=1))/n))
            # Difference of leave-one-out mean from full mean, in feature units.
            loo=float(np.sqrt(np.mean((rows-mean)**2,axis=1)).max()/(n-1))
            weight=n/(8+n)/(1+se/(disp[k]+1e-6))
            updated[k]=source[k]+weight*(mean-source[k]);entry.update(rms_se=se,loo_max_rms=loo,weight=float(weight))
        stats[int(k)]=entry
    return updated,stats,int(((C!=r.LEFT)&(H>=.5)).sum())

def radius(scores,alpha=.1):
    v=np.asarray(scores);n=len(v);rank=math.ceil((n+1)*(1-alpha))
    return float(np.sort(v)[rank-1]) if n and rank<=n else None

def support_fit(model,prob,source):
    keys,dist=a.distances(f.features(model,prob),source);dist=np.sqrt(dist);counts={}
    for j,k in enumerate(keys):
        vals=[]
        for lo,hi in zip(prob.offsets,prob.offsets[1:]):
            phase=prob.category[lo:hi]==k
            if phase.any():vals.append(float(dist[lo:hi,j][phase].max()))
        counts[int(k)]={'n':len(vals),'radius':radius(vals)}
    return counts
def supported(x,source,support,omit=()):
    keys,dist=a.distances(x,source);dist=np.sqrt(dist);valid=np.zeros(len(x),bool)
    if support.get(r.LEFT,{}).get('radius') is None or r.LEFT in omit:return valid
    for j,k in enumerate(keys):
        rad=support[k]['radius']
        if rad is not None and k not in omit:valid|=dist[:,j]<=rad
    return valid
def score(model,temp,d,ref,source,updated,support=None):
    q=a.score(model,temp,d,ref,source,updated)
    return q if support is None else np.where(supported(f.features(model,d),source,support),q,0.)
def support_counts(d,mask,classes):
    out={}
    for cl in [r.LEFT,*classes]:
        # A phase is fully rejected only if every scored window unsupported.
        n=k=0
        for lo,hi in zip(d.offsets,d.offsets[1:]):
            m=d.category[lo:hi]==cl
            if m.any():n+=1;k+=int(not mask[lo:hi][m].any())
        out[int(cl)]=[k,n]
    return out
def coverage_ok(cov,classes,stats):
    return bool(classes and all(cov.get('state_'+str(k),0)>=MIN_COVER and stats.get(k,{}).get('weight',0)>0 for k in classes))
def trust(cov,classes,stats,tune_cov,pol,q,base):
    return bool(coverage_ok(cov,classes,stats) and min(tune_cov.values())>0 and pol['risk_recall_feasible'] and f.strict_empirical(q,base))
def identity(model,temp,ref,source,upd,th,classes,support,kind):
    h=hashlib.sha256(a.fingerprint(model,temp,ref,source,upd,th,classes,kind).encode())
    h.update(json.dumps(support,sort_keys=True).encode());return h.hexdigest()
def evaluate(model,temp,ref,source,upd,support,tune,audit,test,classes,alpha,kind='proto'):
    def sc(d):
        if kind=='direct':return f.score(model,temp,d,ref,False)
        return score(model,temp,d,ref,source,upd,support)
    p,th,tq=c.operating(tune,sc(tune),classes)
    au,_=f.evaluate(audit,sc(audit),th,classes);lim=f.bounds(au,alpha);gate=f.audit_gate(p,au,lim)
    ts=sc(test);obs,_=f.evaluate(test,ts,th,classes);diag,_=f.evaluate(test,ts,p['threshold'],classes)
    return {'policy':p,'tune_operating':tq,'operating_threshold':th,'fingerprint':identity(model,temp,ref,source,upd,th,classes,support,kind),'audit':au,'audit_bounds':lim,
            'audit_alpha':alpha,'gate':gate,'test':obs,'gated_test':obs if gate else f.zero_counts(obs),'diagnostic_test':diag,'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs),
            'ranking':c.discrimination(test,ts,classes),'zero_error_required_per_endpoint':math.ceil(math.log(alpha)/math.log1p(-s.BUDGET))}
def diagnostic(row):
    return dict(row,gated_test=f.zero_counts(row['test']),diagnostic_only=True)
def run_person(days,key,required_classes=()):
    src,prob=s.split(days[0],.75);hist,_=s.split(days[1],.5);model=r.fit(src);v=prob.y>=0;temp=r.temp_fit(r.logits(model,prob)[0][v],prob.y[v])
    if len(model.logprior)!=2:raise ValueError('not binary')
    classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,hist.category[hist.y==0]))|set(required_classes))
    zero=np.zeros(src.x.shape[1]+1);ref,hi=c.fit_delta(model,temp,src,zero,True)
    source=a.source_centers(model,temp,src,ref);disp=source_dispersion(model,temp,src,ref);sup=support_fit(model,prob,source)
    alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)));rows=[]
    for idx,day in enumerate(days[2:],2):
        pool,tune,audit,test=f.partition(day);A=len(pool.offsets)-1;budgets={'low':max(1,A//4),'mid':max(1,A//2),'full':A}
        keys,af,hard=a.acquisition_features(model,temp,pool,ref,source)
        def oracle(i):
            lo,hi=pool.offsets[i:i+2];return set(map(int,pool.category[lo:hi]))-{-1}
        methods={'direct':evaluate(model,temp,zero,{}, {},None,tune,audit,test,classes,alpha,'direct'),
                 'proto':evaluate(model,temp,ref,source,source,None,tune,audit,test,classes,alpha),
                 'proto_novel':evaluate(model,temp,ref,source,source,sup,tune,audit,test,classes,alpha)}
        base=methods['proto_novel'];tc=c.coverage(tune,classes);selection={};cache={}
        # Separate oracle runs per declared level. Adaptive selection may not see full-budget labels for lower budget.
        for lev,B in budgets.items():
            choices=orders(keys,af,hard,oracle,140+idx,B);selection[lev]={}
            for mode,ids in choices.items():
                ix=tuple(sorted(ids))
                if ix not in cache:
                    sel=a.selected_data(pool,ids);upd,stats,hb=uncertain_update(model,temp,sel,ref,source,disp);cov=c.coverage(sel,classes)
                    candidate=evaluate(model,temp,ref,source,upd,sup,tune,audit,test,classes,alpha)
                    cache[ix]=upd,stats,hb,cov,candidate
                upd,stats,hb,cov,cand=cache[ix]
                ok=trust(cov,classes,stats,tc,cand['policy'],cand['tune_operating'],base['tune_operating'])
                name=f'{mode}_{lev}'
                methods[name+'_candidate']=diagnostic(cand);methods[name+'_trusted']=cand if ok else base
                selection[lev][mode]={'indices':ids,'coverage':cov,'covered_bg_ge2':sum(cov.get('state_'+str(k),0)>=MIN_COVER for k in classes),
                                      'coverage_pass':coverage_ok(cov,classes,stats),'stats':stats,'hard_background_phases':hb,'accepted':ok}
                if mode=='constrained' and lev=='mid':
                    methods['constrained_mid_raw']=diagnostic(evaluate(model,temp,ref,source,upd,None,tune,audit,test,classes,alpha))
        x=f.features(model,test);mask=supported(x,source,sup);challenge={}
        for cl in classes:
            if cl in sup and sup[cl]['radius'] is not None:
                q=support_counts(test,supported(x,source,sup,(cl,)),classes);challenge[int(cl)]={'omitted':q[cl],'target':q[r.LEFT]}
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('pool','tune','audit','test'),(pool,tune,audit,test))},
                     'budgets':budgets,'selection':selection,'methods':methods,'support_reject':support_counts(test,mask,classes),'pseudo_unknown':challenge})
        print(key,day.key,'middle coverage',[(m,selection['mid'][m]['covered_bg_ge2']) for m in MODES],'recall',methods[PRIMARY]['test']['recall'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'person':key,'classes':classes,'source_support':sup,'source_hardneg':hi,'dates':rows}
def summarize(people):
    rr=[d for p in people for d in p['dates']]
    if not rr:return {}
    out={'people':len(people),'dates':len(rr),'fold_events':{k:sum(d['fold_events'][k] for d in rr) for k in ('pool','tune','audit','test')},'selection':{},'methods':{},'paired':{}}
    for lev in LEVELS:
        out['selection'][lev]={'budget_each':sum(d['budgets'][lev] for d in rr),'modes':{}}
        for mode in MODES:
            ss=[d['selection'][lev][mode] for d in rr];st=[v for q in ss for k,v in q['stats'].items() if v['weight']>0]
            out['selection'][lev]['modes'][mode]={'covered_bg_ge2':sum(q['covered_bg_ge2'] for q in ss),'coverage_pass':sum(q['coverage_pass'] for q in ss),'accepted':sum(q['accepted'] for q in ss),
                'hard_phases':sum(q['hard_background_phases'] for q in ss),'updated_class_dates':len(st),'mean_se':r.avg([q['rms_se'] for q in st]),'mean_loo_rms':r.avg([q['loo_max_rms'] for q in st]),'mean_weight':r.avg([q['weight'] for q in st])}
        out['paired'][lev]={mode:{kind:sum(f.strict_empirical(d['methods'][f'constrained_{lev}_{kind}']['test'],d['methods'][f'{mode}_{lev}_{kind}']['test']) for d in rr) for kind in ('candidate','trusted')} for mode in MODES if mode!='constrained'}
    for name in METHODS:
        mm=[d['methods'][name] for d in rr]
        out['methods'][name]={'test':s.rates(mm,'test'),'gated_test':s.rates(mm,'gated_test'),'diagnostic_test':s.rates(mm,'diagnostic_test'),'gate_passes':sum(d['gate'] for d in mm),'empirical_pass':sum(d['empirical_pass'] for d in mm),
                             'breach_dates':sum(d['empirical_breach'] for d in mm),'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in mm),'macro_auc':r.avg([d['ranking']['all_background'] for d in mm]),'mean_audit_ucb':r.avg([d['audit_bounds']['all'] for d in mm])}
    def total(v):return [sum(x[i] for x in v) for i in (0,1)]
    out['support']={'target_rejected':total([d['support_reject'][r.LEFT] for d in rr]),'background_rejected':total([q for d in rr for cl,q in d['support_reject'].items() if cl!=r.LEFT]),
                    'target_radius_missing_instances':sum(p['source_support'].get(r.LEFT,{}).get('radius') is None for p in people)}
    ch=[q for d in rr for q in d['pseudo_unknown'].values()]
    out['pseudo_unknown']={'comparisons':len(ch),'omitted_phase_rejected':total([q['omitted'] for q in ch]),'target_rejected':total([q['target'] for q in ch])}
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-spec',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    paths=[Path(__file__),ROOT/'docs/v140-protocol.md',ROOT/'neuroimplant/coverage_prepare.py',ROOT/'neuroimplant/active.py',ROOT/'neuroimplant/active_prepare.py',ROOT/'neuroimplant/contrastive.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/sequential.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'requirements-research.txt']
    out={'seal':{str(q.relative_to(ROOT)):digest(q) for q in paths},'spec_sha256':digest(args.input_spec),'primary':PRIMARY,'methods':list(METHODS),'people':[],'input_hashes':{}}
    for item in json.loads(args.input_spec.read_text()):
        p=ROOT/item['manifest'];lock=ROOT/item['lock'];m=json.loads(p.read_text())
        if m['dataset']!=item['dataset'] or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][item['key']]={'manifest':digest(p),'lock':digest(lock)}
        ds=[s.load(p,m,k) for k in item['days']];q=run_person(ds,item['key'],item.get('required_classes',[]));q['cohort']=item['cohort'];out['people'].append(q)
    groups=sorted(set(p['cohort'] for p in out['people']));out['summary']={k:summarize([p for p in out['people'] if p['cohort']==k]) for k in groups};out['summary']['all']=summarize(out['people'])
    write(args.output,out);print('saved',args.output,digest(args.output),flush=True)
if __name__=='__main__':main()
