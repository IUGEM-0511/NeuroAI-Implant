"""Descriptive matched diagnostics; no independence or command-risk claims."""
from pathlib import Path
from collections import Counter,defaultdict
import json
ROOT=Path(__file__).resolve().parents[1]
MODELS=('fixed','local','dynamic','provisional_only','dynamic_provisional_only')
HOLD=('hold_phase','force_stable','rest_motion','hold_motion','rest_sustained','loaded_hold','rest_pair_stable','loaded_pair_stable')
def counts(rows):
    c=Counter(windows=len(rows))
    for z in rows:
        for key in MODELS:c[key]+=int(z[key])
        c['dynamic_gain']+=int(z['dynamic'] and not z['local'])
        c['dynamic_loss']+=int(z['local'] and not z['dynamic'])
        c['permanent_alert']+=int(any(z['alert']));c['dynamic_alert']+=int(any(z['dynamic_alert']))
        c['no_permanent_qualified_unalerted']+=int(not any(q and not a for q,a in zip(z['qualified'],z['alert'])))
        c['no_dynamic_qualified_unalerted']+=int(not any(q and not a for q,a in zip(z['qualified'],z['dynamic_alert'])))
        if 'ordinary_units' in z:
            c['recovered_unit_strong_windows']+=int(bool(set(z['dynamic_ordinary_units'])-set(z['ordinary_units'])))
        assert not z['local'] or z['dynamic']
        assert not z['dynamic'] or z['fixed']
    return dict(c)
def block_counts(records):
    n=Counter();aa=Counter();bb=Counter()
    for r in records:
        for a,b in zip(r['permanent_blocks'],r['dynamic_blocks']):
            if 'partial' in a:n['partial']+=1;continue
            n['complete']+=1
            aa.update(a['events']);bb.update(b['recovery_actions'])
            n['permanent_new_alerts']+=sum(not x and y for x,y in zip(a['before'],a['after']))
            n['dynamic_new_alerts']+=sum(not x and y for x,y in zip(b['before'],b['after']))
            n['dynamic_releases']+=b['recovery_actions'].count('released')
            n['dynamic_realerts']+=sum(not x and y and c>0 for x,y,c in zip(b['before'],b['after'],b['release_count']))
    return {'blocks':dict(n),'permanent_block_events':dict(aa),'recovery_actions':dict(bb)}
def summary(records,tag):
    groups=defaultdict(list);rows=[]
    for r in records:
        for z in r['rows']:rows.append(z);groups[z[tag]].append(z)
    return {'all':counts(rows),'strata':{k:counts(v) for k,v in sorted(groups.items())}}|block_counts(records)
def with_hold(records):
    result=summary(records,'stratum')
    rows=[z for r in records for z in r['rows']]
    result['hold']={k:counts([z for z in rows if z[k]]) for k in HOLD}
    result['old_stationary']=counts([z for z in rows if z['stratum']=='stationary_force'])
    result['hold_overlap']={'old_and_new':sum(z['stratum']=='stationary_force' and z['loaded_hold'] for z in rows),
                             'new_only':sum(z['stratum']!='stationary_force' and z['loaded_hold'] for z in rows),
                             'old_only':sum(z['stratum']=='stationary_force' and not z['loaded_hold'] for z in rows),
                             'reference_unavailable':sum(z['hold_phase'] and not z['hold_reference_available'] for z in rows)}
    events=Counter()
    for r in records:
        bytrial=defaultdict(list)
        for z in r['rows']:bytrial[z['trial']].append(z)
        events['trials']+=len(bytrial)
        for zs in bytrial.values():
            for name,ss in [('supported',[z for z in zs if z['stratum'] in ('force_and_motion','motion_supported','stationary_force')]),
                            ('quiet',[z for z in zs if z['stratum']=='rest_quiet']),
                            ('loaded',[z for z in zs if z['loaded_hold']]),('loaded_pair_stable',[z for z in zs if z['loaded_pair_stable']])]:
                if not ss:continue
                events[name+'_trials']+=1
                for k in MODELS:events[name+'_'+k]+=int(any(z[k] for z in ss))
    result['trial_counts']=dict(events)
    return result
def main():
    a=json.loads((ROOT/'results/v340-audit.json').read_text());x=json.loads((ROOT/'benchmarks/background-v340-lock.json').read_text())
    groups=defaultdict(list)
    for r in x['hyser']:groups[r['cohort']+'_'+r['task']].append(r)
    out={'hyser':summary(x['hyser'],'force'),'hyser_groups':{k:summary(v,'force') for k,v in groups.items()}}
    for k in ('way_development','way_prospective'):
        out[k]=with_hold(x[k]);out[k+'_subjects']={r['subject']:with_hold([r]) for r in x[k]};out[k+'_qc']=a[k]
    out['reproduced_rows']=sum(r['prior_rows_exact'] for r in a['hyser']+a['way_development'])
    out['reproduced_blocks']=sum(r['prior_blocks_exact'] for r in a['hyser']+a['way_development'])
    out['risk']={'risk_budget':.01,'min_recall':.1,'new_commands':0,'certificate':False}
    (ROOT/'results/v340-summary.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
