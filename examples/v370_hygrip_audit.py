"""Clock and behavioral audit on verified original HDF5 with explicitly locked schema.
No inferred force/target signal, no optimized alignment lag.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from neuroimplant.multimodal_clock import clock_check
from v310_fetch import ROOT

def marker_array(obj,spec):
    attr=np.asarray(obj.attrs[spec['events_attr']],float)
    if spec['events_transpose']:attr=attr.T
    if attr.ndim!=2 or attr.shape[1]!=2 or len(attr)<6:raise ValueError('marker shape')
    labs=attr[:,spec['code_col']];t=attr[:,spec['time_col']]/spec['time_divisor']
    if not np.isfinite(attr).all() or (np.diff(t)<=0).any() or not np.equal(labs,np.round(labs)).all():raise ValueError('marker data')
    return labs.astype(int),t

def match(a,b):
    if not np.array_equal(a[0],b[0]):raise ValueError('event IDs/order differ')
    return clock_check(a[1],b[1],.01,6)

def rows(obj,spec):
    x=np.asarray(obj,float)
    if x.ndim==1 and spec.get('single_channel'):x=x[None,:]
    if not spec['channels_first']:x=x.T
    if x.ndim!=2 or not x.shape[1]:raise ValueError('source array shape')
    return x

def window_means(x,starts,fs,width=.1,sd=False):
    """No interpolation: nearest sample start and explicitly complete fixed bin."""
    at=np.rint(np.asarray(starts,float)*fs).astype(int);n=int(round(width*fs))
    if n<=0:return None
    valid=(at>=0)&(at+n<=x.shape[1])
    result=np.full((len(at),x.shape[0]),np.nan)
    for i in np.flatnonzero(valid):
        z=x[:,at[i]:at[i]+n]
        if np.isfinite(z).all():result[i]=z.std(1) if sd else z.mean(1)
    return result

def correlation(x,y):
    a=np.asarray(x,float).reshape(-1);b=np.asarray(y,float).reshape(-1);good=np.isfinite(a)&np.isfinite(b)
    if good.sum()<5 or np.std(a[good])==0 or np.std(b[good])==0:return {'n':int(good.sum()),'r':None}
    return {'n':int(good.sum()),'r':float(np.corrcoef(a[good],b[good])[0,1])}

def audit_group(group,root,spec):
    required=('force','emg');out={'status':'schema_checked'}
    data={};markers={};rates={};meta={}
    for k in required+('target',):
        if k not in spec or spec[k] is None:
            if k=='target':out['target_status']='not_identified_no_reconstruction';continue
            raise ValueError('missing required schema')
        z=spec[k];o=group[z['key']];x=rows(o,z);fs=float(root.attrs[z['rate_attr']]);data[k]=x;rates[k]=fs
        if not fs>0:raise ValueError('source rate')
        meta[k]={'samples':x.shape[1],'channels':x.shape[0],'fs':fs,'finite_fraction':float(np.isfinite(x).mean())}
        if z.get('events_attr'):markers[k]=marker_array(o,z)
    out['arrays']=meta
    if 'force' not in markers or 'emg' not in markers:raise ValueError('independent marker evidence missing')
    fm,em=markers['force'],markers['emg'];out['force_emg_clock']=c=match(fm,em)
    # Only a documented same-device native clock can support target without separate markers.
    if 'target' in data:
        if 'target' in markers:out['force_target_clock']=match(fm,markers['target'])
        elif spec['target'].get('same_force_clock') and rates['force']==rates['target'] and data['force'].shape[1]==data['target'].shape[1]:
            out['force_target_clock']={'status':'documented_same_native_clock_not_independent_markers'}
        else:out['force_target_clock']={'status':'target_clock_unresolved'}
    if not c['heldout_marker_pass']:
        out['behavior_status']='heldout_clock_gate_failed';return out
    if 'force_channels' not in spec or 'emg_channels' not in spec:
        out['behavior_status']='channel_mapping_unresolved';return out
    fc=spec['force_channels'];ec=spec['emg_channels'];task=spec['task_codes']
    result={}
    for code,hand in task.items():
        trial_starts=fm[1][fm[0]==int(code)]
        starts=(trial_starts[:,None]+np.arange(210)[None,:]*.1).ravel()
        # Affine map reference force clock -> EMG clock; no test-fit lag.
        actual=window_means(data['force'][np.atleast_1d(fc[hand])],starts,rates['force'])
        emg=window_means(data['emg'][ec[hand]],(starts-c['offset_s'])/c['slope'],rates['emg'],sd=True)
        z={'trials':len(trial_starts),'force_emg':correlation(actual.mean(1),emg.mean(1))}
        if 'target' in data and spec.get('target_channels'):
            tc=out.get('force_target_clock',{})
            tx=starts if tc.get('status')=='documented_same_native_clock_not_independent_markers' else (starts-tc['offset_s'])/tc['slope'] if tc.get('heldout_marker_pass') else None
            if tx is not None:
                target=window_means(data['target'][np.atleast_1d(spec['target_channels'][hand])],tx,rates['target'])
                z['target_force']=correlation(target.mean(1),actual.mean(1))
        result[hand]=z
    out['behavior']=result;out['behavior_status']='descriptive_no_lag_optimization';return out

def main():
    import h5py
    ap=argparse.ArgumentParser();ap.add_argument('--schema',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert not a.output.exists()
    schema=json.loads(a.schema.read_text());s=json.loads((ROOT/'docs/v370-hygrip-selection.json').read_text());v=json.loads((ROOT/'results/v370-hygrip-final-acquisition.json').read_text())
    p=ROOT/'data/hygrip-v370/hygrip.h5';assert v['verified'] and v['computed_md5']==s['md5'] and p.stat().st_size==s['size']
    result={'schema_sha256':hashlib.sha256(a.schema.read_bytes()).hexdigest(),'source_sha256':v['sha256'],'records':{}}
    with h5py.File(p,'r') as f:
        for sub in s['schema_development']+s['prospective']:
            try:record=audit_group(f[sub],f,schema)
            except (ValueError,KeyError,IndexError,TypeError) as e:record={'status':'unresolved','reason':str(e)}
            result['records'][sub]=record|{'cohort':'development' if sub in s['schema_development'] else 'prospective'}
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
