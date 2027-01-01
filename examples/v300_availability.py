"""Freeze acquisition-only availability; never examine signal values or substitute records."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def snapshot():
    plan=json.loads((ROOT/'docs/v300-selection.json').read_text());out={}
    for d,p in plan.items():
        root=ROOT/'data'/d;entries={a['path']:a for a in json.loads((root/'manifest-source.json').read_text())}
        globals=[x for x in p['paths'] if not any(x.startswith(pre+'_') for pre in p['prefixes']) and x not in p['logs'].values()]
        ready=lambda x:(root/'raw'/x).is_file() and (root/'raw'/x).stat().st_size==entries[x]['size']
        ok=[];bad={};paths=list(globals);logs={}
        for pre in p['prefixes']:
            pp=[x for x in p['paths'] if x.startswith(pre+'_')]
            if pre in p['logs']:pp.append(p['logs'][pre])
            fail=[x for x in pp+globals if not ready(x)]
            if fail:bad[pre]=fail;continue
            ok.append(pre);paths+=pp
            if pre in p['logs']:logs[pre]=p['logs'][pre]
        out[d]={'prefixes':ok,'paths':sorted(set(x for x in paths if ready(x))),'logs':logs,'unavailable':bad,'selected':len(p['prefixes'])}
    return out
if __name__=='__main__':
    p=ROOT/'results/v300-availability.json';assert not p.exists();p.write_text(json.dumps(snapshot(),indent=2)+'\n')
