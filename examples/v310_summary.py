"""Read-only aggregation of frozen results; compare v3.0 exact comparator on reused records."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
def aggregate(p,locks,prior):
    old={r['run']:r['rows'] for r in prior['hyser']}
    groups=defaultdict(list)
    for r in p['audit']['records']:groups[(r['cohort'],r['task'])].append(r)
    result={}
    for (cohort,task),rows in groups.items():
        good=[r for r in rows if r['status']=='analyzed'];qual=[r for r in good if r['local_qualified']]
        c=defaultdict(Counter);cc=defaultdict(Counter);updates=Counter();transfer=Counter()
        for r in good:
            for f,a in r['counts'].items():
                for method in ['fixed','old_dynamic','candidate','support']:
                    assert sum(v for k,v in a.items() if k.startswith(method+'_'))==a['windows']
                c[f].update(a)
                if r['local_qualified']:cc[f].update(a)
            updates.update(r['candidate_updates'])
            if r['transfer_decision']:transfer[r['transfer_decision']]+=1
        result[cohort+'_'+task]={'selected':len(rows),'analyzed':len(good),'seconds':sum(r['seconds'] for r in good),'qualified':len(qual),
            'evaluation_windows':sum(r['evaluation_windows'] for r in good),'qual_windows':sum(r['evaluation_windows'] for r in qual),
            'references':{r['run']:r.get('reference_status',r['status']) for r in rows},'updates':dict(updates),
            'transfer':dict(transfer),'counts':{k:dict(v) for k,v in c.items()},
            'qualified_only':{k:dict(v) for k,v in cc.items()}}
    matches=[]
    for r in locks:
        if r['cohort']!='development':continue
        o=old[r['run']];n=r['rows']
        assert len(o)==len(n)
        for a,z in zip(o,n):
            assert (a['sample'],a['force'],a['fixed'],a['dynamic'])==(z['sample'],z['force'],z['fixed'],z['old_dynamic'])
        matches.append(r['run'])
    return {'groups':result,'prior_comparator_exact':matches}
def main():
    arg=argparse.ArgumentParser()
    for k in ('result','lock','prior-lock','output'):arg.add_argument('--'+k,type=Path,required=True)
    a=arg.parse_args();assert not a.output.exists()
    p,l,pr=[json.loads(x.read_text()) for x in (a.result,a.lock,a.prior_lock)]
    a.output.write_text(json.dumps(aggregate(p,l,pr),indent=2)+'\n')
if __name__=='__main__':main()
