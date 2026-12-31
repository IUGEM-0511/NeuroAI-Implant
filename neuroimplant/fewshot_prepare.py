"""Metadata-only expansion of longitudinal AJILE ECoG cohorts; no raw redistribution."""
import argparse,json,re
from pathlib import Path
import numpy as np
from . import ecog_prepare as e,ecog_expand as ex,longitudinal_prepare as lp
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/'benchmarks/ajile-v110-lock.json'
N=24
def day_metadata(root,raw,s,day):
    a=[{k:x[k] for k in ('path','size','checksum_algorithm','checksum','url')} for x in raw if x['path'].startswith(s+'/ses-'+day+'/') and x['path'].endswith(('_events.tsv','_events.json','_channels.tsv','_ieeg.vhdr','_scans.tsv','_ieeg.json','_ieeg.eeg'))]
    if len(a)!=7:raise ValueError('asset count')
    for x in a:
        if not x['path'].endswith('.eeg'):e.get_small(root,x)
    def pick(suf):return next(x for x in a if x['path'].endswith(suf))
    hdr=(root/'raw'/pick('.vhdr')['path']).read_text();n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])
    if not all(q in hdr for q in ('SamplingInterval=2000','BinaryFormat=IEEE_FLOAT_32','DataOrientation=MULTIPLEXED')):raise ValueError('signal format')
    ch=lp.table(root/'raw'/pick('_channels.tsv')['path']);names=[x['name'] for x in ch]
    good=[i for i,x in enumerate(ch) if x['type']=='ECOG' and x['status']=='good']
    sig=pick('.eeg');p=ex.plan(root/'raw'/pick('_events.tsv')['path'],sig['size']/(n*4*500))
    if min(map(len,p.values()))<N:raise ValueError('ineligible date')
    clips=[dict(id=f'{s}-d{day}-{i:03}',first_sample=t,category=c) for i,(t,c) in enumerate(sorted((t,c) for c,ls in p.items() for t in e.evenly(ls,N)))]
    return dict(day=day,assets=a,channels=n,signal=sig['path'],names=names,good=good,eligible={str(k):len(v) for k,v in p.items()},clips=clips)
def select(audit):
    eligible=[]
    for s in sorted({x['subject'] for x in audit}):
        ds=[x for x in audit if x['subject']==s and 'counts' in x and min(x['counts'].values())>=N]
        if len(ds)>=3 and all(x['names']==ds[0]['names'] for x in ds):
            eligible.append((s,sorted([x['date'] for x in ds],key=int)))
    eligible.sort(key=lambda x:(-len(x[1]),x[0]))
    return [('sub-03',['3','4','6'])]+eligible[:1]
def inventory(root,source,audit):
    raw=json.loads(source.read_text());selected=select(json.loads(audit.read_text()));subjects=[]
    for s,dates in selected:
        days=[day_metadata(root,raw,s,d) for d in dates]
        if not days[0]['good'] or not all(d['channels']==days[0]['channels'] and d['names']==days[0]['names'] for d in days):raise ValueError('source layout changed')
        subjects.append(dict(subject=s,days=days));print('freeze metadata',s,dates,[d['eligible'] for d in days],flush=True)
    return dict(dataset='nm000358',version='v1.0.2',license='CC-BY-4.0',whole_recordings_verified=False,subjects=subjects,
                metadata_rule='sub-03 dates 3,4,6; first other unused candidate ranked by number of dates with >=24 clips/category, then lexical subject ID; source good channels only')
def prepare(root,out,lock):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for subj in lock['subjects']:
        good=subj['days'][0]['good']
        for d in subj['days']:
            xx=[];cats=[];trs=[];rejected=[]
            for i,c in enumerate(d['clips']):
                p=root/'clips'/(c['id']+'.bin')
                if digest(p)!=c['sha256'] or p.stat().st_size!=c['bytes']:raise ValueError('clip checksum')
                v=np.fromfile(p,dtype='<f4').reshape(1000,d['channels'])[:,good]
                if not np.isfinite(v).all():rejected.append(c['id']);continue
                xx.append(e.spectral(v));cat=np.full(10,-1,np.int8);cat[7:]=c['category'];cats.append(cat)
                tr=np.full(10,-1,np.int32);tr[7:]=i;trs.append(tr)
            x=np.concatenate(xx);cat=np.concatenate(cats);tr=np.concatenate(trs);off=np.arange(0,len(x)+1,10);key=subj['subject']+'-E'+d['day']
            f=out/(key+'.npz');np.savez_compressed(f,x=x,category=cat,trial=tr,offsets=off)
            rows.append(dict(id=key,file=f.name,sha256=digest(f),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=6).tolist(),rejected=rejected))
            print(key,len(xx),'clips',len(rejected),'rejected',flush=True)
    lp.manifest(out,dict(dataset='AJILE12-v110',lock_sha256=digest(LOCK),window_bins=10,days=rows))
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.source:
        if LOCK.exists():raise ValueError('lock exists')
        lock=inventory(a.root,a.source,a.audit);lp.manifest(a.root,lock)
        lock=ex.retrieve(a.root,lock);LOCK.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(LOCK.read_text())
        if a.download:lock=ex.retrieve(a.root,lock)
    prepare(a.root,a.output,lock)
if __name__=='__main__':main()
