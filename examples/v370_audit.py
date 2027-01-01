"""Sealed held-out WAY waveform diagnostics with matched slow-reference comparator."""
from pathlib import Path
import argparse,json,zlib
import numpy as np
from neuroimplant import way_physiology as w, loaded_hold as h, fast_quarantine as f
from neuroimplant import reference_recovery as r, motion_alignment as m
from neuroimplant.falcon_reference import digest
from v310_fetch import verify
from v340_audit import combine
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'docs/v370-selection.json'
SCENARIOS=('sham_transient','sham_persistent','up_transient','up_persistent','down_persistent',
           'gradual_persistent','line_transient','broadband_transient','flat_transient')

from v360_audit import read, calculate as baseline, metrics as old_metrics
from neuroimplant import graded_quarantine as g
MODES=('slow','combined')+g.MODES

def calculate(sd,ratio,fault,idx,seg,eligible,ref,threshold):
    a,b,ab,bb,old=baseline(sd,ratio,fault,idx,seg,eligible,ref,threshold)
    modes={k:old[k] for k in ('slow','combined')}
    modes.update({k:g.stream(sd,ratio,fault,idx,seg,eligible,ref['refs'],ref['qualified'],threshold,b,k) for k in g.MODES})
    return a,b,ab,bb,modes

def metrics(rows,slow,blocks,events,idx,mask,eligible,on,off,other,activity):
    res,lock=old_metrics(rows,slow,blocks,events,idx,mask,eligible,on,off,other,activity)
    # Previous metric measures persistent union events; add instantaneous current-window masks.
    immediate=[int(t+w.STEP) for t,z,ok in zip(idx,rows,mask) if ok and z.get('hard_mask',[False])[0]]
    persistent=[e['sample'] for e in res['events'] if e['kind']=='isolate' and on<e['sample']<=off]
    times=persistent+immediate
    incident=not res['prealert'] and bool(times)
    res['persistent_incident_detected']=res['incident_detected'];res['persistent_latency_s']=res['latency_s']
    res['incident_detected']=incident;res['latency_s']=(min(times)-on)/w.FS if incident else None
    res['immediate_exposure_windows']=len(immediate)
    lock['immediate']=immediate
    return res,lock

def stress(run,waves,idx,seg,eligible,ref,line,clean,duration,activity):
    stats=[];locks=[]
    for j in [i for i,q in enumerate(ref['qualified']) if q][:2]:
        rr={'refs':[ref['refs'][j]],'qualified':[True]};lim=line[j:j+1]
        other={k:np.array([any(u!=j for u in x['ordinary_units']) for x in clean[k][0]]) for k in MODES}
        for name in SCENARIOS:
            corrupted,mask=f.perturb(waves[:,:,j:j+1],idx,duration,name,ref['refs'][j]['full']['median'],zlib.crc32(f'{run}:{j}'.encode()))
            base={'run':run,'channel':j,'scenario':name}
            if not mask.any():stats.append(base|{'status':'no_exposure'});continue
            on=int(idx[mask][0]);post=idx>=.5*duration*w.FS
            off=int(idx[post][0]) if name.endswith('transient') and post.any() else int(idx[mask][-1]+w.STEP)
            sd,ratio,fault=f.waveform(corrupted)
            _,b,_,bb,modes=calculate(sd,ratio,fault,idx,seg,eligible,rr,lim)
            res={};lock={}
            for k,(xs,es) in modes.items():
                if name.startswith('sham'):
                    assert all((j in y['ordinary_units'])==x['local'] and y['alert'][j]==x['alert'][0] and y['fast_after'][j]==x['fast_after'][0] and y.get('hard_mask',[False]*len(y['alert']))[j]==x.get('hard_mask',[False])[0] for x,y in zip(xs,clean[k][0])),(run,j,k)
                res[k],lock[k]=metrics(xs,b,bb,es,idx,mask,eligible,on,off,other[k],activity)
            stats.append(base|{'status':'analyzed','onset_sample':on,'offset_sample':off,'models':res})
            locks.append(base|{'affected':np.flatnonzero(mask).tolist(),'models':lock})
    return stats,locks

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--lock',type=Path,required=True);a=ap.parse_args()
    assert not a.output.exists() and not a.lock.exists()
    plan=json.loads(PLAN.read_text());old=ROOT/'results/v360-audit.json';prior=ROOT/'benchmarks/background-v360-lock.json'
    assert digest(old)=='5ef922847a200131d7956d6f3c83e9fce16179a8475f45279d2a6bf49b1e370c'
    assert digest(prior)=='16aa49bb5750929bbac594c7db84dbcb0d717aa072bf92609dbe5bad47a6ca7e'
    risk=json.loads(old.read_text())['risk'];previous={z['run']:z for z in json.loads(prior.read_text())['records'] if z['cohort']=='prospective'}
    av=json.loads((ROOT/'results/v370-availability.json').read_text());assert set(av)==set(plan['paths'])
    stats=[];locks=[];ss=[];sl=[];cache={}
    for cohort in ('development','prospective'):
        for run in plan[cohort]:
            subject=int(run.split('/')[0][-2:]);cal=run.rsplit('-',1)[0]+'-01'
            base={'run':run,'cohort':cohort,'calibration':cal}
            if cohort=='prospective' and not all(av[k] for k in av if k.startswith(run+'_')):
                stats.append(base|{'status':'unavailable'});continue
            try:
                if cal not in cache:
                    tr,tqc,_,_,rat,_=read(cal,'340' if subject<=8 else '350')
                    ref=w.fit(tr,tqc['duration_s']);assert ref is not None
                    cache[cal]=(ref,h.fit(tr,ref,tqc['duration_s']),f.thresholds(rat),tqc)
                ref,hold,line,tqc=cache[cal]
                test,vqc,waves,sd,ratio,fault=read(run,'360' if cohort=='development' else '370')
            except (AssertionError,ValueError,KeyError,OSError,IndexError) as e:
                if cohort=='development':raise
                stats.append(base|{'status':'structural_failure','detail':str(e)});print(base,e,flush=True);continue
            replay,rb,stat=w.evaluate(test,ref)
            idx=np.array([x['sample'] for x in test]);seg=np.cumsum([i==0 or x['trial']!=test[i-1]['trial'] for i,x in enumerate(test)])-1
            eligible=np.array([x['stratum']=='rest_quiet' for x in replay])
            permanent,b,ab,bb,modes=calculate(sd,ratio,fault,idx,seg,eligible,ref,line)
            assert rb==ab
            rows=combine(replay,b,h.evaluate(test,ref,hold))
            exact=0
            if cohort=='development':
                o=previous[run]
                assert len(o['rows'])==len(rows) and all(all(z[k]==v for k,v in x.items()) for x,z in zip(rows,o['rows'])) and ab==o['permanent_blocks'] and bb==o['dynamic_blocks']
                exact=len(rows)
                for k in ('slow','combined'):
                    assert json.loads(json.dumps(modes[k][1]))==o['fast_events'][k]
                    assert all({t:v for t,v in z.items() if t!='sample'}==x['quality'][k] for z,x in zip(modes[k][0],o['rows']))
            for i,row in enumerate(rows):
                row['quality']={k:{t:v for t,v in modes[k][0][i].items() if t!='sample'} for k in MODES}
                for k in MODES:assert set(row['quality'][k]['ordinary_units'])<=set(row['dynamic_ordinary_units'])
            events={k:v[1] for k,v in modes.items()}
            locks.append(base|{'rows':rows,'permanent_blocks':ab,'dynamic_blocks':bb,'fast_events':events})
            stats.append(base|stat|{'windows':len(rows),'prior_rows_exact':exact,'prior_blocks_exact':len(ab) if exact else 0,
                                  'calibration_qc':tqc,'evaluation_qc':vqc,'line_threshold':line.tolist()})
            print(cohort,run,len(rows),ref['qualified'],{k:len(v) for k,v in events.items()},flush=True)
            if cohort=='prospective':
                activity=np.array([x['stratum'] in ('motion_supported','force_and_motion','stationary_force') or x['loaded_hold'] for x in rows])
                s,l=stress(run,waves,idx,seg,eligible,ref,line,modes,vqc['duration_s'],activity)
                ss.extend(s);sl.extend(l);print('stress',run,len(s),flush=True)
    a.lock.write_text(json.dumps({'records':locks,'stress':sl},indent=2,allow_nan=False)+'\n')
    inputs=('docs/v370-protocol.md','docs/v370-selection.json','neuroimplant/graded_quarantine.py','examples/v370_audit.py')
    a.output.write_text(json.dumps({'risk':risk|{'status':'unchanged_prior_policy_no_certificate','new_commands':0},
        'prior_result_sha256':digest(old),'prior_lock_sha256':digest(prior),'records':stats,'stress':ss,'lock_sha256':digest(a.lock),
        'availability_sha256':digest(ROOT/'results/v370-availability.json'),'seal':{k:digest(ROOT/k) for k in inputs}},indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
