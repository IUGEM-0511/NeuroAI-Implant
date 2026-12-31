"""Independent go/no-go condition stress test; file-order partitions, NOT actual dates."""
import argparse,csv,json,re,concurrent.futures
from pathlib import Path
import numpy as np
from . import ecog_prepare as e,longitudinal_prepare as lp,risk as r
from .falcon_reference import digest

def inventory(root,manifest):
    rows=json.loads(manifest.read_text());entries=[]
    for a in rows:
        if '_ses-fig1_task-fig1move_events.tsv' not in a['path']:continue
        e.get_small(root,a);p=root/'raw'/a['path']
        with p.open() as ff:events=list(csv.DictReader(ff,delimiter='\t'))
        n=len(events);edges=[i*n//3 for i in range(4)]
        counts=[{k:sum(t['trial_type']==k for t in events[i:j]) for k in ('go','nogo')} for i,j in zip(edges,edges[1:])]
        if min(v for q in counts for v in q.values())<9:continue
        pref=a['path'].removesuffix('_events.tsv')
        assets=[x for x in rows if x['path'] in [pref+'_acq-sbp_ieeg'+s for s in ('.eeg','.vhdr','.json')]]
        if len(assets)!=3:raise ValueError('incomplete neural assets')
        entries.append({'events':a,'assets':assets,'edges':edges,'counts':counts})
    if not entries:raise ValueError('no eligible file')
    return {'dataset':'nm001433','version':'v1.0.0','license':'CC0-1.0','selection':'figure 1 movement SBP only; >=9 go and nogo in each of 3 file-order thirds; all eligible participants; no actual dates','entries':entries}

def prepare(root,out,lock,lock_path):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for pi,p in enumerate(lock['entries']):
        for a in [p['events'],*p['assets']]:e.get_small(root,a)
        with (root/'raw'/p['events']['path']).open() as ff:events=list(csv.DictReader(ff,delimiter='\t'))
        hdr=(root/'raw'/next(a['path'] for a in p['assets'] if a['path'].endswith('.vhdr'))).read_text()
        if not all(q in hdr for q in ('SamplingInterval=20000.000000','DataOrientation=MULTIPLEXED','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('unsupported header')
        n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])
        raw=np.fromfile(root/'raw'/next(a['path'] for a in p['assets'] if a['path'].endswith('.eeg')),dtype='<f4').reshape(-1,n)
        if not np.isfinite(raw).all() or (raw<0).any():raise ValueError('invalid SBP values')
        for di,(lo,hi) in enumerate(zip(p['edges'],p['edges'][1:])):
            xs=[];cats=[]
            for i in range(lo,hi):
                ev=events[i];start=round(float(ev['onset'])*50);ln=round(float(ev['duration'])*50)
                if ln!=175 or start!=175*i or start+ln>len(raw) or ev['trial_type'] not in ('go','nogo'):raise ValueError('epoch mismatch')
                # Condition-level target, not window-labelled intention; last incomplete bin omitted.
                xs.append(raw[start:start+170].reshape(17,10,n).mean(1,dtype=np.float64).astype(np.float32))
                cats.extend([r.LEFT if ev['trial_type']=='go' else r.OTHER]*17)
            x=np.concatenate(xs);cat=np.asarray(cats,np.int8);tr=np.repeat(np.arange(hi-lo,dtype=np.int32),17);off=np.arange(0,len(x)+1,17);key=f'p{pi:02}-b{di:02}'
            file=out/(key+'.npz');np.savez_compressed(file,x=x,category=cat,trial=tr,offsets=off)
            rows.append(dict(id=key,file=file.name,sha256=digest(file),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=6).tolist(),rejected=0))
            print(key,hi-lo,p['counts'][di],flush=True)
    lp.manifest(out,dict(dataset='nm001433-v150-gono',lock_sha256=digest(lock_path),window_bins=17,days=rows))

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.source:
        if a.lock.exists():raise ValueError('lock exists')
        lock=inventory(a.root,a.source);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
        print('metadata frozen',len(lock['entries']),[p['counts'] for p in lock['entries']],flush=True)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(lambda x:e.get_small(a.root,x),[a for p in lock['entries'] for a in p['assets']]))
    else:lock=json.loads(a.lock.read_text())
    prepare(a.root,a.output,lock,a.lock)
if __name__=='__main__':main()
