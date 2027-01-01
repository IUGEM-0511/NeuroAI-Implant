"""Matched descriptive counts for natural and injected scenarios; no safety certificate."""
from pathlib import Path
from collections import Counter,defaultdict
import json,numpy as np
ROOT=Path(__file__).resolve().parents[1]
MODELS=('fixed','local','dynamic','window','provisional_only','dynamic_provisional_only','window_provisional_only')
def counts(rows):
    c=Counter(windows=len(rows))
    for z in rows:
        for k in MODELS:c[k]+=int(z[k])
        for name,key in [('block','dynamic'),('window','window')]:
            c[name+'_gain_vs_permanent']+=int(z[key] and not z['local'])
        c['window_gain_vs_block']+=int(z['window'] and not z['dynamic'])
        c['window_loss_vs_block']+=int(z['dynamic'] and not z['window'])
        c['window_extra_channel_vs_block']+=int(bool(set(z['window_ordinary_units'])-set(z['dynamic_ordinary_units'])))
        c['window_lost_channel_vs_block']+=int(bool(set(z['dynamic_ordinary_units'])-set(z['window_ordinary_units'])))
        c['v340_loaded_hold']+=int(z['loaded_hold']);c['v340_strict_pair']+=int(z['loaded_pair_stable'])
    return dict(c)
def blocks(records):
    out=Counter();actions=defaultdict(Counter)
    for r in records:
        for mode,key in [('permanent','permanent_blocks'),('block','dynamic_blocks'),('window','window_blocks')]:
            for b in r[key]:
                if 'before' not in b:continue
                out[mode+'_alerts']+=sum(not a and z for a,z in zip(b['before'],b['after']))
                if 'recovery_actions' in b:
                    ac=b['recovery_actions'];actions[mode].update(ac)
                    out[mode+'_qualified_alerts']+=ac.count('new_alert')
                    out[mode+'_releases']+=ac.count('released')
                    if 'window_actions' in b:
                        for u in b['window_actions']:actions['window_details'].update(u)
                    out[mode+'_realerts']+=sum(not a and z and c>0 for a,z,c in zip(b['before'],b['after'],b['release_count']))
    return {'events':dict(out),'actions':{k:dict(v) for k,v in actions.items()}}
def natural(records):
    rows=[z for r in records for z in r['rows']];s=defaultdict(list);a=defaultdict(list);tr=defaultdict(set)
    for r in records:
        for z in r['rows']:
            s[z['stratum']].append(z);a[z['change_proxy']].append(z);tr[z['change_proxy']].add((r['run'],z['trial']))
    return {'all':counts(rows),'strata':{k:counts(v) for k,v in s.items()},'change':{k:counts(v)|{'trials':len(tr[k])} for k,v in a.items()},
            'hold':counts([z for z in rows if z['loaded_hold']]),'strict_hold':counts([z for z in rows if z['loaded_pair_stable']])}|blocks(records)
def stress(s):
    g=defaultdict(list)
    for r in s:
        if r['status']=='analyzed':g[r['scenario']].append(r)
    out={}
    for scenario,rows in g.items():
        modes={}
        for m in ('permanent','block','window'):
            v=[r['models'][m] for r in rows]
            det=[r for r in v if r['incident_detected']];inc=[r for r in v if not r['prealert']]
            post=[r for r in det if r['alert_at_offset'] is not None]
            atoff=[r for r in post if r['alert_at_offset']]
            rec=[r for r in atoff if r['postoffset_release']]
            s1={k:sum(r['affected'][k] for r in v) for k in v[0]['affected']}
            s2={k:sum(r['postoffset'][k] for r in v) for k in v[0]['postoffset']}
            modes[m]={'scenarios':len(v),'prealert':len(v)-len(inc),'incident_eligible':len(inc),'incident_detected':len(det),
                'incident_with_any_external_block':sum(r['eligible_exposure_blocks']>0 for r in inc),
                'incident_with_two_external_blocks':sum(r['eligible_exposure_blocks']>=2 for r in inc),
                'detection_latency_s_median':float(np.median([r['incident_latency_s'] for r in det])) if det else None,
                'premature_events':sum(r['premature_releases'] for r in v),'premature_scenarios':sum(r['premature_releases']>0 for r in v),
                'detected_with_postoffset':len(post),'detected_alerted_at_offset':len(atoff),'postoffset_recovered':len(rec),
                'recovery_latency_s_median':float(np.median([r['postoffset_delay_s'] for r in rec])) if rec else None,
                'affected':s1,'postoffset':s2}
        out[scenario]=modes
    return out
def main():
    a=json.loads((ROOT/'results/v350-audit.json').read_text());x=json.loads((ROOT/'benchmarks/background-v350-lock.json').read_text())
    out={k:natural(x[k]) for k in ('development','prospective')}
    out['prospective_records']={r['run']:natural([r]) for r in x['prospective']}
    out['stress']=stress(a['stress']);out['prospective_qc']=a['prospective'];out['development_qc']=a['development']
    out['reproduced_rows']=sum(r['prior_rows_exact'] for r in a['development'])
    out['reproduced_blocks']=sum(r['prior_blocks_exact'] for r in a['development']);out['locked_hyser_rows']=a['locked_hyser_rows']
    out['risk']={'risk_budget':.01,'min_recall':.1,'new_commands':0,'certificate':False}
    (ROOT/'results/v350-summary.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
