"""Inventory verified original HDF5 metadata, development participants only."""
from pathlib import Path
import argparse,json
import numpy as np
from v310_fetch import ROOT
def jsonable(x):
    if isinstance(x,bytes):return x.decode(errors='replace')
    if isinstance(x,np.ndarray):return jsonable(x.tolist())
    if isinstance(x,np.generic):return jsonable(x.item())
    if isinstance(x,(list,tuple)):return [jsonable(a) for a in x]
    if isinstance(x,(str,int,float,bool)) or x is None:return x
    return str(x)
def main():
    import h5py
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();assert not a.output.exists()
    s=json.loads((ROOT/'docs/v370-hygrip-selection.json').read_text());v=json.loads((ROOT/'results/v370-hygrip-final-acquisition.json').read_text())
    p=ROOT/'data/hygrip-v370/hygrip.h5';assert v['verified'] and v['computed_md5']==s['md5'] and p.stat().st_size==s['size']
    with h5py.File(p,'r') as f:
        result={'root_attributes':{k:jsonable(v) for k,v in f.attrs.items()},'groups':sorted(f.keys()),'development':{}}
        for sub in s['schema_development']:
            group=f[sub];entries={}
            def collect(n,obj):
                entries[n]={'type':type(obj).__name__,'shape':list(obj.shape) if isinstance(obj,h5py.Dataset) else None,
                            'dtype':str(obj.dtype) if isinstance(obj,h5py.Dataset) else None,
                            'attributes':{k:jsonable(v) for k,v in obj.attrs.items()}}
            group.visititems(collect)
            result['development'][sub]=entries
        a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
