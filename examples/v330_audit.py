"""Execute pinned retrospective comparator replay and prospective WAY audit."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,json
import numpy as np
from neuroimplant import local_reference as l, way_physiology as w, background_sufficiency as p, motion_alignment as m
from neuroimplant.falcon_reference import digest
from v310_fetch import verify
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--lock',type=Path,required=True);a=ap.parse_args()
    assert not a.output.exists() and not a.lock.exists()
    old=ROOT/'results/v320-segmented.json';lock=ROOT/'benchmarks/background-v320-lock.json'
    assert digest(old)=='8967ea491edaf5924669bbae6446ede7dc6f7290733c2bbfadfbee33ffdc4b26'
    assert digest(lock)=='7c3ac18ef1a4c1ac6eb49cbb65aeb865af76b317df195db5026a8ea30bedf71a'
    prior=json.loads(old.read_text())['risk'];assert prior['risk_budget']==.01 and prior['min_recall']==.1
    hroot=ROOT/'data/nm000108-v300';av=json.loads((ROOT/'results/v320-availability.json').read_text())
    for v in av.values():m.verified(hroot,hroot/'manifest-source.json',v['paths'])
    oldrows=json.loads(lock.read_text());data={};fit={};result=[];locks=[]
    for r in oldrows:
        run=r['run'];data[run]=p.read_record(hroot,run)
        if run.endswith('-random'):
            fit[run]=p.fit_local(data[run]);fit[run]['session2']='/ses-2/' in run
    for r in oldrows:
        run=r['run'];mvc=run.endswith('-mvc');rand=run.rsplit('-',1)[0]+'-random'
        source=fit.get(rand.replace('/ses-2/','/ses-1/').replace('_ses-2_','_ses-1_')) if '/ses-2/' in run and not mvc else None
        rows,blocks,q=l.hyser_record(data[run],fit.get(rand),source,mvc,r['rows'],r['blocks'])
        base={k:r[k] for k in ('run','cohort','task','subject','session')}
        result.append(base|{'status':'analyzed','qualified':q,'windows':len(rows),'prior_rows_exact':len(rows)})
        locks.append(base|{'rows':rows,'blocks':blocks});print('hyser',run,q,len(rows),flush=True)
    way=ROOT/'data/nm000979-v330';plan=json.loads((ROOT/'docs/v330-selection.json').read_text())
    assert digest(way/'manifest-source.json')==plan['manifest_sha256']
    es={e['path']:e for e in json.loads((way/'manifest-source.json').read_text())}
    available=json.loads((ROOT/'results/v330-availability.json').read_text())
    assert all(verify(way/'raw'/k,es[k])==v for k,v in available.items()) and set(available)==set(plan['paths'])
    wr=[];wl=[]
    for cal,ev in zip(plan['calibration'],plan['prospective']):
        base={'subject':ev.split('/')[0],'calibration':cal,'run':ev}
        req=[x for x in plan['paths'] if x.startswith(cal+'_') or x.startswith(ev+'_')]
        if not all(available[x] for x in req):
            wr.append(base|{'status':'unavailable','missing':[x for x in req if not available[x]]});continue
        try:
            train,tqc=w.read_record(way,cal);test,vqc=w.read_record(way,ev)
            ref=w.fit(train,tqc['duration_s'])
            rows,blocks,stat=w.evaluate(test,ref)
            wr.append(base|{'calibration_qc':tqc,'evaluation_qc':vqc,'windows':len(test)}|stat)
            wl.append(base|{'rows':rows,'blocks':blocks})
            print('way',base['subject'],tqc,vqc,stat['status'],stat.get('qualified'),len(rows),flush=True)
        except (ValueError,AssertionError,KeyError,OSError,IndexError) as e:
            wr.append(base|{'status':'structural_failure','detail':str(e)})
            print('way failure',base['subject'],type(e).__name__,str(e),flush=True)
    a.lock.write_text(json.dumps({'hyser':locks,'way':wl},indent=2,allow_nan=False)+'\n')
    out={'risk':prior|{'status':'unchanged_prior_policy_no_certificate','new_commands':0},'prior_result_sha256':digest(old),'prior_lock_sha256':digest(lock),
         'hyser':result,'way':wr,'availability_sha256':digest(ROOT/'results/v330-availability.json'),
         'lock_sha256':digest(a.lock),'seal':{k:digest(ROOT/k) for k in ('docs/v330-protocol.md','docs/v330-selection.json','neuroimplant/local_reference.py','neuroimplant/way_physiology.py','examples/v330_audit.py')}}
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
