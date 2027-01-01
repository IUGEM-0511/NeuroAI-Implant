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
PLAN=ROOT/'docs/v360-selection.json'
SCENARIOS=('sham_transient','sham_persistent','up_transient','up_persistent','down_persistent',
           'gradual_persistent','line_transient','broadband_transient','flat_transient')

def rooted(run,version):
    root=ROOT/f'data/nm000979-v{version}'
    es={a['path']:a for a in json.loads((root/'manifest-source.json').read_text())}
    assert digest(root/'manifest-source.json')==json.loads(PLAN.read_text())['manifest_sha256']
    paths=[run+s for s in ('_channels.tsv','_eeg.bdf','_eeg.json','_events.json','_events.tsv')]
    if not all(verify(root/'raw'/p,es[p]) for p in paths):raise ValueError('source verification failed: '+run)
    return root
def read(run,version):
    root=rooted(run,version)
    rows,qc=w.read_record(root,run)
    P=lambda s:root/'raw'/(run+s)
    names=[a['name'] for a in m.table(P('_channels.tsv'))]
    raw=w.read_bdf(P('_eeg.bdf'),names,w.EMG)
    x=np.stack([raw[k] for k in w.EMG],1)
    waves=np.stack([x[a['sample']:a['sample']+w.STEP] for a in rows])
    sd,ratio,fault=f.waveform(waves)
    assert np.array_equal(sd,np.stack([a['emg'] for a in rows]))
    return rows,qc,waves,sd,ratio,fault

def calculate(sd,ratio,fault,idx,seg,eligible,ref,threshold):
    a,b,ab,bb=r.paired_stream({'full':sd},idx,seg,eligible,ref['refs'],ref['qualified'],w.STEP,w.FS)
    modes={k:f.stream(sd,ratio,fault,idx,seg,eligible,ref['refs'],ref['qualified'],threshold,b,k) for k in f.MODES}
    assert all(x['ordinary_units']==y['ordinary_units'] and x['alert']==y['alert'] for x,y in zip(b,modes['slow'][0]))
    return a,b,ab,bb,modes

def union_events(slow,blocks,rows,events,idx):
    """Union of end-of-window state changes; current hard fault acts on current decision."""
    updates={b['end']+w.STEP:b['after'][0] for b in blocks if 'after' in b}
    s=False;fast=False;out=[]
    for i,t in enumerate(idx):
        assert slow[i]['alert'][0]==s and rows[i]['fast_before'][0]==fast
        before=s or fast;s=updates.get(int(t+w.STEP),s);fast=rows[i]['fast_after'][0]
        after=s or fast
        if before!=after:out.append({'sample':int(t+w.STEP),'kind':'isolate' if after else 'release'})
    return out

def metrics(rows,slow,blocks,events,idx,mask,eligible,on,off,other,activity):
    e=union_events(slow,blocks,rows,events,idx)
    first=np.flatnonzero(mask)[0]
    prealert=bool(slow[first]['alert'][0] or rows[first]['fast_before'][0])
    old=[x['sample'] for x in e if x['kind']=='isolate' and on<x['sample']<=off]
    premature=[x for x in e if x['kind']=='release' and on<x['sample']<=off]
    post=idx>=off;after=[x['sample'] for x in e if x['kind']=='release' and x['sample']>off]
    post_ix=np.flatnonzero(post)
    atoff=(bool(slow[post_ix[0]]['alert'][0] or rows[post_ix[0]]['fast_before'][0]) if len(post_ix) else None)
    alert=np.asarray([x['alert'][0] for x in rows]);ordinary=np.asarray([x['local'] for x in rows]);agg=ordinary|other
    def counts(a):
        return {'windows':int(a.sum()),'protected':int((a&alert).sum()),'target_ordinary':int((a&ordinary).sum()),
                'aggregate_ordinary':int((a&agg).sum()),'rest':int((a&eligible).sum()),'rest_target_ordinary':int((a&eligible&ordinary).sum()),
                'rest_aggregate_ordinary':int((a&eligible&agg).sum()),'activity':int((a&activity).sum()),
                'activity_aggregate_ordinary':int((a&activity&agg).sum())}
    det=not prealert and bool(old)
    return {'prealert':prealert,'incident_detected':det,'latency_s':(old[0]-on)/w.FS if det else None,
            'premature_releases':len(premature),'alert_at_offset':atoff,'postoffset_recovered':bool(atoff and after),
            'recovery_delay_s':(after[0]-off)/w.FS if atoff and after else None,'events':e,
            'affected':counts(mask),'postoffset':counts(post),'pre':counts(idx<on)},{
            'alert':np.flatnonzero(alert).tolist(),'ordinary':np.flatnonzero(ordinary).tolist(),
            'aggregate':np.flatnonzero(agg).tolist(),'fast_events':events,'union_events':e}

def stress(run,waves,idx,seg,eligible,ref,line,clean,duration,activity):
    stats=[];locks=[]
    for j in [i for i,q in enumerate(ref['qualified']) if q][:2]:
        rr={'refs':[ref['refs'][j]],'qualified':[True]};lim=line[j:j+1]
        other={k:np.array([any(u!=j for u in x['ordinary_units']) for x in clean[k][0]]) for k in f.MODES}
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
                    assert all((j in y['ordinary_units'])==x['local'] and y['alert'][j]==x['alert'][0] and y['fast_after'][j]==x['fast_after'][0] for x,y in zip(xs,clean[k][0])),(run,j,k)
                res[k],lock[k]=metrics(xs,b,bb,es,idx,mask,eligible,on,off,other[k],activity)
            stats.append(base|{'status':'analyzed','onset_sample':on,'offset_sample':off,'models':res})
            locks.append(base|{'affected':np.flatnonzero(mask).tolist(),'models':lock})
    return stats,locks

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--lock',type=Path,required=True);a=ap.parse_args()
    assert not a.output.exists() and not a.lock.exists()
    plan=json.loads(PLAN.read_text());old=ROOT/'results/v350-audit.json';prior=ROOT/'benchmarks/background-v350-lock.json'
    assert digest(old)=='846d8ef9580c316ea15653541b4d9b2d4d7ef4bc62858d4ad6cd8e9e8cd78610'
    assert digest(prior)=='9ad7719c38584a5901393c8199af68b22ec4fbfd56fdef9862b56db4f2398b85'
    risk=json.loads(old.read_text())['risk'];previous={z['run']:z for z in json.loads(prior.read_text())['prospective']}
    av=json.loads((ROOT/'results/v360-availability.json').read_text());assert set(av)==set(plan['paths'])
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
                test,vqc,waves,sd,ratio,fault=read(run,'350' if cohort=='development' else '360')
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
            for i,row in enumerate(rows):
                row['quality']={k:{t:v for t,v in modes[k][0][i].items() if t!='sample'} for k in f.MODES}
                for k in f.MODES:assert set(row['quality'][k]['ordinary_units'])<=set(row['dynamic_ordinary_units'])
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
    inputs=('docs/v360-protocol.md','docs/v360-selection.json','neuroimplant/fast_quarantine.py','examples/v360_audit.py')
    a.output.write_text(json.dumps({'risk':risk|{'status':'unchanged_prior_policy_no_certificate','new_commands':0},
        'prior_result_sha256':digest(old),'prior_lock_sha256':digest(prior),'records':stats,'stress':ss,'lock_sha256':digest(a.lock),
        'availability_sha256':digest(ROOT/'results/v360-availability.json'),'seal':{k:digest(ROOT/k) for k in inputs}},indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
