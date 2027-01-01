"""Download only source metadata for the separate cross-apparatus candidate."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DST=ROOT/'data/nm000979-v320-metadata'
EXPECTED='736cba376285a6b4c6fba6843e72aaab37f4b74f654dde73addecb77f4c6a3a0'
NAMES=('README.md','dataset_description.json',
       'sub-01/eeg/sub-01_task-graspandlift_run-01_channels.tsv',
       'sub-01/eeg/sub-01_task-graspandlift_run-01_eeg.json',
       'sub-01/eeg/sub-01_task-graspandlift_run-01_events.json')
def fetch(url,p):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():subprocess.run(['curl','-fLsS','--connect-timeout','10','--max-time','30',url,'-o',str(p)],check=True)
def main():
    mf=DST/'manifest-source.json'
    fetch('https://data.nemar.org/nm000979/v1.0.9/manifest.json',mf)
    assert hashlib.sha256(mf.read_bytes()).hexdigest()==EXPECTED
    es={a['path']:a for a in json.loads(mf.read_text())}
    for n in NAMES:
        a=es[n];p=DST/n;fetch(a['url'],p);h=hashlib.sha1() if a['checksum_algorithm']=='git' else hashlib.sha256()
        if a['checksum_algorithm']=='git':h.update(b'blob '+str(a['size']).encode()+b'\0')
        h.update(p.read_bytes());assert p.stat().st_size==a['size'] and h.hexdigest()==a['checksum']
        print('verified metadata',n)
if __name__=='__main__':main()
