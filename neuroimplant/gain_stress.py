"""Matched offline gain perturbation in real held-out EMG SD features."""
import numpy as np
from . import way_physiology as w
from .reference_recovery import paired_stream
from .window_recovery import candidate_stream
MODES=('permanent','block','window')
SCENARIOS=(('sham_transient',1.,False),('sham_persistent',1.,True),('up_transient',2.,False),
           ('down_transient',.5,False),('up_persistent',2.,True),('down_persistent',.5,True))

def target_stream(features,idx,seg,eligible,ref,gain):
    x={'full':np.asarray(features,float).reshape(-1,5,1)*np.asarray(gain,float)[:,None,None]}
    a,b,ab,bb=paired_stream(x,idx,seg,eligible,[ref],[True],w.STEP,w.FS)
    c,cb=candidate_stream(x,idx,seg,eligible,[ref],[True],w.STEP,w.FS)
    return dict(zip(MODES,[(a,ab),(b,bb),(c,cb)]))

def event_seq(blocks):
    out=[]
    for b in blocks:
        if 'before' not in b:continue
        old=b['before'][0];new=b['after'][0]
        if old!=new:out.append({'sample':int(b['end']+w.STEP),'kind':'alert' if new else 'release'})
    return out

def metrics(rows,blocks,idx,eligible,affected,pre,post,on,off,other,rest):
    if not affected.any():return {'status':'no_exposure'},{}
    ix=np.flatnonzero(affected);first=int(ix[0])
    events=event_seq(blocks);prealert=bool(rows[first]['alert'][0])
    incident=[e['sample'] for e in events if e['kind']=='alert' and on<e['sample']<=off]
    releases=[e['sample'] for e in events if e['kind']=='release' and on<e['sample']<=off]
    after=[e['sample'] for e in events if e['kind']=='release' and e['sample']>off]
    hasclean=bool(post.any());at_offset=bool(rows[np.flatnonzero(post)[0]]['alert'][0]) if hasclean else None
    det=not prealert and bool(incident)
    qualblocks=0
    for b in blocks:
        if 'partial' in b:continue
        mask=(idx>=b['start'])&(idx<=b['end'])
        if int(mask.sum())==4 and affected[mask].all() and int(eligible[mask].sum())>=2:qualblocks+=1
    fixed=np.array([r['fixed'] for r in rows],bool);ord=np.array([r['local'] for r in rows],bool);alert=np.array([r['alert'][0] for r in rows],bool)
    agg=ord|other
    def counts(mask):
        return {'windows':int(mask.sum()),'target_fixed':int((fixed&mask).sum()),'target_ordinary':int((ord&mask).sum()),
                'aggregate_ordinary':int((agg&mask).sum()),'rest_windows':int((rest&mask).sum()),
                'rest_target_ordinary':int((rest&ord&mask).sum()),'rest_aggregate_ordinary':int((rest&agg&mask).sum())}
    ret={'status':'analyzed','prealert':prealert,'incident_detected':det,'incident_latency_s':(incident[0]-on)/w.FS if det else None,
         'eligible_exposure_blocks':qualblocks,'eligible_exposure_windows':int((eligible&affected).sum()),
         'premature_releases':len(releases),'alert_at_offset':at_offset,'postoffset_release':bool(after) if hasclean else False,
         'postoffset_delay_s':(after[0]-off)/w.FS if hasclean and after else None,
         'affected':counts(affected),'postoffset':counts(post),'pre':counts(pre),'events':events}
    lock={'fixed':np.flatnonzero(fixed).tolist(),'ordinary':np.flatnonzero(ord).tolist(),'alert':np.flatnonzero(alert).tolist(),
          'aggregate_ordinary':np.flatnonzero(agg).tolist()}
    return ret,lock

def run(test,ref,duration,clean,seg,eligible):
    if ref is None:return [],[]
    idx=np.array([r['sample'] for r in test],int);seg=np.asarray(seg,int);eligible=np.asarray(eligible,bool)
    if not len(idx):return [],[]
    rest=eligible.copy()
    selected=[j for j,q in enumerate(ref['qualified']) if q][:2]
    results=[];locks=[]
    for j in selected:
        f=np.asarray([r['emg'][:,j] for r in test])
        unaffected={k:np.array([any(u!=j for u in v['ordinary_units']) for v in clean[k]],bool) for k in MODES}
        sham=None
        for name,g,persist in SCENARIOS:
            mask=(idx>=.2*duration*w.FS)&((idx<.5*duration*w.FS) if not persist else np.ones(len(idx),bool))
            if not mask.any():
                results.append({'channel':j,'scenario':name,'status':'no_exposure'});continue
            on=int(idx[mask][0])
            cleanpost=(idx>=.5*duration*w.FS) if not persist else np.zeros(len(idx),bool)
            off=int(idx[cleanpost][0]) if cleanpost.any() else int(idx[mask][-1]+w.STEP)
            pre=idx<on;post=idx>=off
            if g==1 and sham is not None:calc=sham
            else:
                calc=target_stream(f,idx,seg,eligible,ref['refs'][j],np.where(mask,g,1.))
                if g==1:sham=calc
            results_by={};locks_by={}
            for k,(rr,bb) in calc.items():
                results_by[k],locks_by[k]=metrics(rr,bb,idx,eligible,mask,pre,post,on,off,unaffected[k],rest)
                if g==1:
                    assert all(rr[i]['local']==(j in clean[k][i]['ordinary_units']) and rr[i]['alert'][0]==clean[k][i]['alert'][j] for i in range(len(idx)))
            base={'channel':j,'scenario':name,'gain':g,'persistent_horizon':persist,'onset_sample':on,'offset_sample':off,'status':'analyzed'}
            results.append(base|{'models':results_by})
            locks.append(base|{'sample':idx.tolist(),'eligible':np.flatnonzero(eligible).tolist(),'affected':np.flatnonzero(mask).tolist(),'models':locks_by})
    return results,locks
