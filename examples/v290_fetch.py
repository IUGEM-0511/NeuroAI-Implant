"""Fetch exactly the preregistered v2.9 signal records (no other runs)."""
import hashlib,json,urllib.request,concurrent.futures,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def selection():
    out={}
    for dataset in ('nm000397-v250','nm000416-v270'):
        root=ROOT/'data'/dataset; ent=json.loads((root/'manifest-source.json').read_text())
        groups={}
        for a in ent:
            p=a['path']
            if not p.startswith('sub-') or not p.endswith('_ieeg.eeg'):continue
            pre=p[:-len('_ieeg.eeg')]; key=re.sub(r'_run-\d+$','',pre)
            if dataset=='nm000416-v270' and not re.search(r'task-simple(left|right)_run-',pre):continue
            groups.setdefault(key,[]).append(pre)
        pres=[sorted(g,key=lambda x:int(re.search('run-(\d+)',x)[1]))[0 if dataset=='nm000397-v250' else 1] for key,g in sorted(groups.items())]
        assert len(pres)==(12 if dataset=='nm000397-v250' else 28)
        if dataset=='nm000416-v270':assert not set(pres)&set(json.loads((root/'selected-runs.json').read_text()))
        paths=['README.md','dataset_description.json']
        paths += [a['path'] for a in ent if any(a['path'].startswith(p+'_') for p in pres)]
        pairs={}
        if dataset=='nm000397-v250':
            for p in pres:
                s,grasp,cond,run=re.search(r'sub-([A-D])_task-(pinch|power)(executed|imagined)_run-(\d+)$',p).groups()
                matches=[a['path'] for a in ent if a['path'].endswith(f'/SLCData_Block{run}.mat') and 'Participant'+s in a['path'] and grasp.lower() in a['path'].lower() and cond.lower() in a['path'].lower()]
                assert len(matches)==1,(p,matches);pairs[p]=matches[0];paths+=matches
            paths+=['code/b3w3_convert_murphy.py']
        out[dataset]={'prefixes':pres,'paths':sorted(set(paths)),'logs':pairs}
    return out
def fetch():
    plan=json.loads((ROOT/'docs/v290-selection.json').read_text());assert plan==selection()
    jobs=[]
    for d,p in plan.items():
        root=ROOT/'data'/d; man={a['path']:a for a in json.loads((root/'manifest-source.json').read_text())}
        jobs += [(root,a) for a in (man[x] for x in p['paths'])]
    def get(job):
        root,a=job;p=root/'raw'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(a['url'],timeout=90) as r, p.with_suffix(p.suffix+'.part').open('wb') as f:
                        while True:
                            b=r.read(1024*1024)
                            if not b:break
                            f.write(b)
                    p.with_suffix(p.suffix+'.part').rename(p);break
                except Exception:
                    if attempt==2:raise
                    time.sleep(2)
        b=p.read_bytes();h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() if a['checksum_algorithm']=='git' else hashlib.sha256(b).hexdigest()
        assert len(b)==a['size'] and h==a['checksum'],a['path']
        return a['path'],len(b)
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        jobs_sorted=sorted(jobs,key=lambda x:-x[1]['size'])
        futures=[pool.submit(get,j) for j in jobs_sorted]
        for i,f in enumerate(concurrent.futures.as_completed(futures)):print(i+1,*f.result(),flush=True)
    print('done',len(jobs),sum(a['size'] for _,a in jobs),flush=True)
if __name__=='__main__':fetch()
