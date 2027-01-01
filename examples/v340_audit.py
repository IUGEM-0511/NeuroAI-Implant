"""Reversible local alerts and independent loaded-hold audit on sealed cohorts."""
from pathlib import Path
import argparse,json
import numpy as np
from neuroimplant import local_reference as l, reference_recovery as r, loaded_hold as h, way_physiology as w
from neuroimplant import background_sufficiency as p, segmented_evidence as s, motion_alignment as m
from neuroimplant.falcon_reference import digest
from v310_fetch import verify
ROOT=Path(__file__).resolve().parents[1]

def combine(old,new,extra=None):
    assert len(old)==len(new)
    out=[]
    for i,(a,b) in enumerate(zip(old,new)):
        assert a['sample']==b['sample'] and a['fixed_units']==b['fixed_units'] and (not a['local'] or b['local'])
        z=a|{'dynamic':b['local'],'dynamic_ordinary_units':b['ordinary_units'],'dynamic_provisional_only':b['provisional_only'],
             'dynamic_alert':b['alert'],'recovery_counts':b['recovery_counts']}
        if extra is not None:z|=extra[i]
        out.append(z)
    return out

def hyser(old,prior):
    root=ROOT/'data/nm000108-v300';av=json.loads((ROOT/'results/v320-availability.json').read_text())
    for a in av.values():m.verified(root,root/'manifest-source.json',a['paths'])
    data={};fit={};locks=[];stats=[]
    old320={v['run']:v for v in prior}
    for record in old:
        run=record['run'];data[run]=p.read_record(root,run)
        if run.endswith('-random'):
            fit[run]=p.fit_local(data[run]);fit[run]['session2']='/ses-2/' in run
    for record in old:
        run=record['run'];is_mvc=run.endswith('-mvc');rand=run.rsplit('-',1)[0]+'-random'
        local=fit.get(rand)
        source=fit.get(rand.replace('/ses-2/','/ses-1/').replace('_ses-2_','_ses-1_')) if '/ses-2/' in run and not is_mvc else None
        replay,replay_blocks,q=l.hyser_record(data[run],local,source,is_mvc,old320[run]['rows'],old320[run]['blocks'])
        assert replay==record['rows'] and replay_blocks==record['blocks'],run
        if local and s.valid_anchor(local['fixed']):refs,q=l.scalar_refs(local['fixed'],local['first'],local['second'],local['common_counts'])
        else:refs,q=[None]*4,[False]*4
        d=data[run];ev=np.ones(len(d['index']),bool) if is_mvc else d['index']>=.4*d['n']
        idx=d['index'][ev];seg=np.r_[0,np.cumsum(np.diff(idx)!=1024)] if len(idx) else np.array([],int)
        a,z,b,c=r.paired_stream({k:g[ev] for k,g in d['features'].items()},idx,seg,(d['force'][ev]=='quiet')&d['stable'][ev],refs,q,1024,2048)
        assert b==replay_blocks and a==[{k:v for k,v in x.items() if k not in ('force','v320')} for x in replay]
        base={k:record[k] for k in ('run','cohort','task','subject','session')}
        locks.append(base|{'rows':combine(replay,z),'permanent_blocks':b,'dynamic_blocks':c})
        stats.append(base|{'status':'analyzed','qualified':q,'prior_rows_exact':len(z),'prior_blocks_exact':len(b)})
        print('hyser',run,'windows',len(z),'releases',sum(b['recovery_actions'].count('released') for b in c if 'recovery_actions' in b),flush=True)
    return stats,locks

def way(version,cohort,old):
    root=ROOT/f'data/nm000979-v{version}';plan=json.loads((ROOT/f'docs/v{version}-selection.json').read_text())
    assert digest(root/'manifest-source.json')==plan['manifest_sha256']
    es={e['path']:e for e in json.loads((root/'manifest-source.json').read_text())}
    available=json.loads((ROOT/f'results/v{version}-availability.json').read_text())
    assert all(verify(root/'raw'/k,es[k])==v for k,v in available.items()) and set(available)==set(plan['paths'])
    wr=[];wl=[]
    for cal,ev in zip(plan['calibration'],plan['prospective']):
        base={'subject':ev.split('/')[0],'calibration':cal,'run':ev,'cohort':cohort}
        req=[x for x in plan['paths'] if x.startswith(cal+'_') or x.startswith(ev+'_')]
        if not all(available[x] for x in req):
            wr.append(base|{'status':'unavailable','missing':[x for x in req if not available[x]]});continue
        try:
            train,tqc=w.read_record(root,cal);test,vqc=w.read_record(root,ev)
            ref=w.fit(train,tqc['duration_s'])
            replay,replay_blocks,stat=w.evaluate(test,ref)
        except (ValueError,AssertionError,KeyError,OSError,IndexError) as e:
            if cohort=='development':raise
            wr.append(base|{'status':'structural_failure','detail':str(e)});print('way failure',base['subject'],type(e).__name__,str(e),flush=True);continue
        if cohort=='development':
            record=old[ev]
            assert replay==record['rows'] and replay_blocks==record['blocks'],ev
        hold=h.fit(train,ref,tqc['duration_s'])
        hold_rows=h.evaluate(test,ref,hold)
        if ref is None:
            wr.append(base|{'calibration_qc':tqc,'evaluation_qc':vqc,'windows':len(test),'hold_calibration':hold}|stat)
            # Retain all unknown held-out windows and trial/phase membership even without classifier.
            wl.append(base|{'rows':[{'sample':x['sample'],'trial':x['trial'],'phase':x['phase'],'stratum':'unavailable_reference',
                'fixed':False,'global':False,'local':False,'dynamic':False,'provisional_only':False,'dynamic_provisional_only':False,
                'alert':[False]*5,'dynamic_alert':[False]*5,'qualified':[False]*5,'recovery_counts':[0]*5}|y for x,y in zip(test,hold_rows)],
                'permanent_blocks':[],'dynamic_blocks':[]})
            continue
        seg=np.cumsum([i==0 or x['trial']!=test[i-1]['trial'] for i,x in enumerate(test)])-1
        a,z,b,c=r.paired_stream({'full':np.asarray([x['emg'] for x in test]).reshape(-1,5,5)},[x['sample'] for x in test],
                                seg,[x['stratum']=='rest_quiet' for x in replay],ref['refs'],ref['qualified'],w.STEP,w.FS)
        assert b==replay_blocks and a==[{k:v for k,v in x.items() if k not in ('trial','phase','stratum','force_quiet','motion_quiet','force_active','motion_active')} for x in replay]
        wl.append(base|{'rows':combine(replay,z,hold_rows),'permanent_blocks':b,'dynamic_blocks':c})
        wr.append(base|{'calibration_qc':tqc,'evaluation_qc':vqc,'windows':len(test),'hold_calibration':hold,'prior_rows_exact':len(replay) if cohort=='development' else 0,
                        'prior_blocks_exact':len(b) if cohort=='development' else 0}|stat)
        print('way',cohort,base['subject'],tqc,vqc,stat.get('qualified'),hold['status'],'windows',len(z),'loaded',sum(x['loaded_hold'] for x in hold_rows),'release',sum(b['recovery_actions'].count('released') for b in c if 'recovery_actions' in b),flush=True)
    return wr,wl

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--lock',type=Path,required=True);args=ap.parse_args()
    assert not args.output.exists() and not args.lock.exists()
    old=ROOT/'results/v330-audit.json';lock=ROOT/'benchmarks/background-v330-lock.json';prior=ROOT/'benchmarks/background-v320-lock.json'
    assert digest(old)=='10728a1ec17fb2565d8c4c84aaa531c249ce30f92a8d286cb723a8e1a346cd22'
    assert digest(lock)=='3a1ff757df8f2ece8cde8411156090befe6708225d613a4bdbe2b8d1c0b46a0f'
    assert digest(prior)=='7c3ac18ef1a4c1ac6eb49cbb65aeb865af76b317df195db5026a8ea30bedf71a'
    risk=json.loads(old.read_text())['risk'];assert risk['risk_budget']==.01 and risk['min_recall']==.1
    prev=json.loads(lock.read_text())
    hs,hl=hyser(prev['hyser'],json.loads(prior.read_text()))
    ds,dl=way('330','development',{a['run']:a for a in prev['way']})
    ps,pl=way('340','prospective',{})
    args.lock.write_text(json.dumps({'hyser':hl,'way_development':dl,'way_prospective':pl},indent=2,allow_nan=False)+'\n')
    inputs=('docs/v340-protocol.md','docs/v340-selection.json','docs/v340-secondary-hold.md','neuroimplant/reference_recovery.py','neuroimplant/loaded_hold.py','examples/v340_audit.py')
    out={'risk':risk|{'status':'unchanged_prior_policy_no_certificate','new_commands':0},
         'prior_result_sha256':digest(old),'prior_lock_sha256':digest(lock),'lock_sha256':digest(args.lock),
         'hyser':hs,'way_development':ds,'way_prospective':ps,'availability_sha256':digest(ROOT/'results/v340-availability.json'),
         'seal':{k:digest(ROOT/k) for k in inputs}}
    args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
