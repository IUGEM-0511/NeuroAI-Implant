"""Independent external timing/coverage audits. No cue/kinematic features to decoder."""
import argparse,csv,gzip,json,re
from pathlib import Path
import numpy as np
from . import onset_quality as oq, intent_evidence as ie, temporal as t, risk as r
from .falcon_reference import digest
from .risk_prepare import verify_asset
ROOT=Path(__file__).resolve().parents[1]
def verified(root,manifest,paths):
    entries={a['path']:a for a in json.loads(manifest.read_text())}
    out=[]
    for f in sorted(set(paths)):
        a=entries[f];p=root/'raw'/f;verify_asset(p,a);out.append(a|{'local_sha256':digest(p)})
    return out
def table(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def ttl_audit(root,manifest):
    pre='sub-01/ieeg/sub-01_task-handmotor_run-01'
    names=['README.md','LICENSE','dataset_description.json',*[pre+x for x in ('_ieeg.eeg','_ieeg.vhdr','_ieeg.json','_channels.tsv','_events.tsv','_events.json','_ieeg.vmrk')]]
    for a in json.loads(manifest.read_text()):
        if '/beh/' in a['path'] and ('hocnostim' in a['path'] or 'indexnostim' in a['path']):names.append(a['path'])
    assets=verified(root,manifest,names)
    raw=np.memmap(root/'raw'/(pre+'_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,2)
    assert len(raw)==5729000
    ch=table(root/'raw'/(pre+'_channels.tsv'))
    assert [a['name'] for a in ch]==['ECoG','TTL']
    rows=[a for a in table(root/'raw'/(pre+'_events.tsv')) if a['trial_type']=='ttl_window']
    assert len(rows)==36 and all(abs(float(q['onset'])*1000-int(q['sample']))<.001 for q in rows)
    result=[]
    for threshold in (.4,.5,.6):
        high=raw[:,1]>threshold;edges=np.flatnonzero(high[1:]!=high[:-1])+1
        a=np.array([min(abs(edges-int(q['sample']))) for q in rows]);b=np.array([min(abs(edges-int(q['end_sample']))) for q in rows])
        result.append({'threshold_V':threshold,'edges':len(edges),'start_le_2ms':int((a<=2).sum()),'end_le_2ms':int((b<=2).sum()),
            'start_error_ms_max':int(a.max()),'end_error_ms_max':int(b.max()),'end_error_ms_median':float(np.median(b))})
    gloves=[]
    for f in names:
        if '/beh/' not in f or not f.endswith('.tsv'):continue
        rec=table(root/'raw'/f);times=np.array([float(q['elapsed_time_s']) for q in rec]);dt=np.diff(times)
        gloves.append({'path':f,'samples':len(times),'duration_s':float(times[-1]-times[0]),'strictly_increasing':bool((dt>0).all()),'median_dt_ms':float(np.median(dt)*1000)})
    z=raw[:,0];lim=(z==z.min())|(z==z.max())
    return {'dataset':'nm000531','version':'v1.0.15','license':'CC-BY-4.0','samples':len(raw),'ttl_windows':len(rows),'ttl_edge_sensitivity':result,
      'glove_tables':gloves,'ecog_extrema_fraction':float(lim.mean()),'mapping_complete':False,'admitted_for_decoding':False,
      'reason':'37 glove windows and 36 TTL windows without documented full correspondence; no stimulation condition mapping. Force tables lack TTL. No motion alignment claimed.','assets':assets,'manifest_sha256':digest(manifest)}
def speed_bins(times,xyz,start_ms,end_ms):
    """Median of measured finite pair speeds, not resampled coordinates."""
    times=np.asarray(times,float);xyz=np.asarray(xyz,float)
    dt=np.diff(times);sp=np.linalg.norm(np.diff(xyz,axis=0),axis=1)/dt
    midpoint=(times[1:]+times[:-1])*.5*1000
    n=(end_ms-start_ms)//50;q=np.full(n,np.nan)
    ids=np.floor((midpoint-start_ms)/50).astype(int)
    # Both actual source observations must belong to this split, prohibit >100ms gaps.
    good=(dt>0)&(dt<=.1)&np.isfinite(sp)&(times[:-1]*1000>=start_ms)&(times[1:]*1000<end_ms)&(ids>=0)&(ids<n)
    for i in range(n):
        v=sp[good&(ids==i)]
        if len(v)>=2:q[i]=np.median(v)
    return q
def detect_speed(q,low,high):
    valid=np.isfinite(q);lo=valid&(q<=low);hi=valid&(q>=high)
    states=np.full(len(q),-1,int);on=[];armed=False;active=False;quiet=0;i=0
    while i<len(q):
        if not valid[i]:
            armed=False;active=False;quiet=0;i+=1;continue
        quiet=quiet+1 if lo[i] else 0
        if quiet==10:
            active=False;armed=True;states[i-9:i+1]=0
        if active:states[i]=1
        elif armed:
            if i+3<=len(q) and hi[i:i+3].all():
                on.append(i*50);active=True;armed=False;quiet=0;states[i:i+3]=1;i+=3;continue
            states[i]=0 if lo[i] else -1
        i+=1
    return np.asarray(on,int),states,lo
def run_selection(entries):
    ss=set();runs=[]
    for a in sorted((q for q in entries if q['path'].endswith('_ieeg.eeg')),key=lambda q:(q['size'],q['path'])):
        subject=a['path'].split('/')[0]
        if subject in ss:continue
        ss.add(subject);runs.append(a['path'][:-len('_ieeg.eeg')])
        if len(runs)==2:break
    if len(runs)!=2:raise ValueError('not enough distinct runs')
    return runs
def spectral(x,rate):
    x=np.asarray(x,float);z=x-x.mean(0);h=np.hanning(len(z));p=abs(np.fft.rfft(z*h[:,None],axis=0))**2/(h@h);hz=np.fft.rfftfreq(len(z),1/rate)
    return np.log1p(np.concatenate([np.mean(z*z,axis=0),np.mean(np.diff(x,axis=0)**2,axis=0),*[p[(hz>=a)&(hz<=b)].mean(0) for a,b in ((10,30),(40,70),(80,150))]]))
def one_run(root,pre,report):
    P=lambda name:root/'raw'/(pre+name)
    subject,ses=pre.split('/')[:2];run=int(pre.split('run-')[-1]);rep=next(p for p in report['runs'] if p['sub']==subject and p['ses']==ses and p['run']==run)
    hdr=P('_ieeg.vhdr').read_text();ch=table(P('_channels.tsv'))
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',hdr,re.M)
    assert [a[1] for a in h]==[q['name'] for q in ch] and len(h)==rep['n_channels']
    assert 'MULTIPLEXED' in hdr and 'IEEE_FLOAT_32' in hdr and abs(float(re.search(r'SamplingInterval=([\d.]+)',hdr)[1])-1e6/1024)<.001
    raw=np.memmap(P('_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,len(ch));assert len(raw)==rep['n_samples']
    neural=[i for i,q in enumerate(ch) if q['type']=='SEEG' and q['status']=='good']
    assert len(neural)>0 and np.isfinite(raw[:,neural]).all()
    rows=table(P('_events.tsv'));error=[abs(float(v['onset'])-int(v['sample'])/1024)*1000 for v in rows if v['sample']!='n/a']
    start=float(next(a['onset'] for a in rows if a['trial_type']=='experiment_started'));end=float(next(a['onset'] for a in rows if a['trial_type']=='experiment_finished'))
    meta=json.loads(P('_recording-leapmotion_physio.json').read_text())
    with gzip.open(P('_recording-leapmotion_physio.tsv.gz'),'rt') as f:data=np.genfromtxt(f,delimiter='\t',missing_values='n/a',filling_values=np.nan)
    times=data[:,meta['Columns'].index('time')];pos=data[:,[meta['Columns'].index('palm_'+a) for a in 'xyz']]
    dt=np.diff(times);finite=np.isfinite(pos).all(1);duration=len(raw)/1024
    alignment={'markers':len(rows),'max_marker_sample_error_ms':max(error),'nominal_rate':1024,'effective_rate':rep['effective_srate'],'rate_relative_error':abs(rep['effective_srate']/1024-1),
           'source_n_gaps':rep['n_gaps'],'trajectory_samples':len(times),'valid_xyz_samples':int(finite.sum()),'trajectory_median_spacing_ms':float(np.median(dt)*1000),
           'trajectory_max_spacing_ms':float(dt.max()*1000),'trajectory_gaps_gt100ms':int((dt>.1).sum()),'trajectory_time_strict':bool((dt>0).all()),
           'trajectory_samples_outside_neural':int(((times<0)|(times>=duration)).sum()),'starttime_diff_ms':abs(float(meta['StartTime'])-times[0])*1000,
           'task_duration_s':end-start,'clock_basis':'released LSL relative timestamps; not independent physical latency calibration'}
    aligned=max(error)<=2 and rep['n_gaps']==0 and alignment['rate_relative_error']<=.001 and alignment['trajectory_time_strict'] and alignment['starttime_diff_ms']<=.001 and 0<=start<end<=duration
    info={'subject':subject,'run':pre,'neural_channels':len(neural),'duration_s':duration,'alignment':alignment,'alignment_gate':bool(aligned),'parts':[],'decode':None}
    if not aligned:return info,{'run':pre,'parts':[]}
    start_ms=int(np.ceil(max(start,0)*20))*50;end_ms=int(np.floor(min(end,duration)*20))*50
    # Keep task time span; uncovered trajectory is explicitly unknown.
    boundaries=[start_ms+int(np.floor((end_ms-start_ms)*f/50))*50 for f in (0,.4,.55,.7,.85,1)]
    lockparts=[]
    for a,b in zip(boundaries,boundaries[1:]):
        q=speed_bins(times,pos,a,b);ds=[detect_speed(q,low,high) for low,high in ((20,80),(30,100),(40,120))]
        slots,groups,un=oq.consensus_slots(b-a,ds)
        info['parts'].append({'start_ms':a,'end_ms':b,'finite_speed_bins':int(np.isfinite(q).sum()),'speed_bins':len(q),
          'detector_onsets':[len(v[0]) for v in ds],'consensus_onsets':len(groups),'unmatched':un,
          'onset_uncertainty_median_ms':float(np.median([y-x for x,y in groups])) if groups else None,'counts':oq.tally(slots)})
        lockparts.append({'start_ms':a,'end_ms':b,'rows':slots,'intervals':groups})
    gate=oq.coverage_gate(info['parts']);info['coverage_gate']=gate
    if gate['passed']:
        y=np.array([v['category'] for p in lockparts for v in p['rows']]);edges=np.r_[0,np.cumsum([len(p['rows']) for p in lockparts])]
        ids=[np.arange(a,b) for a,b in zip(edges,edges[1:])];features=[];scale=np.array([float(h[i][2]) for i in neural])
        for p in lockparts:
            for v in p['rows']:
                d=(v['deadline']+p['start_ms'])*1024//1000
                features.append(spectral(raw[d-205:d,neural]*scale,1024))
        features=np.array(features);fit=np.r_[ids[0],ids[1]];fit=fit[y[fit]!=oq.UNKNOWN]
        mdl=ie.model(features[fit],(y[fit]==r.LEFT).astype(int));score=t.predict(mdl,features,(1,0))[:,0]
        info['decode']=ie.risk_eval(y,{'fixed200':score},ids[2],ids[3],ids[4],list(oq.CLASSES),.05/(2*6))['fixed200']
        info['decode']['label_conservative_not_true_risk']=True
    return info,{'run':pre,'parts':lockparts}
def leap_audit(root,manifest):
    src=json.loads(manifest.read_text());runs=run_selection(src)
    names=['README.md','LICENSE','dataset_description.json','code/conversion_report.json','task-bubbles_events.json']
    names += [a['path'] for a in src if any(a['path'].startswith(p) for p in runs)]
    assets=verified(root,manifest,names);report=json.loads((root/'raw/code/conversion_report.json').read_text())
    results=[];locks=[]
    for p in runs:
        info,lock=one_run(root,p,report);results.append(info);locks.append(lock)
    return {'dataset':'nm000479','version':'v1.0.13','license':'CC-BY-4.0','selection':'two smallest files distinct participant by manifest size, then path',
            'runs':results,'assets':assets,'manifest_sha256':digest(manifest),'manual_onset_ground_truth':False},locks
def main():
    p=argparse.ArgumentParser();p.add_argument('--ttl-root',type=Path,required=True);p.add_argument('--leap-root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('do not overwrite')
    ttl=ttl_audit(a.ttl_root,a.ttl_root/'manifest-source.json');leap,lock=leap_audit(a.leap_root,a.leap_root/'manifest-source.json')
    a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/emg_evidence.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v200-protocol.md',ROOT/'requirements-research.txt']}
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'ttl':ttl,'leap':leap},indent=2)+'\n')
if __name__=='__main__':main()
