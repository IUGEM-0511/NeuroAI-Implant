"""Recover only missing verified byte ranges from a preserved partial acquisition."""
import concurrent.futures as cf,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from v310_fetch import ROOT
DIR=ROOT/'data/hygrip-v370';LOG=ROOT/'results/v370-hygrip-fetch.log'
def main():
    plan=json.loads((ROOT/'docs/v370-hygrip-selection.json').read_text())
    status=json.loads((ROOT/'results/v370-hygrip-acquisition.json').read_text())
    partial=DIR/'hygrip-resume.part';out=DIR/'hygrip.h5';size=plan['size']
    result={'source':plan,'verified':False,'first_pass_verified':status['verified']}
    if status['verified']:
        partial.unlink(missing_ok=True);result|=status
    else:
        assert partial.stat().st_size==size and not out.exists()
        a=json.loads((DIR/'original-response-0.txt').read_text());url=next(f['download_url'] for f in a['files'] if f['id']==plan['file_id'])
        ok=[]
        for l in LOG.read_text().splitlines():
            fields=l.split()
            if len(fields)==3 and fields[2]=='True':ok.append((int(fields[0]),int(fields[1])))
        holes=[];end=0
        for lo,hi in sorted(ok):
            if lo>end:holes.append((end,lo-1))
            end=max(end,hi+1)
        if end<size:holes.append((end,size-1))
        result['original_missing_ranges']=holes;print('holes',holes,flush=True)
        fd=os.open(partial,os.O_RDWR)
        try:
            with tempfile.TemporaryDirectory(dir=DIR,prefix='.resume-') as temp:
                def work(lo,hi):
                    q=Path(temp)/str(lo);hdr=q.with_suffix('.hdr')
                    for i in range(2):
                        p=subprocess.run(['curl','-fLsS','--connect-timeout','8','--max-time','35','-D',str(hdr),'-r',f'{lo}-{hi}','--max-filesize',str(hi-lo+1),'-o',str(q),url],capture_output=True)
                        if p.returncode==0 and q.is_file() and q.stat().st_size==hi-lo+1 and f'content-range: bytes {lo}-{hi}/{size}' in hdr.read_text(errors='replace').lower():
                            assert os.pwrite(fd,q.read_bytes(),lo)==hi-lo+1;q.unlink();hdr.unlink(missing_ok=True);return True
                        q.unlink(missing_ok=True);hdr.unlink(missing_ok=True)
                    return False
                def wave(ranges,step):
                    pending=[]
                    with cf.ThreadPoolExecutor(12) as pool:
                        jobs={pool.submit(work,i,min(i+step-1,hi)):(i,min(i+step-1,hi)) for lo,hi in ranges for i in range(lo,hi+1,step)}
                        for task in cf.as_completed(jobs):
                            lo,hi=jobs[task];v=task.result();print(lo,hi,v,flush=True)
                            if not v:pending.append((lo,hi))
                    return pending
                bad=wave(holes,4*1024**2)
                if bad:bad=wave(bad,1024**2)
            result['failed_ranges']=bad
            os.fsync(fd)
        finally:os.close(fd)
        if not bad:
            md5=hashlib.md5();sha=hashlib.sha256()
            with partial.open('rb') as f:
                for b in iter(lambda:f.read(8*1024**2),b''):md5.update(b);sha.update(b)
            result['computed_md5']=md5.hexdigest();result['sha256']=sha.hexdigest()
            if result['computed_md5']==plan['md5']:
                os.replace(partial,out);result['verified']=True
    (ROOT/'results/v370-hygrip-resume-acquisition.json').write_text(json.dumps(result,indent=2)+'\n')
    print('verified',result['verified'],flush=True)
if __name__=='__main__':main()
