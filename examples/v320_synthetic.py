"""Prespecified identifiability/causality stress tests; constructed data, not human results."""
import json,argparse
from collections import Counter
from pathlib import Path
import numpy as np
from neuroimplant.segmented_evidence import VIEWS,segmented_stream
def anchor():
    return {k:{n:np.full(4,v) for n,v in [('median',1.),('q75',1.2),('q95',1.5),('high',2.)]} for k in VIEWS}
def run(name,v,force,stable,qualified):
    n=24;idx=np.arange(n)*1024;idx[8:]+=2048;idx[16:]+=2048
    data={'index':idx,'features':{k:np.full((n,5,4),v) for k in VIEWS},'force':np.array([force]*n),'stable':np.full(n,stable)}
    rows,blocks=segmented_stream(data,np.ones(n,bool),anchor(),qualified)
    return {'scenario':name,'windows':len(rows),'status':dict(Counter(x['reference'] for x in rows)),'states':dict(Counter(x['state'] for x in rows)),
            'blocks':dict(Counter(x['event'] for x in blocks)),'promotions':sum(x['promotion'] for x in blocks)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert not a.output.exists()
    rows=[run('coherent_quiet',.96,'quiet',True,False),run('missing_force',1.4,'unknown',False,True),
          run('multiplicative_gain_shift',1.4,'quiet',True,True),run('same_observations_actual_activation',1.4,'quiet',True,True),
          run('positive_force_active',3.,'stronger',False,False)]
    assert rows[0]['promotions']==1
    assert rows[1]['blocks']=={'insufficient_external':6}
    assert rows[2]['blocks']==rows[3]['blocks'] and rows[2]['status']==rows[3]['status']
    assert rows[4]['states']=={'provisional_strong':24}
    a.output.write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
