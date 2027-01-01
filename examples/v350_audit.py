"""Locked natural replication, held-out gain stress, and force-change proxies."""
from pathlib import Path
import argparse,json
import numpy as np
from neuroimplant import way_physiology as w, loaded_hold as h, force_adjustment as f
from neuroimplant import reference_recovery as r, window_recovery as c, gain_stress as g
from neuroimplant.falcon_reference import digest
from v310_fetch import verify
from v340_audit import combine
ROOT=Path(__file__).resolve().parents[1]

def audit(version,cohort,old):
    root=ROOT/f'data/nm000979-v{version}';plan=json.loads((ROOT/f'docs/v{version}-selection.json').read_text())
    assert digest(root/'manifest-source.json')==plan['manifest_sha256']
    es={e['path']:e for e in json.loads((root/'manifest-source.json').read_text())}
    available=json.loads((ROOT/f'results/v{version}-availability.json').read_text())
    assert set(available)==set(plan['paths']) and all(verify(root/'raw'/k,es[k])==v for k,v in available.items())
    calibrations={x.split('/')[0]:x for x in plan['calibration']};cache={}
    stats=[];locks=[];stress=[];stresslocks=[]
    for ev in plan['prospective']:
        sub=ev.split('/')[0];cal=calibrations[sub];base={'subject':sub,'calibration':cal,'run':ev,'cohort':cohort}
        req=[x for x in plan['paths'] if x.startswith(cal+'_') or x.startswith(ev+'_')]
        if not all(available[x] for x in req):
            stats.append(base|{'status':'unavailable','missing':[x for x in req if not available[x]]});continue
        try:
            if cal not in cache:
                train,tqc=w.read_record(root,cal);ref=w.fit(train,tqc['duration_s']);hold=h.fit(train,ref,tqc['duration_s']);adjust=f.fit(train,ref,hold)
                cache[cal]=(tqc,ref,hold,adjust)
            tqc,ref,hold,adjust=cache[cal]
            test,vqc=w.read_record(root,ev);replay,rb,stat=w.evaluate(test,ref)
        except (ValueError,AssertionError,KeyError,OSError,IndexError) as e:
            if cohort=='development':raise
            stats.append(base|{'status':'structural_failure','detail':str(e)});print('way failure',ev,type(e).__name__,str(e),flush=True);continue
        hr=h.evaluate(test,ref,hold);fr=f.evaluate(test,ref,hold,adjust)
        meta=base|{'calibration_qc':tqc,'evaluation_qc':vqc,'windows':len(test),'hold_calibration':hold,'adjustment_calibration':adjust}|stat
        if ref is None:
            if cohort=='development':raise ValueError('development missing reference')
            stats.append(meta);locks.append(base|{'rows':[{'sample':x['sample'],'trial':x['trial'],'phase':x['phase'],'stratum':'unavailable_reference',
                'fixed':False,'local':False,'dynamic':False,'window':False,'alert':[False]*5,'dynamic_alert':[False]*5,'window_alert':[False]*5,'qualified':[False]*5,
                'provisional_only':False,'dynamic_provisional_only':False,'window_provisional_only':False,'window_ordinary_units':[],'ordinary_units':[],'dynamic_ordinary_units':[]}|y|z for x,y,z in zip(test,hr,fr)],
                'permanent_blocks':[],'dynamic_blocks':[],'window_blocks':[]});continue
        idx=[x['sample'] for x in test];seg=np.cumsum([i==0 or x['trial']!=test[i-1]['trial'] for i,x in enumerate(test)])-1
        eligible=[x['stratum']=='rest_quiet' for x in replay];views={'full':np.asarray([x['emg'] for x in test]).reshape(-1,5,5)}
        a,b,ab,bb=r.paired_stream(views,idx,seg,eligible,ref['refs'],ref['qualified'],w.STEP,w.FS)
        assert ab==rb and a==[{k:v for k,v in x.items() if k not in ('trial','phase','stratum','force_quiet','motion_quiet','force_active','motion_active')} for x in replay]
        prev=combine(replay,b,hr)
        if cohort=='development':
            o=old[ev];assert prev==o['rows'] and ab==o['permanent_blocks'] and bb==o['dynamic_blocks'],ev
        z,zb=c.candidate_stream(views,idx,seg,eligible,ref['refs'],ref['qualified'],w.STEP,w.FS)
        rows=[]
        for x,y,zz in zip(prev,z,fr):
            assert x['sample']==y['sample'] and x['fixed_units']==y['fixed_units'] and set(x['ordinary_units'])<=set(y['ordinary_units'])
            rows.append(x|{'window':y['local'],'window_alert':y['alert'],'window_recovery_counts':y['recovery_counts'],
                           'window_provisional_only':y['provisional_only'],'window_ordinary_units':y['ordinary_units']}|zz)
        locks.append(base|{'rows':rows,'permanent_blocks':ab,'dynamic_blocks':bb,'window_blocks':zb})
        stats.append(meta|{'prior_rows_exact':len(prev) if cohort=='development' else 0,'prior_blocks_exact':len(ab) if cohort=='development' else 0})
        print('way',cohort,ev,'trials',vqc,'windows',len(rows),'qual',ref['qualified'],'hold',hold['status'],'adjust',adjust['status'],
              'block releases',sum(x.get('recovery_actions',[]).count('released') for x in bb),'window releases',sum(x.get('recovery_actions',[]).count('released') for x in zb),flush=True)
        if cohort=='prospective':
            sr,sl=g.run(test,ref,vqc['duration_s'],{'permanent':a,'block':b,'window':z},seg,eligible)
            stress.extend([base|x for x in sr]);stresslocks.extend([base|x for x in sl]);print('stress',ev,len(sr),flush=True)
    return stats,locks,stress,stresslocks

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--lock',type=Path,required=True);a=ap.parse_args()
    assert not a.output.exists() and not a.lock.exists()
    old=ROOT/'results/v340-audit.json';lock=ROOT/'benchmarks/background-v340-lock.json'
    assert digest(old)=='ea009536889d030aad156fc3cd7611201e40166fb8cae1a4dd2e7847cc45a3ff'
    assert digest(lock)=='586626882d90bd4564598b01d2581abacfbbf193e374157e31cadd1072b86069'
    prior=json.loads(old.read_text())['risk'];assert prior['risk_budget']==.01 and prior['min_recall']==.1
    prev=json.loads(lock.read_text());ds=[];dl=[]
    for version,name in [('330','way_development'),('340','way_prospective')]:
        s,l,_,_=audit(version,'development',{x['run']:x for x in prev[name]});ds.extend(s);dl.extend(l)
    ps,pl,stress,sl=audit('350','prospective',{})
    a.lock.write_text(json.dumps({'development':dl,'prospective':pl,'stress':sl},indent=2,allow_nan=False)+'\n')
    inputs=('docs/v350-protocol.md','docs/v350-selection.json','docs/v350-stress-implementation.md','neuroimplant/window_recovery.py','neuroimplant/force_adjustment.py','neuroimplant/gain_stress.py','examples/v350_audit.py')
    out={'risk':prior|{'status':'unchanged_prior_policy_no_certificate','new_commands':0},
         'prior_result_sha256':digest(old),'prior_lock_sha256':digest(lock),'locked_hyser_rows':sum(len(x['rows']) for x in prev['hyser']),
         'development':ds,'prospective':ps,'stress':stress,'lock_sha256':digest(a.lock),
         'availability_sha256':digest(ROOT/'results/v350-availability.json'),'seal':{k:digest(ROOT/k) for k in inputs}}
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
