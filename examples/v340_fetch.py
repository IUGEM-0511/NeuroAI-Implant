"""Acquire only the presealed WAY cohort, full hash verification."""
import json, shutil
from pathlib import Path
import v320_fetch as f
from v310_fetch import verify, ROOT
DATA=ROOT/'data/nm000979-v340'
def main():
    DATA.mkdir(exist_ok=True)
    source=ROOT/'data/nm000979-v320-metadata'
    shutil.copyfile(source/'manifest-source.json',DATA/'manifest-source.json')
    plan=json.loads((ROOT/'docs/v340-selection.json').read_text())
    from neuroimplant.falcon_reference import digest
    assert digest(DATA/'manifest-source.json')==plan['manifest_sha256']
    # Reuse verified transfer with its 8MiB and smaller range fallback.
    f.DATA=DATA
    # Reuse transport implementation with an explicitly local wrapper (no modification of prior source).
    import concurrent.futures as cf, tempfile, os
    es={a['path']:a for a in json.loads((DATA/'manifest-source.json').read_text())}
    assets=[es[x] for x in plan['paths']]
    with tempfile.TemporaryDirectory(dir=DATA,prefix='.v340-') as t:
        tmp=Path(t);jobs=[];pieces={};target={}
        for k,a in enumerate(assets):
            p=DATA/'raw'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
            if verify(p,a):continue
            if verify(source/a['path'],a):shutil.copyfile(source/a['path'],p);continue
            target[k]=(a,p);pieces[k]={}
            if a['size']<8*1024**2:jobs.append((k,None,None,0))
            else:
                for lo in range(0,a['size'],8*1024**2):jobs.append((k,lo,min(lo+8*1024**2-1,a['size']-1),0))
        def wave(jobs):
            def task(j):
                k,lo,hi,n=j;p=tmp/f'{k}-{lo}-{hi}-{n}'
                return j,p,f.get(target[k][0],p,lo,hi,n)
            bad=[]
            with cf.ThreadPoolExecutor(18) as pool:
                for future in cf.as_completed([pool.submit(task,j) for j in jobs]):
                    (k,lo,hi,n),p,ok=future.result()
                    if ok:pieces[k][lo]=p
                    else:bad.append((k,lo,hi,n))
                    print('range',target[k][0]['path'],lo,hi,n,ok,flush=True)
            return bad
        pending=wave(jobs)
        for nonce,step in [(1,1024**2),(2,256*1024),(3,256*1024)]:
            if not pending:break
            jobs=[]
            for k,lo,hi,_ in pending:
                if lo is None:jobs.append((k,None,None,nonce));continue
                for start in range(lo,hi+1,step):jobs.append((k,start,min(start+step-1,hi),nonce))
            pending=wave(jobs)
        bad={k for k,_,_,_ in pending}
        for k,(a,d) in target.items():
            if k in bad:continue
            q=tmp/f'final-{k}'
            with q.open('wb') as out:
                for _,p in sorted(pieces[k].items(),key=lambda x:-1 if x[0] is None else x[0]):
                    with p.open('rb') as src:shutil.copyfileobj(src,out,1048576)
            if verify(q,a):os.replace(q,d);print('verified',a['path'],flush=True)
            else:print('hash_failure',a['path'],flush=True)
    out={x:verify(DATA/'raw'/x,es[x]) for x in plan['paths']}
    p=ROOT/'results/v340-availability.json';assert not p.exists()
    p.write_text(json.dumps(out,indent=2)+'\n');print('available',sum(out.values()),'/',len(out),flush=True)
if __name__=='__main__':main()
