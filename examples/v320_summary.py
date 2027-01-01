"""Read-only exact prior-comparator and frozen outcome aggregation."""
import argparse,json
from pathlib import Path
from collections import Counter,defaultdict
def aggregate(p,locks,prior):
    old={x['run']:x['rows'] for x in prior}
    matches=[];oldn=0
    for run in locks:
        if run['cohort']=='development':
            expected=old[run['run']]
            actual=[{k:v for k,v in r.items() if k!='v320'} for r in run['rows']]
            assert expected==actual,(run['run'],'prior mismatch')
            matches.append(run['run']);oldn+=len(actual)
        consumed=set()
        for v in run['blocks']:
            if v.get('used'):
                u=v['used'];starts={a['start'] for a in u}
                assert len(starts)==len(u) and consumed.isdisjoint(starts)
                assert len({a['segment'] for a in u})>=2 and sum(a['supported'] for a in u)>=8
                assert len(u)>=3 and max(a['end'] for a in u)<=v['end']
                consumed|=starts
    groups=defaultdict(list)
    for r in p['audit']['records']:groups[(r['cohort'],r['task'])].append(r)
    out={}
    for (co,t),rr in groups.items():
        analyzed=[r for r in rr if r['status']=='analyzed']
        c=defaultdict(Counter);ref=Counter();events=Counter();transfer=Counter();prom=0
        for r in analyzed:
            assert sum(a['windows'] for a in r['segmented_counts'].values())==r['evaluation_windows']
            for f,a in r['segmented_counts'].items():
                for method in ('fixed','old_dynamic','v310','v320','reference','support'):
                    assert sum(v for k,v in a.items() if k.startswith(method+'_'))==a['windows']
                c[f].update(a)
            events.update(r['segmented_events']);ref.update(r['reference_counts']);prom+=r['promotions']
            if r['transfer_decision']:transfer[r['transfer_decision']]+=1
        pos=Counter(c.get('weak',{}));pos.update(c.get('stronger',{}))
        out[co+'_'+t]={'selected':len(rr),'analyzed':len(analyzed),'initially_qualified':sum(r['local_qualified'] for r in analyzed),
                      'seconds':sum(r['seconds'] for r in analyzed),'windows':sum(r['evaluation_windows'] for r in analyzed),
                      'promotions':prom,'records_with_recovery':sum(r['ever_recovered_lower'] for r in analyzed),
                      'blocks':dict(events),'reference_windows':dict(ref),'transfer':dict(transfer),
                      'counts':{k:dict(v) for k,v in c.items()},'positive_force':dict(pos)}
    return {'prior_comparator_runs':matches,'prior_comparator_rows':oldn,'groups':out}
def main():
    pa=argparse.ArgumentParser()
    for k in ('result','lock','prior-lock','output'):pa.add_argument('--'+k,type=Path,required=True)
    a=pa.parse_args();assert not a.output.exists()
    out=aggregate(*[json.loads(x.read_text()) for x in (a.result,a.lock,a.prior_lock)])
    a.output.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
