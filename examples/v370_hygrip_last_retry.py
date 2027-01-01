"""One bounded retry of residual source ranges after earlier range recovery."""
import concurrent.futures as cf,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from v310_fetch import ROOT
DIR=ROOT/'data/hygrip-v370'
def main():
    src=json.loads((ROOT/'results/v370-hygrip-resume-acquisition.json').read_text())
    out=ROOT/'results/v370-hygrip-final-acquisition.json'
    if src['verified']:out.write_text(json.dumps(src,indent=2)+'\n');return
    result=src.copy();s=src['source'];size=s['size'];partial=DIR/'hygrip-resume.part';assert partial.stat().st_size==size
    f=next(x for x in json.loads((DIR/'original-response-0.txt').read_text())['files'] if x['id']==s['file_id'])
    ranges=src.get('failed_ranges',[]);result['pre_last_retry_failed_ranges']=ranges
    fd=os.open(partial,os.O_RDWR)
    try:
        with tempfile.TemporaryDirectory(dir=DIR,prefix='.last-') as d:
            def task(lo,hi):
                p=Path(d)/str(lo);hdr=p.with_suffix('.hdr')
                # Fresh public source request; no reuse of expired signed redirects.
                url=f['download_url']+f'?download=1&range_request={lo}-{hi}'
                cp=subprocess.run(['curl','-fLsS','--connect-timeout','8','--max-time','20','-D',str(hdr),'-r',f'{lo}-{hi}','--max-filesize',str(hi-lo+1),'-o',str(p),url],capture_output=True)
                if cp.returncode==0 and p.is_file() and p.stat().st_size==hi-lo+1 and f'content-range: bytes {lo}-{hi}/{size}' in hdr.read_text(errors='replace').lower():
                    assert os.pwrite(fd,p.read_bytes(),lo)==hi-lo+1;return True
                return False
            bad=[]
            with cf.ThreadPoolExecutor(12) as pool:
                jobs={pool.submit(task,lo,hi):(lo,hi) for lo,hi in ranges}
                for future in cf.as_completed(jobs):
                    lo,hi=jobs[future];ok=future.result();print(lo,hi,ok,flush=True)
                    if not ok:bad.append((lo,hi))
        os.fsync(fd)
    finally:os.close(fd)
    result['failed_ranges']=bad
    if not bad:
        md5=hashlib.md5();sha=hashlib.sha256()
        with partial.open('rb') as fp:
            for x in iter(lambda:fp.read(8*1024**2),b''):md5.update(x);sha.update(x)
        result['computed_md5']=md5.hexdigest();result['sha256']=sha.hexdigest()
        if result['computed_md5']==s['md5']:
            os.replace(partial,DIR/'hygrip.h5');result['verified']=True
    out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
