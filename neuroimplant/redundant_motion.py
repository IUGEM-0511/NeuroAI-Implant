"""Redundant same-optical-stream label evidence and prefit coverage, offline only."""
import argparse,gzip,json,re
from pathlib import Path
import numpy as np
from . import motion_alignment as m,onset_quality as o,risk as r,intent_evidence as ie,temporal as t
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
GROUPS=(('palm','index','middle'),('thumb','ring','pinky'))
THRESHOLDS=((20,80),(30,100),(40,120))

def select(src,n=6):
    out=[];seen=set()
    for a in sorted((q for q in src if q['path'].endswith('_ieeg.eeg')),key=lambda q:(q['size'],q['path'])):
        s=a['path'].split('/')[0]
        if s in seen:continue
        seen.add(s);out.append(a['path'][:-len('_ieeg.eeg')])
        if len(out)==n:break
    if len(out)!=n:raise ValueError('missing distinct subjects')
    return out

def group_bins(times,xyz,start_ms,end_ms):
    """Robust translation from at least two internally consistent joints at each pair."""
    times=np.asarray(times,float);xyz=np.asarray(xyz,float);dt=np.diff(times)
    vel=np.diff(xyz,axis=0)/dt[:,None,None]
    centers=np.full((len(dt),3),np.nan)
    finite=np.isfinite(vel).all(axis=2)
    use=np.flatnonzero(finite.sum(1)>=2)
    for k in use:
        v=vel[k,finite[k]];med=np.median(v,axis=0);lim=max(25.,.5*np.linalg.norm(med))
        if (np.linalg.norm(v-med,axis=1)<=lim).sum()>=2:centers[k]=med
    speed=np.linalg.norm(centers,axis=1);mid=(times[:-1]+times[1:])*.5*1000
    n=(end_ms-start_ms)//50;idx=np.floor((mid-start_ms)/50).astype(int);z=np.full(n,np.nan)
    mask=(dt>0)&(dt<=.1)&np.isfinite(speed)&(times[:-1]*1000>=start_ms)&(times[1:]*1000<end_ms)&(idx>=0)&(idx<n)
    for i in range(n):
        a=speed[mask&(idx==i)]
        if len(a)>=2:z[i]=np.median(a)
    return z

def detector(q,n):
    ds=[m.detect_speed(q,a,b) for a,b in THRESHOLDS];rows,groups,_=o.consensus_slots(n,ds)
    return ds,rows,groups

def union_interval(*intervals):
    if any(x is None for x in intervals):return None
    lo=min(x[0] for x in intervals);hi=max(x[1] for x in intervals)
    return (lo,hi) if hi-lo<=150 else None

def merge(palm,ar,br,pds):
    assert [v['deadline'] for v in palm]==[v['deadline'] for v in ar]==[v['deadline'] for v in br]
    po=np.concatenate([d[0] for d in pds]);ps=np.stack([d[1] for d in pds])
    out=[];used=set();stats={'recovered':0,'demoted':0,'recovered_targets':0,'demoted_targets':0,'baseline_joint_target_agreement':0}
    for p,a,b in zip(palm,ar,br):
        deadline=p['deadline'];c=p['category'];joint=a['category']==b['category'] and a['category']!=o.UNKNOWN;target=None
        prior=ps[:,(deadline-200)//50:deadline//50];up=po[(po>=deadline)&(po<deadline+350)]
        if c!=o.UNKNOWN:
            if joint and a['category']!=c:c=o.UNKNOWN
            elif c==r.LEFT:
                target=p['interval']
                if joint and a['category']==r.LEFT:
                    target=union_interval(target,a['interval'],b['interval'])
                    if target is None:c=o.UNKNOWN
                    else:stats['baseline_joint_target_agreement']+=1
        elif joint:
            jc=a['category']
            if jc==r.LEFT:
                u=union_interval(a['interval'],b['interval'])
                if u is not None and u[0]>=deadline+150 and u[1]<=deadline+350 and not (prior==1).any() and np.all((up>=u[0])&(up<u[1])):
                    c=jc;target=u
            elif jc in (r.REST,r.OTHER) and not len(up):
                contradiction=1 if jc==r.REST else 0
                if not (prior==contradiction).any():c=jc
        if c!=r.LEFT:target=None
        else:
            if target is None or target in used:raise ValueError('target interval invalid/duplicate')
            used.add(target)
        if c!=o.UNKNOWN and p['category']==o.UNKNOWN:
            stats['recovered']+=1;stats['recovered_targets']+=c==r.LEFT
        if c==o.UNKNOWN and p['category']!=o.UNKNOWN:
            stats['demoted']+=1;stats['demoted_targets']+=p['category']==r.LEFT
        out.append({'deadline':deadline,'category':int(c),'interval':target})
    return out,stats

def eval_decode(raw,neural,scale,parts,method,alpha=.05/(6*2*6)):
    # 200ms fixed causal spectral features, independent tune/audit/test all retained.
    y=np.array([v['category'] for p in parts for v in p[method]])
    edges=np.r_[0,np.cumsum([len(p[method]) for p in parts])]
    ids=[np.arange(a,b) for a,b in zip(edges,edges[1:])]
    features=[]
    for p in parts:
        for v in p[method]:
            deadline=(v['deadline']+p['start_ms'])*1024//1000
            features.append(m.spectral(raw[deadline-205:deadline,neural]*scale,1024))
    features=np.array(features);fit=np.r_[ids[0],ids[1]];fit=fit[y[fit]!=o.UNKNOWN]
    mdl=ie.model(features[fit],(y[fit]==r.LEFT).astype(int));score=t.predict(mdl,features,(1,0))[:,0]
    res=ie.risk_eval(y,{'fixed200':score},ids[2],ids[3],ids[4],list(o.CLASSES),alpha)['fixed200']
    return res|{'label_proxy_only':True,'fit_known_slots':len(fit)}

def study(root,pre,report,alpha=.05/(6*2*6)):
    P=lambda s:root/'raw'/(pre+s)
    subject,ses=pre.split('/')[:2];run=int(pre.split('run-')[-1])
    rep=next(q for q in report['runs'] if q['sub']==subject and q['ses']==ses and q['run']==run)
    hdr=P('_ieeg.vhdr').read_text();ch=m.table(P('_channels.tsv'))
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',hdr,re.M)
    if [a[1] for a in h]!=[q['name'] for q in ch] or len(h)!=rep['n_channels'] or 'MULTIPLEXED' not in hdr or 'IEEE_FLOAT_32' not in hdr or abs(float(re.search(r'SamplingInterval=([\d.]+)',hdr)[1])-1e6/1024)>=.001:raise ValueError('header mismatch')
    raw=np.memmap(P('_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,len(ch))
    if len(raw)!=rep['n_samples']:raise ValueError('sample count mismatch')
    neural=[i for i,q in enumerate(ch) if q['type']=='SEEG' and q['status']=='good']
    if not len(neural) or not np.isfinite(raw[:,neural]).all():raise ValueError('neural channel invalid')
    rows=m.table(P('_events.tsv'));error=[abs(float(v['onset'])-int(v['sample'])/1024)*1000 for v in rows if v['sample']!='n/a']
    start=float(next(a['onset'] for a in rows if a['trial_type']=='experiment_started'));end=float(next(a['onset'] for a in rows if a['trial_type']=='experiment_finished'))
    meta=json.loads(P('_recording-leapmotion_physio.json').read_text())
    with gzip.open(P('_recording-leapmotion_physio.tsv.gz'),'rt') as f:data=np.genfromtxt(f,delimiter='\t',missing_values='n/a',filling_values=np.nan)
    names=meta['Columns'];times=data[:,names.index('time')];pos={g:data[:,[names.index(g+'_'+k) for k in 'xyz']] for g in set(sum(GROUPS,()))}
    dt=np.diff(times);duration=len(raw)/1024
    alignment={'markers':len(rows),'max_marker_sample_error_ms':max(error),'effective_rate':rep['effective_srate'],'rate_relative_error':abs(rep['effective_srate']/1024-1),
        'source_n_gaps':rep['n_gaps'],'trajectory_samples':len(times),'trajectory_median_spacing_ms':float(np.median(dt)*1000),'trajectory_max_spacing_ms':float(dt.max()*1000),
        'trajectory_gaps_gt100ms':int((dt>.1).sum()),'trajectory_time_strict':bool((dt>0).all()),'trajectory_samples_outside_neural':int(((times<0)|(times>=duration)).sum()),
        'starttime_diff_ms':abs(float(meta['StartTime'])-times[0])*1000,'task_duration_s':end-start}
    ok=max(error)<=2 and rep['n_gaps']==0 and alignment['rate_relative_error']<=.001 and alignment['trajectory_time_strict'] and alignment['starttime_diff_ms']<=.001 and 0<=start<end<=duration
    info={'subject':subject,'run':pre,'neural_channels':len(neural),'duration_s':duration,'alignment':alignment,'alignment_gate':bool(ok),'parts':[],'method_results':{}}
    if not ok:return info,{'run':pre,'parts':[]}
    start_ms=int(np.ceil(max(start,0)*20))*50;end_ms=int(np.floor(min(end,duration)*20))*50
    boundaries=[start_ms+int(np.floor((end_ms-start_ms)*f/50))*50 for f in (0,.4,.55,.7,.85,1)]
    lock=[]
    for a,b in zip(boundaries,boundaries[1:]):
        q=m.speed_bins(times,pos['palm'],a,b)
        gq=[group_bins(times,np.stack([pos[g] for g in group],axis=1),a,b) for group in GROUPS]
        pd,p,pg=detector(q,b-a)
        _,aa,ag=detector(gq[0],b-a);_,bb,bg=detector(gq[1],b-a)
        merged,stats=merge(p,aa,bb,pd)
        info['parts'].append({'start_ms':a,'end_ms':b,'speed_bins':len(q),'finite_speed_bins':[int(np.isfinite(z).sum()) for z in (q,*gq)],
            'consensus_onsets':[len(pg),len(ag),len(bg)],'palm':{'counts':o.tally(p)},'merged':{'counts':o.tally(merged)},'groupA':o.tally(aa),'groupB':o.tally(bb),'changes':stats})
        lock.append({'start_ms':a,'end_ms':b,'palm':p,'palm_intervals':pg,'A':aa,'A_intervals':ag,'B':bb,'B_intervals':bg,'merged':merged})
    for method in ('palm','merged'):
        gate=o.coverage_gate([p[method] for p in info['parts']])
        info['method_results'][method]={'coverage_gate':gate,'decode':None}
        if gate['passed']:
            scale=np.array([float(h[i][2]) for i in neural])
            info['method_results'][method]['decode']=eval_decode(raw,neural,scale,lock,method,alpha)
    return info,{'run':pre,'parts':lock}

def run(root,manifest,prior_lock):
    entries=json.loads(manifest.read_text());pres=select(entries)
    names=['README.md','LICENSE','dataset_description.json','code/conversion_report.json','task-bubbles_events.json']+[a['path'] for a in entries if any(a['path'].startswith(p) for p in pres)]
    assets=m.verified(root,manifest,names);report=json.loads((root/'raw/code/conversion_report.json').read_text())
    prior=json.loads(prior_lock.read_text());results=[];locks=[]
    for i,pre in enumerate(pres):
        info,l=study(root,pre,report);info['cohort']='reused' if i<2 else 'new'
        if i<2:
            p=next(q for q in prior if q['run']==pre);assert len(p['parts'])==len(l['parts'])
            for a,b in zip(p['parts'],l['parts']):
                assert a['rows']==json.loads(json.dumps(b['palm'])) and a['intervals']==json.loads(json.dumps(b['palm_intervals']))
            info['v200_baseline_lock_identical']=True
        results.append(info);locks.append(l)
    return {'dataset':'nm000479','version':'v1.0.13','license':'CC-BY-4.0','source_manifest_sha256':digest(manifest),'source_prior_lock_sha256':digest(prior_lock),
            'manual_onset_truth':False,'independent_sensor_modalities':False,'risk_alpha':.05/(6*2*6),'assets':assets,'runs':results},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--prior-lock',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    q,l=run(a.root,a.root/'manifest-source.json',a.prior_lock);a.lock.write_text(json.dumps(l,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v210-protocol.md']}
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'result':q},indent=2)+'\n')
if __name__=='__main__':main()
