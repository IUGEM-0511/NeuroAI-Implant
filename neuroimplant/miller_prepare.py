"""Pinned public ECoG cue data; no raw signals or trial labels redistributed."""
import argparse,csv,hashlib,json,re,urllib.request
from pathlib import Path
import numpy as np
from . import risk as r
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/'benchmarks/miller-v090-lock.json'
def verify(path,asset):
    if path.stat().st_size!=asset['size']:raise ValueError('wrong bytes')
    if asset['checksum_algorithm']=='sha256':check=digest(path)
    elif asset['checksum_algorithm']=='git':
        b=path.read_bytes();check=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    else:raise ValueError('unknown checksum')
    if check!=asset['checksum']:raise ValueError('wrong checksum')
def acquire(raw,download):
    lock=json.loads(LOCK.read_text())
    for a in lock['assets']:
        p=raw/a['path']
        if not p.exists() and download:
            p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.part')
            with urllib.request.urlopen(a['bytes_url'],timeout=120) as resp,tmp.open('wb') as f:
                while b:=resp.read(2**20):f.write(b)
            verify(tmp,a);tmp.replace(p)
        verify(p,a)
    return lock
def table(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def header(raw,subject,task):
    p=raw/subject/'ieeg'/(subject+'_task-imagerybasic_acq-'+task)
    def suf(s):return Path(str(p)+s)
    hdr=suf('_ieeg.vhdr').read_text();chs=table(suf('_channels.tsv'))
    if not all(s in hdr for s in ('DataOrientation=MULTIPLEXED','SamplingInterval=1000.0','BinaryFormat=IEEE_FLOAT_32')):raise ValueError('unexpected header')
    n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])
    ch=[m.groups() for m in re.finditer(r'^Ch\d+=([^,]+),[^,]*,([^,]+),([^,\n]+)',hdr,re.M)]
    if len(ch)!=n or [x[0] for x in ch]!=[x['name'] for x in chs]:raise ValueError('channel order')
    good={x['name']:i for i,x in enumerate(chs) if x['type']=='ECOG' and x['status']=='good' and x['units']=='µV'}
    if not all(ch[i][2].strip()=='µV' for i in good.values()):raise ValueError('units')
    eeg=suf('_ieeg.eeg');size=eeg.stat().st_size
    if size%(4*n):raise ValueError('signal truncated')
    events=table(suf('_events.tsv'));levels=json.loads(suf('_events.json').read_text())['trial_type']['Levels']
    expected=('motor imagery' if task=='imth' else 'movement')
    if set(levels)!={'stimcode-0','stimcode-11','stimcode-12'} or 'rest' not in levels['stimcode-0'] or not all(expected in levels[k] for k in ('stimcode-11','stimcode-12')):raise ValueError('ambiguous task labels')
    return eeg,n,ch,good,events
def features(seg):
    # 200ms rectangular segments, independent Hann taper, one-sided relative power.
    if seg.shape[0]!=200:raise ValueError('window length')
    z=(seg-seg.mean(0))*np.hanning(200)[:,None]
    f=np.fft.rfftfreq(200,.001);p=abs(np.fft.rfft(z,axis=0))**2/(np.hanning(200)**2).sum()
    return np.log1p(np.concatenate([p[(f>=8)&(f<=30)].mean(0),p[(f>=70)&(f<=150)&(abs(f-120)>5)].mean(0)]))
def prepare_run(meta,common,task):
    eeg,n,ch,good,events=meta;ix=[good[name] for name in common];scale=np.array([float(ch[i][1]) for i in ix])
    x=np.memmap(eeg,dtype='<f4',mode='r').reshape(-1,n);out=[];cat=[];tr=[];off=[0]
    for row in events:
        if float(row['duration'])<2.6:continue
        start=int(row['sample']);onset=float(row['onset'])
        if abs(start-onset*1000)>1:raise ValueError('event onset mismatch')
        code=int(row['trial_type'].split('-')[-1]);cl={0:0,11:2,12:3}[code] if task=='imth' else {0:0,11:6,12:7}[code]
        segment=np.asarray(x[start+600:start+2600,ix],float)*scale
        if segment.shape!=(2000,len(common)) or not np.isfinite(segment).all():raise ValueError('bad segment')
        for a in range(0,2000,200):out.append(features(segment[a:a+200]));cat.append(cl);tr.append(len(off)-1)
        off.append(len(out))
    return np.asarray(out,np.float32),np.asarray(cat,int),np.asarray(tr,int),np.asarray(off,int)
def prepare(raw,out,download):
    lock=acquire(raw,download);out.mkdir(parents=True,exist_ok=True);rows=[]
    for s in lock['subjects']:
        a,b=[header(raw,s,t) for t in ('imth','motth')]
        common=[name for name in a[3] if name in b[3]]
        if len(common)<8:raise ValueError('inadequate channel overlap')
        for m,t in ((a,'imth'),(b,'motth')):
            x,c,tr,offsets=prepare_run(m,common,t);p=out/(s+'-'+t+'.npz')
            np.savez_compressed(p,x=x,category=c,trial=tr,offsets=offsets)
            rows.append(dict(key=s+'-'+t,file=p.name,sha256=digest(p),windows=len(x),events=len(offsets)-1,features=x.shape[1],class_events={str(k):int(len(np.unique(tr[c==k]))) for k in np.unique(c)}))
            print(s,t,len(offsets)-1,x.shape,flush=True)
    write(out/'manifest.json',dict(dataset='Miller-nm000352-v090',lock_sha256=digest(LOCK),runs=rows))
def load(path,m,key):
    d=next(x for x in m['runs'] if x['key']==key);p=path.parent/d['file']
    if digest(p)!=d['sha256']:raise ValueError('prepared data mismatch')
    with np.load(p,allow_pickle=False) as a:x,c,t,o=[a[k] for k in ('x','category','trial','offsets')]
    if len(x)!=d['windows'] or x.shape[1]!=d['features'] or len(o)!=d['events']+1 or not np.isfinite(x).all() or (x<0).any():raise ValueError('invalid arrays')
    return r.Data(x,c,t,tuple(o.tolist()),key)
def evaluate_external(path,cs,budgets):
    from . import calibration as cal
    m=json.loads(path.read_text())
    if m['dataset']!='Miller-nm000352-v090' or m['lock_sha256']!=digest(LOCK):raise ValueError('miller manifest')
    rows=[];skipped=[]
    for s in json.loads(LOCK.read_text())['subjects']:
        d=load(path,m,s+'-imth');other=load(path,m,s+'-motth')
        n=len(d.offsets)-1;first=n//2;second=first+n//4
        src,ca,te=r.subset(d,0,first),r.subset(d,first,second),r.subset(d,second,n)
        pm,rm=r.split_cal(ca)
        try:row=cal.case(src,ca,te,pm,rm,cs,budgets,other=other)
        except ValueError as e:skipped.append(dict(subject=s,reason=str(e)));continue
        rows.append(row);print('Miller',s,flush=True)
    return {'summary':cal.summary(rows,cs,budgets) if rows else {},'task_shift':cal.summary(rows,cs,(r.PRIMARY,),'task_shift') if rows else {},'cases':rows,'skipped':skipped,'manifest_sha256':digest(path)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--download',action='store_true');a=p.parse_args();prepare(a.raw,a.output,a.download)
if __name__=='__main__':main()
