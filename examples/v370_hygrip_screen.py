"""Metadata-only acquisition and explicit original-source failure record."""
import json, subprocess
from pathlib import Path
from neuroimplant.falcon_reference import digest
from v310_fetch import verify, ROOT
DST=ROOT/'data/hygrip-v370'
BASE='https://data.nemar.org/nm000799/v1.0.25/'
ORIG=('https://api.figshare.com/v2/articles/12383639/versions/3',
      'https://api.figshare.com/v2/articles/12383639',
      'https://figshare.com/articles/dataset/hygrip_h5/12383639',
      'https://doi.org/10.6084/m9.figshare.12383639.v3')
def fetch(url,p):
    p.parent.mkdir(parents=True,exist_ok=True)
    cp=subprocess.run(['curl','-LsS','--connect-timeout','5','--max-time','20','-w','%{http_code}','-o',str(p),url],capture_output=True,text=True)
    return {'http_status':cp.stdout,'curl_returncode':cp.returncode}
def main():
    meta=DST/'manifest-source.json';ret={'original':{},'derivative':{}}
    for i,url in enumerate(ORIG):
        p=DST/f'original-response-{i}.txt';z=fetch(url,p);ret['original'][url]=z
        # Only preserve actual successful JSON API metadata; errors are not dataset content.
        if z['http_status']!='200' or i>=2:p.unlink(missing_ok=True)
    z=fetch(BASE+'manifest.json',meta);ret['derivative']['manifest']=z
    if z['http_status']=='200':
        es={x['path']:x for x in json.loads(meta.read_text())}
        ret['derivative']['manifest_sha256']=digest(meta)
        ret['derivative']['asset_count']=len(es)
        names=['README.md','dataset_description.json']
        names += [p for p in es if p.startswith('sub-p001/') and p.endswith(('_channels.tsv','_eeg.json','_events.json','_events.tsv'))]
        ret['derivative']['metadata']={}
        for n in sorted(set(names)):
            a=es[n];p=DST/'metadata'/n
            result=fetch(a['url'],p)
            ret['derivative']['metadata'][n]=result|{'verified':verify(p,a)}
        ret['derivative']['possible_force_names']=[n for n in es if any(x in n.lower() for x in ('force','frc','target','grip_h5','.h5','.hdf'))]
    ret['original_signal_acquired']=False;ret['three_way_sync_verified']=False
    ret['status']='original_data_not_acquired_no_three_way_audit'
    (ROOT/'results/v370-hygrip-screen.json').write_text(json.dumps(ret,indent=2)+'\n')
    print(json.dumps(ret,indent=2))
if __name__=='__main__':main()
