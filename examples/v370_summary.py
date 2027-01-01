"""Descriptive, matched summaries of frozen offline waveform experiments."""
import json
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from v370_audit import MODES
ROOT=Path(__file__).resolve().parents[1]

def count(rows):
    ret={'windows':len(rows),'fixed':sum(x['fixed'] for x in rows),'permanent':sum(x['local'] for x in rows)}
    for k in MODES:
        ret[k]=sum(x['quality'][k]['local'] for x in rows)
        ret[k+'_unit_windows']=sum(len(x['quality'][k]['ordinary_units']) for x in rows)
        ret[k+'_loss_vs_slow']=sum(x['dynamic'] and not x['quality'][k]['local'] for x in rows)
        ret[k+'_any_unit_loss']=sum(set(x['quality'][k]['ordinary_units'])!=set(x['dynamic_ordinary_units']) for x in rows)
        ret[k+'_hard_mask_unit_windows']=sum(sum(x['quality'][k].get('hard_mask',[])) for x in rows)
        ret[k+'_persistent_unit_windows']=sum(sum(x['quality'][k]['fast_before']) for x in rows)
    return ret

def natural(recs):
    rows=[x for r in recs for x in r['rows']];strata=defaultdict(list)
    for x in rows:strata[x['stratum']].append(x)
    events={}
    for k in MODES:
        es=[e for r in recs for e in r['fast_events'][k]]
        events[k]=dict(Counter(e['kind']+':'+e['cause'] for e in es))
    return {'all':count(rows),'strata':{k:count(v) for k,v in strata.items()},
            'activity':count([x for x in rows if x['stratum'] in ('motion_supported','force_and_motion','stationary_force') or x['loaded_hold']]),
            'loaded_hold':count([x for x in rows if x['loaded_hold']]),'strict_hold':count([x for x in rows if x['loaded_pair_stable']]),
            'fast_events':events,'slow_alerts':sum(sum(not a and b for a,b in zip(x['before'],x['after'])) for r in recs for x in r['dynamic_blocks'] if 'before' in x),
            'slow_releases':sum(x.get('recovery_actions',[]).count('released') for r in recs for x in r['dynamic_blocks'])}
def stress(items):
    group=defaultdict(list)
    for r in items:
        if r['status']=='analyzed':group[r['scenario']].append(r)
    ret={}
    for name,records in group.items():
        ret[name]={}
        for mode in MODES:
            rs=[x['models'][mode] for x in records];ds=[x for x in rs if x['incident_detected']]
            rec=[x for x in ds if x['postoffset_recovered']]
            median=lambda v:float(np.median(v)) if v else None
            ret[name][mode]={'n':len(rs),'prealert':sum(x['prealert'] for x in rs),'incident_detected':len(ds),
                'latency_median_s':median([x['latency_s'] for x in ds]),
                'persistent_incidents':sum(x['persistent_incident_detected'] for x in rs),
                'immediate_exposure_windows':sum(x['immediate_exposure_windows'] for x in rs),'premature_releases':sum(x['premature_releases'] for x in rs),
                'detected_alerted_at_offset':sum(x['alert_at_offset'] is True for x in ds),'detected_recovered':len(rec),
                'recovery_median_s':median([x['recovery_delay_s'] for x in rec]),
                'affected':{k:sum(x['affected'][k] for x in rs) for k in rs[0]['affected']},
                'postoffset':{k:sum(x['postoffset'][k] for x in rs) for k in rs[0]['postoffset']}}
    return ret
def main():
    a=json.loads((ROOT/'results/v370-audit.json').read_text());l=json.loads((ROOT/'benchmarks/background-v370-lock.json').read_text())
    out={k:natural([r for r in l['records'] if r['cohort']==k]) for k in ('development','prospective')}
    out['prospective_by_run']={r['run']:natural([r]) for r in l['records'] if r['cohort']=='prospective'}
    out['stress']=stress(a['stress']);out['records']=a['records']
    out['reproduced_rows']=sum(r.get('prior_rows_exact',0) for r in a['records']);out['reproduced_blocks']=sum(r.get('prior_blocks_exact',0) for r in a['records'])
    out['risk']={'risk_budget':.01,'min_recall':.1,'new_commands':0,'certificate':False}
    (ROOT/'results/v370-summary.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
