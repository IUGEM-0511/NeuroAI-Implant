"""STN-LFP task-condition auxiliary: annotation-derived go / successful / failed stop."""
import argparse,collections,concurrent.futures,csv,json,re
from pathlib import Path
import numpy as np
from . import ecog_prepare as e,longitudinal_prepare as lp,risk as r
from .falcon_reference import digest
RATE=250
BINS=50
WINDOWS=4
# Label 5 is distinct from successful stop (OTHER): a stop instruction followed by a keypress.
FAILED_STOP=5

def plan(rows,n_samples):
    """Use complete stimulus-to-next-stimulus trials, never raw signal for eligibility."""
    ts=[float(row['onset']) for row in rows]
    if any(not np.isfinite(t) for t in ts) or any(b<a for a,b in zip(ts,ts[1:])):raise ValueError('event order')
    starts=[i for i,row in enumerate(rows) if row['trial_type']=='StimulusOn']
    out=[];excluded=collections.Counter()
    for i,j in zip(starts,starts[1:]):
        start,end=ts[i],ts[j];stops=[ts[k] for k in range(i+1,j) if rows[k]['trial_type']=='StopSignal']
        keys=[ts[k] for k in range(i+1,j) if rows[k]['trial_type']=='KeyPress1']
        if len(stops)>1 or len(keys)>1:excluded['multiple_markers']+=1;continue
        if stops:
            anchor=stops[0]
            if anchor<=start or (keys and keys[0]<=anchor):
                excluded['ambiguous_stop_order']+=1;continue
            cat=FAILED_STOP if keys else r.OTHER
        elif len(keys)==1 and .15<keys[0]-start<4.:
            anchor=start+1.0;cat=r.LEFT
        else:excluded['no_eligible_go_response']+=1;continue
        first=round(anchor*RATE)
        if anchor+WINDOWS*BINS/RATE>end or first<0 or first+WINDOWS*BINS>n_samples:
            excluded['short_or_outside']+=1;continue
        out.append({'start':first,'category':cat,'trial_index':i})
    # final stimulus lacks a subsequent trial boundary, so is excluded by construction.
    return out,dict(excluded)

def counts(trials):
    n=len(trials);edges=[i*n//3 for i in range(4)]
    return edges,[{k:sum(x['category']==k for x in trials[i:j]) for k in (r.LEFT,r.OTHER,FAILED_STOP)} for i,j in zip(edges,edges[1:])]

def inventory(root,manifest):
    raw=json.loads(manifest.read_text());out=[];audit=[]
    for x in raw:
        if not x['path'].endswith('_events.tsv'):continue
        pre=x['path'].removesuffix('_events.tsv');assets=[a for a in raw if a['path'] in [pre+s for s in ('_ieeg.eeg','_ieeg.vhdr','_channels.tsv','_ieeg.json','_events.tsv')]]
        if len(assets)!=5:raise ValueError('asset count')
        for a in assets:
            if not a['path'].endswith('.eeg'):e.get_small(root,a)
        hdr=(root/'raw'/(pre+'_ieeg.vhdr')).read_text()
        if not all(q in hdr for q in ('SamplingInterval=4000.0','DataOrientation=MULTIPLEXED','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('header')
        n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])
        sig=next(a for a in assets if a['path'].endswith('.eeg'))
        if sig['size']%(4*n):raise ValueError('signal size')
        with (root/'raw'/x['path']).open() as ff:rows=list(csv.DictReader(ff,delimiter='\t'))
        if any(abs(int(row['sample'])-float(row['onset'])*RATE)>1.01 for row in rows):raise ValueError('annotation sample')
        trials,excluded=plan(rows,sig['size']//(4*n));edges,co=counts(trials)
        eligible=all(q[r.LEFT]>=9 and q[r.OTHER]>=2 and q[FAILED_STOP]>=1 for q in co)
        subject=x['path'].split('/')[0]
        entry={'subject':subject,'assets':assets,'recording':pre,'trials':trials,'edges':edges,'counts':co,'channels':n,'excluded':excluded}
        audit.append({'subject':subject,'recording':pre,'counts':co,'excluded':excluded,'eligible':eligible})
        if eligible:out.append(entry)
    # One recording per person: strongest worst-third stop coverage, then number of events, metadata only.
    chosen=[]
    for subject in sorted({p['subject'] for p in out}):
        c=[p for p in out if p['subject']==subject]
        chosen.append(sorted(c,key=lambda p:(-min(q[r.OTHER] for q in p['counts']),-min(q[FAILED_STOP] for q in p['counts']),-len(p['trials']),p['recording']))[0])
    if not chosen:raise ValueError('no eligible data')
    return {'dataset':'nm000424','version':'v1.0.1','license':'CC-BY-4.0','selection':'all eligible subjects; one run each; >=9 go, >=2 successful stop, >=1 failed stop in each file-order third; metadata only','audit':audit,'entries':chosen}

def features(raw):
    """Four 200-ms windows; no future samples within a window, no cue values as features."""
    w=raw.reshape(WINDOWS,BINS,-1).astype(float);center=w-w.mean(1,keepdims=True)
    p=np.abs(np.fft.rfft(center*np.hanning(BINS)[None,:,None],axis=1))**2
    hz=np.fft.rfftfreq(BINS,1/RATE)
    vals=[np.mean(center**2,axis=1),np.mean(np.diff(w,axis=1)**2,axis=1)]
    for lo,hi in ((5,12),(13,30),(35,70)):
        vals.append(p[:,(hz>=lo)&(hz<=hi)].mean(1))
    return np.log1p(np.concatenate(vals,axis=1)).astype(np.float32)

def prepare(root,out,lock,lock_path):
    out.mkdir(parents=True,exist_ok=True);days=[]
    for pi,q in enumerate(lock['entries']):
        for a in q['assets']:e.get_small(root,a)
        sig=next(a for a in q['assets'] if a['path'].endswith('.eeg'))
        raw=np.fromfile(root/'raw'/sig['path'],dtype='<f4').reshape(-1,q['channels'])
        with (root/'raw'/next(a['path'] for a in q['assets'] if a['path'].endswith('_channels.tsv'))).open() as ff:ch=list(csv.DictReader(ff,delimiter='\t'))
        good=[j for j,x in enumerate(ch) if x['type']=='DBS' and x['status']=='good']
        if len(ch)!=q['channels'] or not good:raise ValueError('channels')
        for di,(lo,hi) in enumerate(zip(q['edges'],q['edges'][1:])):
            xs=[];cats=[];rejected=0
            for t in q['trials'][lo:hi]:
                i=t['start'];v=raw[i:i+WINDOWS*BINS,good]
                if not np.isfinite(v).all():rejected+=1;continue
                xs.append(features(v));cats.extend([t['category']]*WINDOWS)
            x=np.concatenate(xs);cat=np.asarray(cats,np.int8);tr=np.repeat(np.arange(len(xs),dtype=np.int32),WINDOWS);off=np.arange(0,len(x)+1,WINDOWS)
            if not (cat==r.LEFT).any() or not (cat!=r.LEFT).any():raise ValueError('insufficient retained binary classes')
            key=f'p{pi:02}-b{di:02}';file=out/(key+'.npz');np.savez_compressed(file,x=x,category=cat,trial=tr,offsets=off)
            days.append(dict(id=key,file=file.name,sha256=digest(file),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=7).tolist(),rejected=rejected))
            print(key,len(xs),'rejected',rejected,flush=True)
    lp.manifest(out,dict(dataset='nm000424-v160-stop',lock_sha256=digest(lock_path),window_bins=WINDOWS,days=days))

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.manifest:
        if a.lock.exists():raise ValueError('existing lock')
        lock=inventory(a.root,a.manifest);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
        print('metadata frozen',len(lock['entries']),[x['counts'] for x in lock['entries']],flush=True)
        with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(lambda x:e.get_small(a.root,x),[x for q in lock['entries'] for x in q['assets'] if x['path'].endswith('.eeg')]))
    else:lock=json.loads(a.lock.read_text())
    prepare(a.root,a.output,lock,a.lock)
if __name__=='__main__':main()
