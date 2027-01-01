"""Retrieve only the preregistered 42 nm000416 runs, verify pinned checksums."""
import json,hashlib,urllib.request,concurrent.futures,time
from pathlib import Path
root=Path('data/nm000416-v270');ent=json.loads((root/'manifest-source.json').read_text());sel=json.loads((root/'selected-runs.json').read_text());assert len(sel)==42
jobs=[a for a in ent if a['path'] in ('README.md','dataset_description.json') or any(a['path'].startswith(v+'_') for v in sel)]
assert len(jobs)==212 and sum(a['path'].endswith('.eeg') for a in jobs)==42
def get(a):
 p=root/'raw'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  for attempt in range(3):
   try:
    with urllib.request.urlopen(a['url'],timeout=45) as r:b=r.read()
    tmp=p.with_suffix(p.suffix+'.partial');tmp.write_bytes(b);tmp.rename(p);break
   except Exception:
    if attempt==2:raise
    time.sleep(2)
 b=p.read_bytes()
 h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() if a['checksum_algorithm']=='git' else hashlib.sha256(b).hexdigest()
 assert len(b)==a['size'] and h==a['checksum'],a['path']
 return a['path']
with concurrent.futures.ThreadPoolExecutor(12) as pool:
 for i,p in enumerate(pool.map(get,jobs)):print(i+1,'verified',p,flush=True)
print('done',len(jobs),sum(a['size'] for a in jobs),flush=True)
