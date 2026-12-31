"""Private source-lock-based preparation of public instructed typing cue windows."""
import argparse,hashlib,json,re,time,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
import numpy as np
from . import ecog_prepare as e,longitudinal_prepare as lp,risk as r
from .falcon_reference import digest
N=24
NC=384
RATE=100
def asset(a):
    return {k:a[k] for k in ('path','size','checksum_algorithm','checksum','url')}
def sentence(s):
    return len(s.split())>=3 and not s.isupper() and not any(x in s.upper() for x in ('DO_NOTHING','EXTEND UPWARDS','FLEX DOWNWARDS'))
def trial_plan(rows,n_samples):
    out=[];end_prev=0
    for i,x in enumerate(rows):
        if not sentence(x['trial_type']):continue
        try:a=float(x['onset']);b=a+float(x['duration']);g=float(x['go_cue_onset'])
        except ValueError:continue
        if not np.isfinite([a,b,g]).all() or g-a<.6-1e-8 or b-g<.6-1e-8:continue
        k=int(round(g*RATE));start=k-60
        if start<0 or start<end_prev or k+60>n_samples:continue
        out.append({'trial_index':i,'first_sample':start});end_prev=k+60
    return out
def inspect(root,base,m):
    ev=asset(m[base+'_events.tsv']);e.get_small(root,ev)
    # BIDS acquisition entity precedes run; exact run-specific metadata.
    prefix,run=base.rsplit('_run-',1);prefix=prefix+'_acq-tx_run-'+run
    sig=asset(m[prefix+'_ieeg.eeg']);rows=lp.table(root/'raw'/ev['path'])
    plan=trial_plan(rows,sig['size']//(NC*2))
    if not plan:return None
    hdr=asset(m[prefix+'_ieeg.vhdr']);ca=asset(m[prefix+'_channels.tsv']);e.get_small(root,hdr);e.get_small(root,ca)
    text=(root/'raw'/hdr['path']).read_text()
    if not all(v in text for v in ('NumberOfChannels=384','SamplingInterval=10000','BinaryFormat=INT_16','DataOrientation=MULTIPLEXED')):raise ValueError('incompatible header')
    ch=lp.table(root/'raw'/ca['path']);names=[x['name'] for x in ch]
    if len(names)!=NC or len(set(names))!=NC or names!=re.findall(r'^Ch\d+=([^,]+),',text,re.M):raise ValueError('channel identity')
    # Binned threshold-count data must have unit channel gain; verify header.
    lines=re.findall(r'^Ch\d+=([^\n]+)',text,re.M)
    gains=[float(v.split(',')[2]) if len(v.split(','))>2 and v.split(',')[2] else 1. for v in lines]
    if not all(v==1 for v in gains):raise ValueError('nonunit gain')
    return {'base':base,'assets':[ev,hdr,ca,sig],'signal':sig,'names':names,'trials':plan}
def make_lock(root,source):
    m={a['path']:a for a in json.loads(source.read_text())};g={}
    for p in sorted(m):
        if p.endswith('_events.tsv') and '_task-typing_' in p:
            k=tuple(p.split('/')[:2]);g.setdefault(k,[]).append(p.removesuffix('_events.tsv'))
    jobs=[(k,b) for k,bs in sorted(g.items()) for b in bs[:3]]
    def job(q):
        k,b=q
        try:return k,b,inspect(root,b,m),None
        except Exception as err:return k,b,None,str(err)
    groups={};errors=[]
    with ThreadPoolExecutor(max_workers=16) as ex:
        for k,b,result,err in ex.map(job,jobs):
            if err:errors.append({'base':b,'error':err})
            if result:groups.setdefault(k,[]).append(result)
    people=[]
    for person in sorted({k[0] for k in groups}):
        days=[];ref=None
        for (p,day),runs in sorted(groups.items()):
            if p!=person:continue
            if sum(len(q['trials']) for q in runs)<N:continue
            names=runs[0]['names']
            if (ref is not None and names!=ref) or any(v['names']!=names for v in runs):continue
            selected=[];left=N
            for q in runs:
                if left<=0:break
                plan=q['trials'][:left];left-=len(plan)
                selected.append({k:v for k,v in q.items() if k not in ('trials','names')}|{'trials':plan})
            if left:raise ValueError('trial count')
            ref=names;days.append({'id':day,'runs':selected})
            if len(days)==5:break
        if len(days)>=3:people.append({'subject':person,'names':ref,'days':days})
    lock={'dataset':'nm001436','version':'v1.0.1','license':'CC0-1.0','manifest_sha256':digest(source),'metadata_errors':errors,
          'whole_recordings_verified':False,'subjects':people}
    print('frozen metadata',[(len(p['days']),sum(len(q['trials']) for x in p['days'] for q in x['runs'])) for p in people], 'errors',len(errors),flush=True)
    return lock
def fetch(root,sig,t,ident):
    a=t['first_sample']*NC*2;b=a+120*NC*2-1
    p=root/'clips'/(ident+'.bin');p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_file() and 'sha256' in t and digest(p)==t['sha256'] and p.stat().st_size==b-a+1:return t
    for attempt in range(4):
        try:
            req=Request(sig['url'],headers={'Range':f'bytes={a}-{b}'})
            with urlopen(req,timeout=60) as resp:
                if resp.status!=206 or resp.headers.get('Content-Range')!=f'bytes {a}-{b}/{sig["size"]}':raise ValueError('range mismatch')
                v=resp.read(b-a+2)
            h=hashlib.sha256(v).hexdigest()
            if len(v)!=b-a+1 or ('sha256' in t and h!=t['sha256']):raise ValueError('checksum/size')
            p.write_bytes(v);return t|{'id':ident,'sha256':h,'bytes':len(v)}
        except Exception:
            if attempt==3:raise
            time.sleep(attempt+1)
def retrieve(root,lock):
    jobs=[]
    for pi,person in enumerate(lock['subjects']):
        for di,day in enumerate(person['days']):
            for ri,run in enumerate(day['runs']):
                for ti,t in enumerate(run['trials']):
                    ident=f'p{pi:02}-s{di:02}-r{ri:02}-t{ti:02}';jobs.append((run,ti,t,ident))
    with ThreadPoolExecutor(max_workers=20) as ex:
        vals=ex.map(lambda q:fetch(root,q[0]['signal'],q[2],q[3]),jobs)
        for i,(q,t) in enumerate(zip(jobs,vals),1):
            q[0]['trials'][q[1]]=t
            if i%48==0:print('verified ranges',i,'/',len(jobs),flush=True)
    return lock
def prepare(root,out,lock,lock_path):
    out.mkdir(parents=True,exist_ok=True);days=[]
    for pi,person in enumerate(lock['subjects']):
        for di,day in enumerate(person['days']):
            xx=[];cat=[];trial=[];off=[0];rejected=0
            for run in day['runs']:
                for t in run['trials']:
                    p=root/'clips'/(t['id']+'.bin')
                    if digest(p)!=t['sha256'] or p.stat().st_size!=t['bytes']:raise ValueError('range changed')
                    v=np.fromfile(p,dtype='<i2').reshape(120,NC)
                    if (v<0).any():rejected+=1;continue
                    x=v.reshape(6,20,NC).mean(1).astype(np.float32)
                    trial.extend([len(xx)]*6);xx.append(x);cat.extend([r.DELAY]*3+[r.LEFT]*3);off.append(off[-1]+6)
            if len(xx)<12:raise ValueError('too few valid trials')
            key=f'p{pi:02}-s{di:02}';p=out/(key+'.npz');np.savez_compressed(p,x=np.concatenate(xx),category=np.asarray(cat),trial=np.asarray(trial),offsets=np.asarray(off))
            days.append({'id':key,'file':p.name,'sha256':digest(p),'dimensions':NC,'offsets':off,'events':len(xx),'rejected':rejected})
            print('prepared',key,len(xx),'rejected',rejected,flush=True)
    lp.manifest(out,{'dataset':'nm001436-v120-typing','lock_sha256':digest(lock_path),'window_bins':20,'days':days})
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.source:
        if a.lock.exists():raise ValueError('lock exists')
        lock=make_lock(a.root,a.source)
        if not lock['subjects']:raise ValueError('no eligible cohort')
        (a.root/'frozen-metadata.json').write_text(json.dumps(lock,indent=2)+'\n')
        lock=retrieve(a.root,lock);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(a.lock.read_text())
        if a.download:lock=retrieve(a.root,lock)
    prepare(a.root,a.output,lock,a.lock)
if __name__=='__main__':main()
