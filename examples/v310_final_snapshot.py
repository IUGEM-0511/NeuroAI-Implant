"""Freeze final acquisition manifest after transport-only recovery."""
import argparse,json
from pathlib import Path
from v310_fetch import DATA,ROOT,verify
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert not a.output.exists()
    plan=json.loads((ROOT/'docs/v310-selection.json').read_text());entries={k['path']:k for k in json.loads((DATA/'manifest-source.json').read_text())}
    available={}
    for cohort in ('development','prospective'):
        pp=plan[cohort];ok=[];bad={};paths=[]
        for pre in pp['prefixes']:
            required=[x for x in pp['paths'] if x.startswith(pre+'_') or x in ('README.md','dataset_description.json')]
            missing=[x for x in required if not verify(DATA/'raw'/x,entries[x])]
            if missing:bad[pre]=missing
            else:ok.append(pre);paths+=required
        available[cohort]={'prefixes':ok,'unavailable':bad,'paths':sorted(set(paths))}
    a.output.write_text(json.dumps(available,indent=2)+'\n')
    print({k:(len(v['prefixes']),len(v['unavailable'])) for k,v in available.items()})
if __name__=='__main__':main()
