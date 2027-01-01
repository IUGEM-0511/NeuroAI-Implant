"""Verify and fetch only frozen v3.0.0 signal selection."""
import hashlib,json,urllib.request,concurrent.futures,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def selection():
    out={}
    prior=json.loads((ROOT/'docs/v290-selection.json').read_text())
    for dataset in ('nm000397-v250','nm000416-v270','nm000108-v300'):
        root=ROOT/'data'/dataset;ent=json.loads((root/'manifest-source.json').read_text())
        groups={};pairs={}
        if dataset=='nm000108-v300':
            pres=[f'sub-{s:02}/ses-{i}/emg/sub-{s:02}_ses-{i}_task-random' for s in (1,2,3) for i in (1,2)]
            assert all(p+'_emg.bdf' in {a['path'] for a in ent} for p in pres)
        else:
            for a in ent:
                p=a['path']
                if not p.startswith('sub-') or not p.endswith('_ieeg.eeg'):continue
                pre=p[:-len('_ieeg.eeg')];key=re.sub(r'_run-\d+$','',pre)
                if dataset=='nm000416-v270' and not re.search(r'task-complex(left|right)_run-',pre):continue
                groups.setdefault(key,[]).append(pre)
            pres=[sorted(g,key=lambda x:int(re.search(r'run-(\d+)',x)[1]))[1 if dataset=='nm000397-v250' else 0] for _,g in sorted(groups.items())]
            assert len(pres)==(12 if dataset=='nm000397-v250' else 28)
            assert not set(pres)&set(prior[dataset]['prefixes'])
            if dataset=='nm000416-v270':assert not set(pres)&set(json.loads((root/'selected-runs.json').read_text()))
        paths=['README.md','dataset_description.json']+[a['path'] for a in ent if any(a['path'].startswith(p+'_') for p in pres)]
        if dataset=='nm000397-v250':
            for p in pres:
                s,g,c,run=re.search(r'sub-([A-D])_task-(pinch|power)(executed|imagined)_run-(\d+)$',p).groups()
                mm=[a['path'] for a in ent if a['path'].endswith(f'/SLCData_Block{run}.mat') and 'Participant'+s in a['path'] and g in a['path'].lower() and c in a['path'].lower()]
                assert len(mm)==1,(p,mm);pairs[p]=mm[0];paths+=mm
            paths+=['code/b3w3_convert_murphy.py']
        out[dataset]={'prefixes':pres,'paths':sorted(set(paths)),'logs':pairs}
    return out
def fetch():
    plan=json.loads((ROOT/'docs/v300-selection.json').read_text());assert plan==selection()
    jobs=[]
    for d,p in plan.items():
        root=ROOT/'data'/d;man={a['path']:a for a in json.loads((root/'manifest-source.json').read_text())}
        jobs.extend((root,man[x]) for x in p['paths'])
    def get(job):
        root,a=job;p=root/'raw'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(a['url'],timeout=90) as r,p.with_suffix(p.suffix+'.part').open('wb') as f:
                        while True:
                            b=r.read(1024*1024)
                            if not b:break
                            f.write(b)
                    p.with_suffix(p.suffix+'.part').rename(p);break
                except Exception:
                    if attempt==2:raise
                    time.sleep(2)
        h=hashlib.sha1() if a['checksum_algorithm']=='git' else hashlib.sha256()
        if a['checksum_algorithm']=='git':h.update(b'blob '+str(p.stat().st_size).encode()+b'\0')
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        assert p.stat().st_size==a['size'] and h.hexdigest()==a['checksum'],a['path']
        return a['path'],a['size']
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        futures=[pool.submit(get,j) for j in sorted(jobs,key=lambda x:-x[1]['size'])]
        for i,f in enumerate(concurrent.futures.as_completed(futures)):print(i+1,*f.result(),flush=True)
    print('done',len(jobs),sum(a['size'] for _,a in jobs),flush=True)
if __name__=='__main__':fetch()
