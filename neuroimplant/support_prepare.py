"""Metadata-selected lower-coverage AJILE auxiliary cohort; no raw data redistribution."""
import argparse,json
from pathlib import Path
from . import active_prepare as ap,ecog_expand as ex,fewshot_prepare as fp,longitudinal_prepare as lp
MINIMUM=12

def inventory(root,source,audit,excluded):
    # The eligibility and clip count are frozen before access to neural signals.
    old=fp.N
    try:
        fp.N=MINIMUM
        lock=ap.inventory(root,source,audit,excluded)
    finally:
        fp.N=old
    lock['metadata_rule']='unused AJILE participants with >=3 dates, >=12 clips/class/date, stable layout; source good channels only; low-coverage auxiliary'
    return lock

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--exclude',nargs='*');p.add_argument('--download',action='store_true');a=p.parse_args()
    if a.source:
        if a.lock.exists() or not a.audit or not a.exclude:raise ValueError('require new lock, metadata audit and prior exclusions')
        lock=inventory(a.root,a.source,a.audit,a.exclude);lp.manifest(a.root,lock)
        print('metadata frozen',len(lock['subjects']),[len(x['days']) for x in lock['subjects']],flush=True)
        lock=ex.retrieve(a.root,lock);a.lock.write_text(json.dumps(lock,indent=2)+'\n')
    else:
        lock=json.loads(a.lock.read_text())
        if a.download:lock=ex.retrieve(a.root,lock)
    ap.prepare(a.root,a.output,lock,a.lock)
    m=json.loads((a.output/'manifest.json').read_text());m['dataset']='AJILE12-v150';lp.manifest(a.output,m)
if __name__=='__main__':main()
