"""Acquisition-only fallback for an incomplete final range; never reads physiology."""
import concurrent.futures as cf,json,os,subprocess,tempfile
from pathlib import Path
from v310_fetch import DATA,ROOT,verify
def run():
    p=json.loads((ROOT/'docs/v310-selection.json').read_text())
    es={a['path']:a for a in json.loads((DATA/'manifest-source.json').read_text())}
    assets=[es[x] for x in sorted(set(p['prospective']['paths']),key=lambda x:(x.endswith('.bdf'),'task-mvc' in x,x))]
    previous=next(DATA.glob('.v310-range-*'),None)
    rescue=next(DATA.glob('.v310-rescue-*'),None)
    if not previous:return
    complete=set()
    for l in (ROOT/'results/v310-acquisition.log').read_text().splitlines():
        if l.startswith('transfer ') and l.endswith(' True'):
            _,name,i,_=l.split();complete.add((name,int(i)))
    resc=set()
    for l in (ROOT/'results/v310-recovery.log').read_text().splitlines():
        if l.startswith('rescue ') and l.endswith(' True'):
            _,name,lo,hi,_=l.split();resc.add((name,int(lo),int(hi)))
    with tempfile.TemporaryDirectory(dir=DATA,prefix='.v310-tail-') as t:
        tmp=Path(t);parts={};targets={};jobs=[]
        for k,a in enumerate(assets):
            dst=DATA/'raw'/a['path']
            if verify(dst,a) or not a['path'].endswith('.bdf'):continue
            targets[k]=(a,dst);parts[k]=[]
            for i,lo in enumerate(range(0,a['size'],16*1024**2)):
                hi=min(lo+16*1024**2,a['size'])-1
                source=previous/f'{k}-{i}'
                if (a['path'],i) in complete and source.exists() and source.stat().st_size==hi-lo+1:
                    q=tmp/f'{k}-{lo}';os.link(source,q);parts[k].append(q);continue
                for x in range(lo,hi+1,4*1024**2):
                    y=min(x+4*1024**2-1,hi);source=rescue/f'{k}-{x}' if rescue else None
                    if source and (a['path'],x,y) in resc and source.exists() and source.stat().st_size==y-x+1:
                        q=tmp/f'{k}-{x}';os.link(source,q);parts[k].append(q);continue
                    for u in range(x,y+1,256*1024):
                        v=min(u+256*1024-1,y);q=tmp/f'{k}-{u}';parts[k].append(q);jobs.append((a,q,u,v))
        def work(job):
            a,q,u,v=job
            for i in range(3):
                try:
                    hdr=q.with_suffix('.hdr');uri=a['url']+f'?tail-recovery={u}-{v}-{i}'
                    subprocess.run(['curl','-fLsS','--connect-timeout','10','--max-time','35','-r',f'{u}-{v}','-D',str(hdr),'-o',str(q),uri],capture_output=True,check=True)
                    assert f'content-range: bytes {u}-{v}/{a["size"]}' in hdr.read_text(errors='replace').lower() and q.stat().st_size==v-u+1
                    print('tail piece',a['path'],u,v,True,flush=True);return
                except (AssertionError,OSError,subprocess.SubprocessError):continue
            print('tail piece',a['path'],u,v,False,flush=True)
        with cf.ThreadPoolExecutor(12) as ex:list(ex.map(work,jobs))
        for k,(a,dst) in targets.items():
            if verify(dst,a):continue
            q=tmp/f'assembled-{k}'
            try:
                with q.open('wb') as out:
                    for part in parts[k]:
                        with part.open('rb') as f:
                            while chunk:=f.read(1048576):out.write(chunk)
                assert verify(q,a);os.replace(q,dst);print('full verified',a['path'],flush=True)
            except (AssertionError,OSError):print('unavailable',a['path'],flush=True)
if __name__=='__main__':run()
