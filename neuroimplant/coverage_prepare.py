"""New metadata-only AJILE participant expansion, v1.4.0."""
import argparse,json
from pathlib import Path
from . import active_prepare as ap,ecog_expand as ex,longitudinal_prepare as lp
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--exclude',nargs='*');p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.source:
        if a.lock.exists():raise ValueError('existing lock')
        if not a.exclude:raise ValueError('provide private prior-participant exclusion list')
        lock=ap.inventory(a.root,a.source,a.audit,a.exclude)
        lock['metadata_rule']='remaining previously unused AJILE participants meeting >=3 dates and >=24 clips/class/date with stable channel layout; lexical ties; source good channels only'
        lp.manifest(a.root,lock);print('metadata frozen',len(lock['subjects']),[len(x['days']) for x in lock['subjects']],flush=True)
        lock=ex.retrieve(a.root,lock);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(a.lock.read_text())
        if a.download:lock=ex.retrieve(a.root,lock)
    ap.prepare(a.root,a.output,lock,a.lock)
    m=json.loads((a.output/'manifest.json').read_text());m['dataset']='AJILE12-v140';lp.manifest(a.output,m)
if __name__=='__main__':main()
