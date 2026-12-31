"""v1.5: calibration evidence triage and target support recovery (offline only)."""
import argparse,json,math
from pathlib import Path
import numpy as np
from . import active as a,calibration as ca,contrastive as c,coverage as v,fewshot as f,risk as r,sequential as s
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
ALPHA=.1
MIN_RADIUS=9
MIN_FIT=4
MIN_CURRENT=2
METHODS=('legacy_direct','legacy_proto','legacy_novel','balanced25','balanced50','balanced50_mid','balanced50_full','balanced50_dynamic')
PRIMARY='balanced50_dynamic'

def categories(day):
    return [set(map(int,day.category[lo:hi]))-{-1} for lo,hi in zip(day.offsets,day.offsets[1:])]

def split_ids(cats,keys,budget):
    """Whole-event labelled source reservation; never sacrifice minimum fit coverage."""
    total={k:sum(k in row for row in cats) for k in keys}
    held={k:0 for k in keys};chosen=[]
    for _ in range(budget):
        allowed=[i for i,row in enumerate(cats) if i not in chosen and
                 all(total[k]-held[k]-1>=min(MIN_FIT,total[k]) for k in row if k in total)]
        if not allowed:break
        # Prefer deficits; late chronological tie-break independent of signal and results.
        i=max(allowed,key=lambda i:(sum(max(0,MIN_RADIUS-held[k]) for k in cats[i] if k in held),i))
        chosen.append(i)
        for k in cats[i]&set(keys):held[k]+=1
    return sorted(chosen)

def distances_by_event(model,day,centers):
    keys,ds=a.distances(f.features(model,day),centers);ds=np.sqrt(ds)
    out=[]
    for lo,hi in zip(day.offsets,day.offsets[1:]):
        q={}
        for j,k in enumerate(keys):
            m=day.category[lo:hi]==k
            if m.any():q[k]=float(ds[lo:hi,j][m].max())
        out.append(q)
    return out

def per_class(records,keys):
    return {k:[row[k] for row in records if k in row] for k in keys}

def evidence(source,current,keys):
    """Radii are heuristics under drift; mixed-day rank is NOT a coverage guarantee.
    Source transfer is rejected if a descriptive lower bound detects excess exceedance.
    Repeated looks are diagnostics, not valid sequential inference.
    """
    ret={}
    for k in keys:
        ss=source.get(k,[]);cs=current.get(k,[])
        sr=v.radius(ss,ALPHA);cr=v.radius(cs,ALPHA)
        outside=sum(x>sr for x in cs) if sr is not None else None
        lo=ca.lower(outside,len(cs),ALPHA) if outside is not None else None
        hi=ca.upper(outside,len(cs),ALPHA) if outside is not None else None
        fail=lo is not None and lo>ALPHA
        rad=sr;mode='source' if sr is not None else 'missing'
        if sr is None or fail:
            if cr is not None:rad=cr;mode='current'
            elif sr is None and len(ss)>=MIN_CURRENT and len(cs)>=MIN_CURRENT and len(ss)+len(cs)>=MIN_RADIUS:
                rad=v.radius(ss+cs,ALPHA);mode='mixed_heuristic'
            else:rad=None;mode='failed' if fail else 'missing'
        ret[k]={'n':len(ss)+len(cs),'source_n':len(ss),'current_n':len(cs),'source_radius':sr,'radius':rad,'mode':mode,
                'source_exceedance':outside,'exceedance_lcb':lo,'exceedance_ucb':hi,'support_failure':bool(fail)}
    return ret

def enough(out,keys,current_required=False):
    return all(out[k]['radius'] is not None and (not current_required or out[k]['current_n']>=MIN_CURRENT) for k in keys)

def acquire(source,oracle,keys,budget,dynamic=False):
    records=[];looks=[]
    for j in range(budget+1):
        out=evidence(source,per_class(records,keys),keys)
        ready=enough(out,keys,True)
        looks.append({'queried':j,'ready':ready,'missing_radius':[k for k in keys if out[k]['radius'] is None],
                      'missing_current':[k for k in keys if out[k]['current_n']<MIN_CURRENT]})
        if j==budget or (dynamic and ready):return out,looks
        records.append(oracle(j))

def source_fit(day,keys,kind):
    cats=categories(day);n=len(cats);budget=n-int(n*.75) if kind!='balanced50' else n//2
    ids=list(range(n-budget,n)) if kind=='legacy' else split_ids(cats,keys,budget)
    if not ids:raise ValueError('no calibration reservation')
    fitids=sorted(set(range(n))-set(ids));src=a.selected_data(day,fitids);prob=a.selected_data(day,ids)
    model=r.fit(src);mask=prob.y>=0
    temp=r.temp_fit(r.logits(model,prob)[0][mask],prob.y[mask])
    zero=np.zeros(src.x.shape[1]+1);ref,_=c.fit_delta(model,temp,src,zero,True)
    centers=a.source_centers(model,temp,src,ref)
    source=per_class(distances_by_event(model,prob,centers),keys)
    return dict(model=model,temp=temp,ref=ref,zero=zero,centers=centers,source=source,prob=prob,
                audit={'reserved':len(ids),'requested':budget,'fit':len(fitids),'reserve_indices':ids,
                       'source_counts':{k:len(source[k]) for k in keys},'fit_counts':{k:sum(k in cats[i] for i in fitids) for k in keys}})

def support_map(e,centers):
    return {k:e[k] for k in centers}

def eval_method(z,ev,tune,audit,test,classes,alpha,kind='proto',current_required=False):
    m=z['model'];t=z['temp'];center=z['centers'];ref=z['ref'];support=None if ev is None else support_map(ev,center)
    if kind=='direct':center={};ref=z['zero']
    row=v.evaluate(m,t,ref,center,center,support,tune,audit,test,classes,alpha,kind)
    row['risk_gate']=row['gate']
    row['evidence_gate']=ev is None or enough(ev,[r.LEFT,*classes],current_required)
    row['gate']=row['risk_gate'] and row['evidence_gate']
    if not row['gate']:row['gated_test']=f.zero_counts(row['test'])
    if ev is not None:
        x=f.features(m,test);mask=v.supported(x,z['centers'],support)
        row['support_reject']=v.support_counts(test,mask,classes)
        row['evidence']=ev
        # Pseudo-unknown only when target and omitted known class have valid support.
        challenge={}
        if ev[r.LEFT]['radius'] is not None:
            for cl in classes:
                if cl in center and ev[cl]['radius'] is not None:
                    q=v.support_counts(test,v.supported(x,center,support,(cl,)),classes)
                    original=row['support_reject'][cl];target_original=row['support_reject'][r.LEFT]
                    challenge[cl]={'omitted':q[cl],'target':q[r.LEFT],'original_omitted':original,'original_target':target_original,
                                   'informative':original[0]<original[1] and target_original[0]<target_original[1]}
        row['pseudo_unknown']=challenge
    return row

def run_person(days,key,required_classes=()):
    hist,_=s.split(days[1],.5)
    classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,hist.category[hist.y==0]))|set(required_classes))
    keys=[r.LEFT,*classes]
    fits={k:source_fit(days[0],keys,k) for k in ('legacy','balanced25','balanced50')}
    alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)))
    rows=[]
    for idx,day in enumerate(days[2:],2):
        pool,tune,audit,test=f.partition(day);A=len(pool.offsets)-1
        methods={};leg=fits['legacy'];z=fits['balanced50']
        methods['legacy_direct']=eval_method(leg,None,tune,audit,test,classes,alpha,'direct')
        methods['legacy_proto']=eval_method(leg,None,tune,audit,test,classes,alpha)
        for name,k in [('legacy_novel','legacy'),('balanced25','balanced25'),('balanced50','balanced50')]:
            zz=fits[k];ev=evidence(zz['source'],{},keys)
            methods[name]=eval_method(zz,ev,tune,audit,test,classes,alpha)
        # Distances for a label query are computed only for the requested event.
        def oracle(i):
            return distances_by_event(z['model'],r.subset(pool,i,i+1),z['centers'])[0]
        looks={}
        for mode,budget in [('mid',max(1,A//2)),('full',A),('dynamic',A)]:
            ev,log=acquire(z['source'],oracle,keys,budget,mode=='dynamic')
            name='balanced50_'+mode;methods[name]=eval_method(z,ev,tune,audit,test,classes,alpha,current_required=True)
            looks[mode]=log
        n=looks['dynamic'][-1]['queried'];ev=methods[PRIMARY]['evidence']
        cur=s.event_features(r.subset(pool,0,n),z['model']) if n else np.empty((0,len(z['model'].mean)))
        drift=s.drift_test(s.event_features(z['prob'],z['model']),cur,150+idx)
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('pool','tune','audit','test'),(pool,tune,audit,test))},
                     'methods':methods,'looks':looks,'drift':drift,'support_failure':any(x['support_failure'] for x in ev.values()),
                     'support_failure_assessable':any(x['source_exceedance'] is not None and x['current_n']>=MIN_CURRENT for x in ev.values())})
        print(key,day.key,'queries',n,'/',A,'target',ev[r.LEFT]['mode'],'recall',methods[PRIMARY]['test']['recall'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'key':key,'classes':classes,'splits':{k:z['audit'] for k,z in fits.items()},'dates':rows}

def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'fold_events':{k:sum(d['fold_events'][k] for d in rows) for k in ('pool','tune','audit','test')},
         'splits':{},'methods':{},'queries':{},'drift_support_cross':{}}
    for k in ('legacy','balanced25','balanced50'):
        ss=[p['splits'][k] for p in people]
        out['splits'][k]={'reserved':sum(x['reserved'] for x in ss),'fit':sum(x['fit'] for x in ss),
                         'target_ge9':sum(x['source_counts'][r.LEFT]>=MIN_RADIUS for x in ss),
                         'all_ge9':sum(all(v>=MIN_RADIUS for v in x['source_counts'].values()) for x in ss)}
    for k in METHODS:
        mm=[d['methods'][k] for d in rows]
        q={'test':s.rates(mm,'test'),'gated_test':s.rates(mm,'gated_test'),'diagnostic_test':s.rates(mm,'diagnostic_test'),
           'gate_passes':sum(d['gate'] for d in mm),'risk_gate_passes':sum(d['risk_gate'] for d in mm),'evidence_passes':sum(d['evidence_gate'] for d in mm),
           'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in mm),'empirical_pass':sum(d['empirical_pass'] for d in mm),
           'breach_dates':sum(d['empirical_breach'] for d in mm),'macro_auc':r.avg([d['ranking']['all_background'] for d in mm])}
        if 'evidence' in mm[0]:
            q.update(target_supported_dates=sum(d['evidence'][r.LEFT]['radius'] is not None for d in mm),
                     target_modes={mode:sum(d['evidence'][r.LEFT]['mode']==mode for d in mm) for mode in ('source','current','mixed_heuristic','failed','missing')},
                     target_rejected=[sum(d['support_reject'][r.LEFT][i] for d in mm) for i in (0,1)])
            ch=[v for d in mm for v in d['pseudo_unknown'].values()]
            informative=[x for x in ch if x['informative']]
            q['pseudo_unknown']={'comparisons':len(ch),'informative':len(informative),
                                 **{name:[sum(x[name][i] for x in informative) for i in (0,1)] for name in ('omitted','original_omitted','target','original_target')}}
        out['methods'][k]=q
    for mode in ('mid','full','dynamic'):
        out['queries'][mode]={'count':sum(d['looks'][mode][-1]['queried'] for d in rows),'ready':sum(d['looks'][mode][-1]['ready'] for d in rows)}
    for d in rows:
        lab=('drift' if d['drift']['flag'] else 'no_drift' if d['drift']['p'] is not None else 'drift_unknown')+'_'+('failure' if d['support_failure'] else 'no_observed_failure' if d['support_failure_assessable'] else 'unassessable')
        out['drift_support_cross'][lab]=out['drift_support_cross'].get(lab,0)+1
    out['paired_dynamic_vs_legacy_novel']=sum(f.strict_empirical(d['methods'][PRIMARY]['test'],d['methods']['legacy_novel']['test']) for d in rows)
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-spec',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    paths=[Path(__file__),ROOT/'docs/v150-protocol.md',*(ROOT/'neuroimplant'/x for x in ('support_prepare.py','gono_prepare.py','coverage.py','active.py','contrastive.py','fewshot.py','sequential.py','risk.py','calibration.py')),ROOT/'requirements-research.txt']
    out={'seal':{str(q.relative_to(ROOT)):digest(q) for q in paths},'spec_sha256':digest(args.input_spec),'primary':PRIMARY,'methods':list(METHODS),'people':[],'input_hashes':{}}
    for item in json.loads(args.input_spec.read_text()):
        p=ROOT/item['manifest'];lock=ROOT/item['lock'];m=json.loads(p.read_text())
        if m['dataset']!=item['dataset'] or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][item['key']]={'manifest':digest(p),'lock':digest(lock)}
        q=run_person([s.load(p,m,k) for k in item['days']],item['key'],item.get('required_classes',[]));q['cohort']=item['cohort'];out['people'].append(q)
    groups=sorted(set(p['cohort'] for p in out['people']));out['summary']={k:summarize([p for p in out['people'] if p['cohort']==k]) for k in groups};out['summary']['all']=summarize(out['people'])
    write(args.output,out);print('saved',args.output,digest(args.output),flush=True)
if __name__=='__main__':main()
