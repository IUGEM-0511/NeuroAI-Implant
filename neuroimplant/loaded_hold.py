"""Externally supported loaded-hold proxy, separated from EMG model and reference eligibility."""
import numpy as np
from . import way_physiology as w

def force_stable(f,offset):
    """Sustained positive grip and signed load magnitude, not a single transient."""
    f=np.asarray(f,float)-np.asarray(offset,float)
    if f.ndim!=2 or f.shape[1]!=2 or len(f)<5 or not np.isfinite(f).all():return False
    if not (f[:,0]>=1).all() or not (np.abs(f[:,1])>=.5).all():return False
    med=np.median(f,axis=0)
    if not (np.sign(f)==np.sign(med)).all():return False
    return bool((np.ptp(f,axis=0)<=np.maximum(.5,.1*np.abs(med))).all())

def fit(rows,base,duration):
    if base is None:return {'status':'external_reference_unavailable'}
    off=base['offset'];rest=base['limit']
    pool=[r for r in rows if r['phase']=='hold' and force_stable(r['force'],off)]
    trials={r['trial'] for r in pool}
    left={r['trial'] for r in pool if r['sample']+w.STEP<=duration*w.FS/2}
    right={r['trial'] for r in pool if r['sample']>=duration*w.FS/2}
    res={'force_windows':len(pool),'force_trials':len(trials),'half_trials':[len(left),len(right)]}
    if len(pool)<10 or len(trials)<5 or min(len(left),len(right))<3:return res|{'status':'insufficient_loaded_hold'}
    q90=np.quantile(np.stack([r['motion'] for r in pool]),.90,axis=0)
    caps=[];moving_counts=[]
    for j in range(4):
        mov=[r for r in rows if r['phase'] in ('reach','lift','return') and r['motion'][j]>2*rest[j]]
        n=len({r['trial'] for r in mov})
        moving_counts.append([len(mov),n])
        caps.append(float(np.quantile([r['motion'][j] for r in mov],.25)) if len(mov)>=10 and n>=5 else None)
    res|={'hold_q90':q90.tolist(),'moving_counts':moving_counts,'moving_q25':caps}
    if any(v is None for v in caps) or not np.isfinite(q90).all() or (q90<=0).any() or not np.isfinite(caps).all() or min(caps)<=0:
        return res|{'status':'insufficient_position_contrast'}
    return res|{'status':'qualified','limit':np.minimum(q90,caps).tolist()}

def evaluate(rows,base,hold):
    if base is None:return [{'hold_phase':r['phase']=='hold','hold_reference_available':False,'force_stable':False,'rest_motion':False,
                              'hold_motion':False,'rest_sustained':False,'loaded_hold':False,'rest_pair_stable':False,'loaded_pair_stable':False} for r in rows]
    off=base['offset'];rest=base['limit'];available=hold['status']=='qualified'
    out=[];prev=None
    for r in rows:
        phase=r['phase']=='hold';f=bool(phase and force_stable(r['force'],off))
        restm=bool(f and (r['motion']<=rest).all())
        holdm=bool(f and available and (r['motion']<=hold['limit']).all())
        adj=prev is not None and r['sample']==prev['sample']+w.STEP and r['trial']==prev['trial']
        restpair=bool(restm and adj and out[-1]['rest_motion'])
        holdpair=bool(holdm and adj and out[-1]['hold_motion'])
        # Additional stringent secondary: no force jump across the two windows.
        pair_stable=bool(adj and force_stable(np.concatenate([prev['force'],r['force']]),off))
        out.append({'hold_phase':phase,'hold_reference_available':available,'force_stable':f,'rest_motion':restm,'hold_motion':holdm,
                    'rest_sustained':restpair,'loaded_hold':holdpair,'rest_pair_stable':bool(restpair and pair_stable),'loaded_pair_stable':bool(holdpair and pair_stable)})
        prev=r
    return out
