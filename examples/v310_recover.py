"""Acquisition-only range rescue; source identity still verified by complete hash."""
import concurrent.futures as cf,json,os,subprocess,tempfile
from pathlib import Path
from v310_fetch import DATA,ROOT,verify
def run():
    plan=json.loads((ROOT/'docs/v310-selection.json').read_text())
    es={a['path']:a for a in json.loads((DATA/'manifest-source.json').read_text())}
    assets=[es[x] for x in sorted(set(plan['prospective']['paths']),key=lambda x:(x.endswith('.bdf'),'task-mvc' in x,x))]
    previous=next(DATA.glob('.v310-range-*'),None)
    complete=set()
    log=ROOT/'results/v310-acquisition.log'
    if log.exists():
        for l in log.read_text().splitlines():
            if l.startswith('transfer ') and l.endswith(' True'):
                _,p,i,_=l.split();complete.add((p,int(i)))
    with tempfile.TemporaryDirectory(dir=DATA,prefix='.v310-rescue-') as temp:
        tmp=Path(temp);jobs=[];parts={};pending={}
        for k,a in enumerate(assets):
            dst=DATA/'raw'/a['path']
            if verify(dst,a) or not a['path'].endswith('.bdf'):continue
            pending[k]=(a,dst);parts[k]=[]
            for j,lo in enumerate(range(0,a['size'],16*1024**2)):
                hi=min(lo+16*1024**2,a['size'])-1
                src=previous/f'{k}-{j}' if previous else None
                if src and (a['path'],j) in complete and src.exists() and src.stat().st_size==hi-lo+1:
                    q=tmp/f'{k}-{lo}';os.link(src,q);parts[k].append(q);continue
                for start in range(lo,hi+1,4*1024**2):
                    end=min(start+4*1024**2-1,hi);q=tmp/f'{k}-{start}';jobs.append((a,q,start,end));parts[k].append(q)
        def work(job):
            a,q,lo,hi=job
            for retry in range(3):
                hdr=q.with_suffix('.hdr')
                # Cache-busting query is transport-only; exact range/full-file checks required.
                uri=a['url']+f'?range-recovery={lo}-{hi}-{retry}'
                try:
                    subprocess.run(['curl','-fLsS','--connect-timeout','15','--max-time','65','-r',f'{lo}-{hi}','-D',str(hdr),'-o',str(q),uri],capture_output=True,check=True)
                    assert f'content-range: bytes {lo}-{hi}/{a["size"]}' in hdr.read_text(errors='replace').lower() and q.stat().st_size==hi-lo+1
                    print('rescue',a['path'],lo,hi,True,flush=True);return
                except (OSError,AssertionError,subprocess.SubprocessError):continue
            print('rescue',a['path'],lo,hi,False,flush=True)
        with cf.ThreadPoolExecutor(12) as ex:list(ex.map(work,jobs))
        for k,(a,dst) in pending.items():
            if verify(dst,a):continue
            try:
                q=tmp/f'assembled-{k}'
                with q.open('wb') as out:
                    for p in parts[k]:
                        with p.open('rb') as f:
                            for x in iter(lambda:f.read(1048576),b''):out.write(x)
                assert verify(q,a);os.replace(q,dst);print('full verified',a['path'],flush=True)
            except (AssertionError,OSError):print('unavailable',a['path'],flush=True)
if __name__=='__main__':run()
