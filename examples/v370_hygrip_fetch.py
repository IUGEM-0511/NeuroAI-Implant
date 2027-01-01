"""Full original Figshare HDF5 with verified ranges then published full MD5."""
import concurrent.futures as cf,hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
from v310_fetch import ROOT
ROOT_DATA=ROOT/'data/hygrip-v370'
PLAN=ROOT/'docs/v370-hygrip-selection.json'
def main():
    s=json.loads(PLAN.read_text());a=json.loads((ROOT_DATA/'original-response-0.txt').read_text())
    f=next(x for x in a['files'] if x['id']==s['file_id'])
    assert a['doi']==s['doi'] and f['size']==s['size'] and f['computed_md5']==s['md5'] and f['supplied_md5']==s['md5']
    size=s['size'];out=ROOT_DATA/'hygrip.h5';tmp=ROOT_DATA/'hygrip.h5.part'
    assert not out.exists() and not tmp.exists() and shutil.disk_usage(ROOT_DATA).free>size+800*1024**2
    fd=os.open(tmp,os.O_RDWR|os.O_CREAT|os.O_EXCL,0o600);os.ftruncate(fd,size)
    status={'source':s,'range_size':64*1024**2,'verified':False}
    try:
        with tempfile.TemporaryDirectory(dir=ROOT_DATA,prefix='.ranges-') as d:
            def work(lo,hi):
                for attempt in range(3):
                    p=Path(d)/str(lo);hdr=p.with_suffix('.hdr')
                    cmd=['curl','-fLsS','--connect-timeout','12','--max-time','80','-D',str(hdr),'-r',f'{lo}-{hi}','--max-filesize',str(hi-lo+1),'-o',str(p),f['download_url']]
                    cp=subprocess.run(cmd,capture_output=True)
                    if cp.returncode==0 and p.is_file() and p.stat().st_size==hi-lo+1 and f'content-range: bytes {lo}-{hi}/{size}' in hdr.read_text(errors='replace').lower():
                        off=lo
                        with p.open('rb') as src:
                            for z in iter(lambda:src.read(1024**2),b''):
                                assert os.pwrite(fd,z,off)==len(z);off+=len(z)
                        p.unlink();hdr.unlink(missing_ok=True);return True
                    p.unlink(missing_ok=True);hdr.unlink(missing_ok=True)
                return False
            def wave(ranges):
                pending=[]
                with cf.ThreadPoolExecutor(max_workers=8) as pool:
                    jobs={pool.submit(work,a,b):(a,b) for a,b in ranges}
                    for task in cf.as_completed(jobs):
                        lo,hi=jobs[task];ok=task.result();print(lo,hi,ok,flush=True)
                        if not ok:pending.append((lo,hi))
                return pending
            q=64*1024**2
            bad=wave([(lo,min(lo+q-1,size-1)) for lo in range(0,size,q)])
            if bad:
                q=16*1024**2;bad=wave([(i,min(i+q-1,hi)) for lo,hi in bad for i in range(lo,hi+1,q)])
        status['failed_ranges']=bad
        os.fsync(fd);os.close(fd);fd=-1
        if not bad:
            h=hashlib.md5();sha=hashlib.sha256()
            with tmp.open('rb') as src:
                for z in iter(lambda:src.read(8*1024**2),b''):h.update(z);sha.update(z)
            status['computed_md5']=h.hexdigest();status['sha256']=sha.hexdigest()
            if h.hexdigest()==s['md5'] and tmp.stat().st_size==size:
                os.replace(tmp,out);status['verified']=True
    finally:
        if fd>=0:os.close(fd)
        if not status['verified']:tmp.unlink(missing_ok=True)
        (ROOT/'results/v370-hygrip-acquisition.json').write_text(json.dumps(status,indent=2)+'\n')
    print(status['verified'],flush=True)
if __name__=='__main__':main()
