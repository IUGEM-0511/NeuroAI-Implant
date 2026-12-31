"""Pinned public longitudinal data: offline cue task and naturalistic ECoG."""
import argparse,csv,json,re,urllib.request
from pathlib import Path
import numpy as np
from . import ecog_prepare as e,ecog_expand as ex,risk as r
from .miller_prepare import verify
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parent.parent
AJILE=ROOT/'benchmarks/ajile-v0100-lock.json'
HAND=ROOT/'benchmarks/handwriting-v0100-lock.json'
def asset_get(root,a,download):
    p=root/'raw'/a['path']
    if not p.exists() and download:
        p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.part')
        with urllib.request.urlopen(a['url'],timeout=120) as resp,tmp.open('wb') as f:
            while b:=resp.read(2**20):f.write(b)
        verify(tmp,a);tmp.replace(p)
    verify(p,a);return p
def table(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def manifest(out,obj):
    (out/'manifest.json').write_text(json.dumps(obj,indent=2)+'\n')
def ajile_inventory(root,source):
    raw=json.loads(source.read_text());days=[]
    for day in ('3','4','5','6'):
        assets=[{k:a[k] for k in ('path','size','checksum_algorithm','checksum','url')} for a in raw if a['path'].startswith('sub-08/ses-'+day+'/') and a['path'].endswith(('_events.tsv','_events.json','_channels.tsv','_ieeg.vhdr','_scans.tsv','_ieeg.json','_ieeg.eeg'))]
        if len(assets)!=7:raise ValueError('asset count')
        for a in assets:
            if not a['path'].endswith('.eeg'):e.get_small(root,a)
        def asset(s):return next(a for a in assets if a['path'].endswith(s))
        hdr=(root/'raw'/asset('.vhdr')['path']).read_text();n=int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])
        if not all(q in hdr for q in ('SamplingInterval=2000','BinaryFormat=IEEE_FLOAT_32','DataOrientation=MULTIPLEXED')):raise ValueError('signal format')
        ch=table(root/'raw'/asset('_channels.tsv')['path']);names=[x['name'] for x in ch];good=[i for i,x in enumerate(ch) if x['type']=='ECOG' and x['status']=='good']
        sig=asset('.eeg');p=ex.plan(root/'raw'/asset('_events.tsv')['path'],sig['size']/(n*4*500))
        if min(map(len,p.values()))<16:raise ValueError('metadata insufficient')
        clips=[dict(id=f'sub-08-d{day}-{i:03}',first_sample=s,category=c) for i,(s,c) in enumerate(sorted((s,c) for c,ls in p.items() for s in e.evenly(ls,16)))]
        days.append(dict(day=day,assets=assets,channels=n,signal=sig['path'],names=names,good=good,eligible={str(k):len(v) for k,v in p.items()},clips=clips))
        print('metadata',day,days[-1]['eligible'],flush=True)
    if not all(d['names']==days[0]['names'] for d in days) or not days[0]['good']:raise ValueError('channel mismatch')
    # Source good channels only, no future data-based selection.
    return dict(dataset='nm000358',version='v1.0.2',license='CC-BY-4.0',whole_recordings_verified=False,subjects=[dict(subject='sub-08',days=days)])
def ajile_prepare(root,out,source=None,download=False):
    if source:
        if AJILE.exists():raise ValueError('lock exists')
        lock=ajile_inventory(root,source);lock=ex.retrieve(root,lock);AJILE.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(AJILE.read_text())
        if download:lock=ex.retrieve(root,lock)
    out.mkdir(parents=True,exist_ok=True);rows=[]
    people=lock['subjects'];assert len(people)==1
    p=people[0];good=p['days'][0]['good']
    for d in p['days']:
        xx=[];cats=[];trs=[];rejected=[]
        for i,c in enumerate(d['clips']):
            f=root/'clips'/(c['id']+'.bin')
            if digest(f)!=c['sha256'] or f.stat().st_size!=c['bytes']:raise ValueError('clip checksum')
            raw=np.fromfile(f,dtype='<f4').reshape(1000,d['channels'])[:,good]
            if not np.isfinite(raw).all():rejected.append(c['id']);continue
            xx.append(e.spectral(raw));cat=np.full(10,-1,np.int8);cat[7:]=c['category'];cats.append(cat);tr=np.full(10,-1,np.int32);tr[7:]=i;trs.append(tr)
        x=np.concatenate(xx);cat=np.concatenate(cats);tr=np.concatenate(trs);off=np.arange(0,len(x)+1,10);key=p['subject']+'-E'+d['day']
        f=out/(key+'.npz');np.savez_compressed(f,x=x,category=cat,trial=tr,offsets=off)
        rows.append(dict(id=key,file=f.name,sha256=digest(f),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=6).tolist(),rejected=rejected))
        print(key,len(xx),'clips',len(rejected),'rejected',flush=True)
    manifest(out,dict(dataset='AJILE12-v0100',lock_sha256=digest(AJILE),window_bins=10,days=rows))
def hand_category(text):
    if text=='doNothing':return r.REST
    if text in ('a','e','i','o','u'):return r.LEFT
    if len(text)==1 and text in 'abcdefghijklmnopqrstuvwxyz' or text in ('apostrophe','comma','greaterThan','questionMark','tilde'):return r.OTHER
    raise ValueError('unknown cue '+text)
def hand_prepare(root,out,download=False):
    lock=json.loads(HAND.read_text());out.mkdir(parents=True,exist_ok=True)
    for a in lock['assets']:asset_get(root,a,download)
    rows=[];src_names=None
    for base in lock['runs']:
        def p(s):return root/'raw'/(base+s)
        hdr=p('_ieeg.vhdr').read_text();ch=table(p('_channels.tsv'));names=[a['name'] for a in ch]
        if not all(q in hdr for q in ('NumberOfChannels=192','SamplingInterval=10000','BinaryFormat=IEEE_FLOAT_32','DataOrientation=MULTIPLEXED')):raise ValueError('signal format')
        header_names=re.findall(r'^Ch\d+=([^,]+),',hdr,re.M)
        if names!=header_names or names!=[f'UTAH{i:03}' for i in range(1,193)]:raise ValueError('channel labels')
        if src_names is None:src_names=names
        if names!=src_names:raise ValueError('changed layout')
        raw=np.memmap(p('_ieeg.eeg'),dtype='<f4',mode='r').reshape(-1,192)
        ev=table(p('_events.tsv'));xx=[];cats=[];trs=[];off=[0];excluded=0
        for i,row in enumerate(ev):
            if row['trial_type']!='singleletters':raise ValueError('unexpected task')
            start=float(row['onset']);go=float(row['go_cue_sec']);end=start+float(row['duration']);cl=hand_category(row['cue_text'])
            # 0.6 s pre-go, 0.6 s post-go, prespecified; no guessing movement onset.
            if go-start<.6-1e-7 or end-go<.6-1e-7:excluded+=1;continue
            g=int(round(go*100))
            if abs(g-go*100)>.01 or g<60 or g+60>len(raw):raise ValueError('invalid go sample')
            x=np.asarray(raw[g-60:g+60],float)
            if not np.isfinite(x).all() or (x<-.00001).any():raise ValueError('invalid count feature')
            xx.append(np.maximum(x,0).reshape(6,20,192).mean(1).astype(np.float32))
            cats.extend([r.DELAY]*3+[cl]*3);trs.extend([i]*6);off.append(off[-1]+6)
        key=base.split('/')[1].removeprefix('ses-');f=out/(key+'.npz');np.savez_compressed(f,x=np.concatenate(xx),category=np.array(cats),trial=np.array(trs),offsets=np.array(off))
        rows.append(dict(id=key,file=f.name,sha256=digest(f),offsets=off,dimensions=192,excluded=excluded,events=len(xx)))
        print(key,len(xx),'trials',excluded,'short trials excluded',flush=True)
    manifest(out,dict(dataset='Willett-singleletters-v0100',lock_sha256=digest(HAND),window_bins=20,days=rows))
def main():
    p=argparse.ArgumentParser();p.add_argument('dataset',choices=['ajile','hand']);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.dataset=='ajile':ajile_prepare(a.root,a.output,a.source,a.download)
    else:hand_prepare(a.root,a.output,a.download)
if __name__=='__main__':main()
