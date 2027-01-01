"""Download only preselected v3.1 files, using full source hashes and range verification."""
import concurrent.futures as cf,hashlib,json,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/nm000108-v300'
def verify(path,a):
    if not path.is_file() or path.stat().st_size!=a['size']:return False
    h=hashlib.sha1() if a['checksum_algorithm']=='git' else hashlib.sha256()
    if a['checksum_algorithm']=='git':h.update(b'blob '+str(a['size']).encode()+b'\0')
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()==a['checksum']
def fetch(a,p,lo=None,hi=None):
    for _ in range(3):
        hdr=p.with_suffix(p.suffix+'.hdr')
        try:
            args=['curl','-fLsS','--connect-timeout','15','--max-time','80','-D',str(hdr),'-o',str(p)]
            if lo is not None:args+=['-r',f'{lo}-{hi}']
            subprocess.run(args+[a['url']],capture_output=True,check=True)
            if lo is not None:
                assert f'content-range: bytes {lo}-{hi}/{a["size"]}' in hdr.read_text(errors='replace').lower()
                assert p.stat().st_size==hi-lo+1
            else:assert verify(p,a)
            return True
        except (OSError,AssertionError,subprocess.SubprocessError):continue
    return False
def main():
    plan=json.loads((ROOT/'docs/v310-selection.json').read_text())
    entries={x['path']:x for x in json.loads((DATA/'manifest-source.json').read_text())}
    assets=[entries[x] for x in sorted(set(plan['prospective']['paths']),key=lambda x:(x.endswith('.bdf'),'task-mvc' in x,x))]
    outcomes={}
    with tempfile.TemporaryDirectory(dir=DATA,prefix='.v310-range-') as temp:
        tmp=Path(temp);jobs=[];chunks={};dest={}
        for k,a in enumerate(assets):
            p=DATA/'raw'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
            if verify(p,a):outcomes[a['path']]='verified_cached';continue
            dest[k]=(a,p);chunks[k]=[]
            if a['size']<8*1024**2:
                q=tmp/f'{k}-0';jobs.append((k,0,a,q,None,None));chunks[k].append(q)
            else:
                for i,lo in enumerate(range(0,a['size'],16*1024**2)):
                    hi=min(lo+16*1024**2,a['size'])-1;q=tmp/f'{k}-{i}'
                    jobs.append((k,i,a,q,lo,hi));chunks[k].append(q)
        def work(j):
            k,i,a,q,lo,hi=j;return k,i,fetch(a,q,lo,hi)
        finished={}
        with cf.ThreadPoolExecutor(16) as pool:
            for f in cf.as_completed([pool.submit(work,j) for j in jobs]):
                k,i,ok=f.result();finished[k,i]=ok
                print('transfer',dest[k][0]['path'],i,ok,flush=True)
                if not all((k,j) in finished for j in range(len(chunks[k]))):continue
                a,p=dest[k]
                if not all(finished[k,j] for j in range(len(chunks[k]))):outcomes[a['path']]='failed_range';continue
                q=tmp/f'assembled-{k}'
                with q.open('wb') as out:
                    for part in chunks[k]:
                        with part.open('rb') as f:
                            for b in iter(lambda:f.read(1048576),b''):out.write(b)
                if not verify(q,a):outcomes[a['path']]='failed_hash';continue
                os.replace(q,p);outcomes[a['path']]='verified_download';print('complete',a['path'],flush=True)
    print(json.dumps(outcomes,sort_keys=True),flush=True)
    # Snapshot before analysis, per-record complete source checks; no substitute.
    snapshot(plan,entries)
def snapshot(plan,entries):
    available={}
    for cohort in ('development','prospective'):
        pp=plan[cohort];ok=[];bad={};paths=[]
        for pre in pp['prefixes']:
            required=[x for x in pp['paths'] if x.startswith(pre+'_') or x in ('README.md','dataset_description.json')]
            missing=[x for x in required if not verify(DATA/'raw'/x,entries[x])]
            if missing:bad[pre]=missing
            else:ok.append(pre);paths+=required
        available[cohort]={'prefixes':ok,'unavailable':bad,'paths':sorted(set(paths))}
    p=ROOT/'results/v310-availability.json';assert not p.exists();p.write_text(json.dumps(available,indent=2)+'\n')
    print('availability',{k:(len(v['prefixes']),len(v['unavailable'])) for k,v in available.items()},flush=True)
if __name__=='__main__':main()
