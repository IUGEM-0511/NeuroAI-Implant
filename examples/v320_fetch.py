"""Prospectively pinned source acquisition; range fallback and full-file verification."""
import concurrent.futures as cf,json,os,subprocess,tempfile
from pathlib import Path
from v310_fetch import DATA,ROOT,verify
def get(a,p,lo,hi,nonce):
    h=p.with_suffix('.hdr')
    try:
        args=['curl','-fLsS','--connect-timeout','10','--max-time','35','-D',str(h),'-o',str(p)]
        if lo is not None:args+=['-r',f'{lo}-{hi}']
        uri=a['url']+(f'?v320-range={lo}-{hi}-{nonce}' if lo is not None and nonce else '')
        subprocess.run(args+[uri],capture_output=True,check=True)
        if lo is None:return verify(p,a)
        return (f'content-range: bytes {lo}-{hi}/{a["size"]}' in h.read_text(errors='replace').lower() and p.stat().st_size==hi-lo+1)
    except (OSError,subprocess.SubprocessError):return False
def snapshot(plan,es):
    av={}
    for cohort in ('development','prospective'):
        pp=plan[cohort];ok=[];bad={};paths=[]
        for pre in pp['prefixes']:
            req=[x for x in pp['paths'] if x.startswith(pre+'_') or x in ('README.md','dataset_description.json')]
            miss=[x for x in req if not verify(DATA/'raw'/x,es[x])]
            if miss:bad[pre]=miss
            else:ok.append(pre);paths+=req
        av[cohort]={'prefixes':ok,'unavailable':bad,'paths':sorted(set(paths))}
    p=ROOT/'results/v320-availability.json';assert not p.exists()
    p.write_text(json.dumps(av,indent=2)+'\n')
    print('snapshot',{k:(len(v['prefixes']),len(v['unavailable'])) for k,v in av.items()},flush=True)
def main():
    plan=json.loads((ROOT/'docs/v320-selection.json').read_text())
    es={a['path']:a for a in json.loads((DATA/'manifest-source.json').read_text())}
    assets=[es[x] for x in sorted(set(plan['prospective']['paths']),key=lambda p:(p.endswith('.bdf'),'task-mvc' in p,p))]
    target={};pieces={}
    with tempfile.TemporaryDirectory(dir=DATA,prefix='.v320-') as t:
        tmp=Path(t);jobs=[]
        for k,a in enumerate(assets):
            dest=DATA/'raw'/a['path'];dest.parent.mkdir(parents=True,exist_ok=True)
            if verify(dest,a):continue
            target[k]=(a,dest);pieces[k]={}
            if a['size']<8*1024**2:jobs.append((k,None,None,0))
            else:
                for lo in range(0,a['size'],8*1024**2):jobs.append((k,lo,min(lo+8*1024**2-1,a['size']-1),0))
        def wave(jobs):
            bad=[]
            def work(j):
                k,lo,hi,nonce=j;a,d=target[k];p=tmp/f'{k}-{lo}-{hi}-{nonce}'
                return j,p,get(a,p,lo,hi,nonce)
            with cf.ThreadPoolExecutor(18) as pool:
                for f in cf.as_completed([pool.submit(work,j) for j in jobs]):
                    (k,lo,hi,nonce),p,ok=f.result()
                    if ok:pieces[k][lo]=p
                    else:bad.append((k,lo,hi,nonce))
                    print('range',target[k][0]['path'],lo,hi,nonce,ok,flush=True)
            return bad
        pending=wave(jobs)
        for nonce,step in [(1,1024**2),(2,256*1024),(3,256*1024)]:
            jobs=[]
            for k,lo,hi,_ in pending:
                if lo is None:jobs.append((k,None,None,nonce));continue
                for start in range(lo,hi+1,step):jobs.append((k,start,min(start+step-1,hi),nonce))
            pending=wave(jobs)
            if not pending:break
        bad={k for k,_,_,_ in pending}
        for k,(a,d) in target.items():
            if k in bad:print('unavailable',a['path'],flush=True);continue
            q=tmp/f'final-{k}'
            with q.open('wb') as out:
                for _,p in sorted(pieces[k].items(),key=lambda x:-1 if x[0] is None else x[0]):
                    with p.open('rb') as src:
                        while block:=src.read(1048576):out.write(block)
            if verify(q,a):os.replace(q,d);print('full verified',a['path'],flush=True)
            else:print('failed full hash',a['path'],flush=True)
    snapshot(plan,es)
if __name__=='__main__':main()
