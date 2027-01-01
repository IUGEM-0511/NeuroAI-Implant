"""Mechanical hold-change proxies; no subjective intent inference or neural decisions."""
import numpy as np
from . import loaded_hold as h, way_physiology as w
def fit(rows,base,hold):
    if base is None or hold['status']!='qualified':return {'status':'hold_reference_unavailable'}
    labels=h.evaluate(rows,base,hold);ds=[];trials=set()
    for i in range(1,len(rows)):
        if labels[i]['loaded_pair_stable']:
            ds.append(np.abs(np.median(rows[i]['force'],0)-np.median(rows[i-1]['force'],0)))
            trials.add(rows[i]['trial'])
    stat={'pairs':len(ds),'trials':len(trials)}
    if len(ds)<10 or len(trials)<5:return stat|{'status':'insufficient_calibration_pairs'}
    q=np.quantile(ds,.95,axis=0)
    if not np.isfinite(q).all() or (q<=0).any():return stat|{'status':'invalid_variability_reference'}
    return stat|{'status':'qualified','q95_N':q.tolist()}

def evaluate(rows,base,hold,adj):
    result=[]
    for i,row in enumerate(rows):
        z={'change_proxy':'nonhold','change_axes':[]}
        if row['phase']!='hold':result.append(z);continue
        z['change_proxy']='reference_unavailable'
        if base is None or hold['status']!='qualified' or adj['status']!='qualified':result.append(z);continue
        z['change_proxy']='insufficient_contiguous_hold'
        if i<2:result.append(z);continue
        seq=rows[i-2:i+1]
        if not all(x['phase']=='hold' and x['trial']==row['trial'] and x['sample']==row['sample']-(2-k)*w.STEP for k,x in enumerate(seq)):
            result.append(z);continue
        z['change_proxy']='unsupported_force_or_anchor'
        f=np.stack([x['force'] for x in seq])-base['offset'];motions=np.stack([x['motion'] for x in seq])
        if not np.isfinite(f).all() or not np.isfinite(motions).all() or not all(h.force_stable(x,base['offset']) for x in (v['force'] for v in seq)) or not (np.sign(f)==np.sign(f[0,0])).all() or not (motions[0]<=hold['limit']).all():
            result.append(z);continue
        med=np.median(f,axis=1);threshold=np.maximum(np.maximum(adj['q95_N'],.25),.1*np.abs(med[0]))
        delta=med[1:]-med[0];above=np.abs(delta)>threshold
        stable=bool((motions<=hold['limit']).all())
        move=bool(((motions[1:]>hold['limit'])&(motions[1:]>2*base['limit'])).any())
        both=above.all(0);same=both&(np.sign(delta[0])==np.sign(delta[1]))
        opposite=both&~same
        if not above.any() and stable:z['change_proxy']='within_envelope'
        elif above[0].any() and not above[1].any() and stable:z['change_proxy']='transient_return'
        elif same.any() and not opposite.any():
            z['change_proxy']='sustained_change_stable_posture' if stable else 'sustained_change_motion' if move else 'unresolved'
            z['change_axes']=np.flatnonzero(same).tolist()
        else:z['change_proxy']='unresolved'
        result.append(z)
    return result
