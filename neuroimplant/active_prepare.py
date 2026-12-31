"""Metadata-selected unused AJILE participants, private range lock, offline features."""
import argparse,json
from pathlib import Path
import numpy as np
from . import fewshot_prepare as fp,ecog_expand as ex,ecog_prepare as e,longitudinal_prepare as lp
from .falcon_reference import digest
def select(audit,excluded):
    eligible=[]
    for subject in sorted({x['subject'] for x in audit}-set(excluded)):
        ds=[x for x in audit if x['subject']==subject and 'counts' in x and min(x['counts'].values())>=fp.N]
        if len(ds)>=3 and all(x['names']==ds[0]['names'] for x in ds):
            eligible.append((subject,sorted([x['date'] for x in ds],key=int)))
    return sorted(eligible,key=lambda q:(-len(q[1]),q[0]))[:2]
def inventory(root,source,audit,excluded):
    raw=json.loads(source.read_text());subjects=[]
    for subject,dates in select(json.loads(audit.read_text()),excluded):
        days=[fp.day_metadata(root,raw,subject,d) for d in dates]
        if not days[0]['good'] or not all(d['names']==days[0]['names'] and d['channels']==days[0]['channels'] for d in days):raise ValueError('layout')
        subjects.append({'subject':subject,'days':days})
    if not subjects:raise ValueError('no eligible cohort')
    return {'dataset':'nm000358','version':'v1.0.2','license':'CC-BY-4.0','whole_recordings_verified':False,'metadata_rule':'first two unused subjects with >=3 eligible dates, rank number of dates then lexical ID; 24 clips per class/date, source good channels only','subjects':subjects}
def prepare(root,out,lock,lock_path):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for pi,person in enumerate(lock['subjects']):
        good=person['days'][0]['good']
        for di,d in enumerate(person['days']):
            xx=[];cats=[];trs=[];rejected=0
            for i,c in enumerate(d['clips']):
                p=root/'clips'/(c['id']+'.bin')
                if digest(p)!=c['sha256'] or p.stat().st_size!=c['bytes']:raise ValueError('clip checksum')
                v=np.fromfile(p,dtype='<f4').reshape(1000,d['channels'])[:,good]
                if not np.isfinite(v).all():rejected+=1;continue
                xx.append(e.spectral(v));cat=np.full(10,-1,np.int8);cat[7:]=c['category'];cats.append(cat)
                tr=np.full(10,-1,np.int32);tr[7:]=i;trs.append(tr)
            if len(xx)<24:raise ValueError('too few clips')
            x=np.concatenate(xx);cat=np.concatenate(cats);tr=np.concatenate(trs);off=np.arange(0,len(x)+1,10)
            key=f'p{pi:02}-s{di:02}';f=out/(key+'.npz');np.savez_compressed(f,x=x,category=cat,trial=tr,offsets=off)
            rows.append(dict(id=key,file=f.name,sha256=digest(f),offsets=off.tolist(),dimensions=x.shape[1],counts=np.bincount(cat+1,minlength=6).tolist(),rejected=rejected))
            print('prepared',key,len(xx),'rejected',rejected,flush=True)
    lp.manifest(out,dict(dataset='AJILE12-v130',lock_sha256=digest(lock_path),window_bins=10,days=rows))
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--exclude',nargs='*',default=[]);p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.source:
        if a.lock.exists():raise ValueError('lock exists')
        lock=inventory(a.root,a.source,a.audit,a.exclude)
        lp.manifest(a.root,lock);print('metadata frozen',len(lock['subjects']),[len(q['days']) for q in lock['subjects']],flush=True)
        lock=ex.retrieve(a.root,lock);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(a.lock.read_text())
        if a.download:lock=ex.retrieve(a.root,lock)
    prepare(a.root,a.output,lock,a.lock)
if __name__=='__main__':main()
