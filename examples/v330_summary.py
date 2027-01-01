"""Descriptive window and trial counts; no independent-sample confidence claims."""
from pathlib import Path
from collections import Counter,defaultdict
import json
ROOT=Path(__file__).resolve().parents[1]
def counts(rows):
    c=Counter(windows=len(rows))
    for r in rows:
        for k in ('fixed','global','local','provisional_only'):c[k]+=int(r[k])
        c['unresolved_fixed']+=int(r['fixed'] and not (r['local'] or r['provisional_only']))
        c['local_only_vs_global']+=int(r['local'] and not r['global'])
        c['any_alert']+=int(any(r['alert']))
        c['local_with_alert']+=int(r['local'] and any(r['alert']))
        c['no_qualified_unalerted']+=int(not any(q and not a for q,a in zip(r['qualified'],r['alert'])))
        assert not r['global'] or r['local']
        assert not r['local'] or r['fixed']
        assert not r['provisional_only'] or (r['fixed'] and not r['local'])
        if 'v320' in r:
            c['v320_ordinary']+=int(r['v320']=='strong_or_burst')
            c['v320_provisional']+=int(r['v320']=='provisional_strong')
            c['local_gain_vs_v320']+=int(r['local'] and r['v320']!='strong_or_burst')
            c['local_loss_vs_v320']+=int(not r['local'] and r['v320']=='strong_or_burst')
            c['local_from_v320_provisional']+=int(r['local'] and r['v320']=='provisional_strong')
    return dict(c)
def blocks(records):
    c=Counter();n=Counter()
    for r in records:
        for b in r['blocks']:
            if 'partial' in b:n['partial']+=1;continue
            n['complete']+=1;c.update(b['events'])
            n['new_local_alerts']+=sum(not a and z for a,z in zip(b['before'],b['after']))
    return {'blocks':dict(n),'unit_events':dict(c)}
def summary(records,tag):
    g=defaultdict(list)
    for r in records:
        for z in r['rows']:g[z[tag]].append(z)
    return {'by_stratum':{k:counts(v) for k,v in sorted(g.items())},'all':counts([z for r in records for z in r['rows']])}|blocks(records)
def trial_counts(records):
    c=Counter()
    for r in records:
        t=defaultdict(list)
        for z in r['rows']:t[z['trial']].append(z)
        for zs in t.values():
            c['valid_trials']+=1
            for typ,ls in [('supported',[z for z in zs if z['stratum'] in ('stationary_force','force_and_motion','motion_supported')]),
                           ('quiet',[z for z in zs if z['stratum']=='rest_quiet'])]:
                if not ls:continue
                c[typ+'_trials']+=1
                for k in ('fixed','global','local','provisional_only'):c[typ+'_'+k]+=int(any(z[k] for z in ls))
    return dict(c)
def main():
    a=json.loads((ROOT/'results/v330-audit.json').read_text())
    x=json.loads((ROOT/'benchmarks/background-v330-lock.json').read_text())
    h=x['hyser'];w=x['way'];g=defaultdict(list)
    for r in h:g[r['cohort']+'_'+r['task']].append(r)
    out={'hyser':summary(h,'force'),'hyser_groups':{k:summary(v,'force') for k,v in g.items()},
         'way':summary(w,'stratum')|{'trial_counts':trial_counts(w)},
         'way_subjects':{r['subject']:summary([r],'stratum')|{'trial_counts':trial_counts([r])} for r in w},
         'way_qc':a['way'],'reproduced_hyser_rows':sum(r['prior_rows_exact'] for r in a['hyser']),
         'hyser_prefix_qualified':{r['run']:r['qualified'] for r in a['hyser']},
         'risk':{'risk_budget':.01,'min_recall':.1,'new_commands':0,'certificate':False}}
    (ROOT/'results/v330-summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'hyser':out['hyser'],'way':out['way'],'qc':[{k:v for k,v in r.items() if k not in ('refs','offset_N','motion_q95_native')} for r in a['way']]},indent=2))
if __name__=='__main__':main()
