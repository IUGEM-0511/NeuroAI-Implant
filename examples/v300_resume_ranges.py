"""Transfer-only recovery for frozen large files; verify complete SHA256."""
import concurrent.futures as cf,hashlib,json,re,subprocess,tempfile,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(dataset):
    root=ROOT/'data'/dataset;plan=json.loads((ROOT/'docs/v300-selection.json').read_text())[dataset]
    entries={x['path']:x for x in json.loads((root/'manifest-source.json').read_text())}
    files=[entries[x] for x in plan['paths'] if x.endswith(('.bdf','.eeg'))]
    with tempfile.TemporaryDirectory(dir=root,prefix='.range-') as temp:
        tmp=Path(temp);jobs=[];todo=[]
        for k,a in enumerate(files):
            dst=root/'raw'/a['path']
            if dst.exists():continue
            todo.append((k,a,dst));chunk=16*1024*1024
            for i,start in enumerate(range(0,a['size'],chunk)):
                end=min(start+chunk,a['size'])-1;jobs.append((k,i,a,start,end,tmp/f'{k}-{i}.bin'))
        def fetch(j):
            k,i,a,lo,hi,out=j;hdr=out.with_suffix('.hdr')
            for attempt in range(3):
                try:
                    p=subprocess.run(['curl','-fLsS','--max-time','65','--retry','0','-r',f'{lo}-{hi}','-D',str(hdr),'-o',str(out),a['url']],capture_output=True,check=True)
                    h=hdr.read_text(errors='replace').lower()
                    assert f'content-range: bytes {lo}-{hi}/{a["size"]}' in h and out.stat().st_size==hi-lo+1
                    return k,i,out
                except Exception:
                    if attempt==2:raise
        with cf.ThreadPoolExecutor(10) as pool:
            fut=[pool.submit(fetch,j) for j in jobs];parts={}
            for f in cf.as_completed(fut):
                k,i,p=f.result();parts[k,i]=p;print('verified range',k,i,p.stat().st_size,flush=True)
        for k,a,dst in todo:
            dst.parent.mkdir(parents=True,exist_ok=True);p=dst.with_suffix(dst.suffix+'.range')
            h=hashlib.sha256()
            with p.open('wb') as out:
                for i in sorted(i for kk,i in parts if kk==k):
                    with parts[k,i].open('rb') as f:
                        for b in iter(lambda:f.read(1048576),b''):out.write(b);h.update(b)
            assert p.stat().st_size==a['size'] and h.hexdigest()==a['checksum'];os.replace(p,dst);print('full SHA256 verified',a['path'],flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1] if len(sys.argv)>1 else 'nm000108-v300')
