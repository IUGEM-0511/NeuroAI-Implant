"""Offline evidence-sufficiency and session-transfer audit; no command outputs."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from . import background_drift as b, motion_alignment as m
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
PRIOR_RESULT='a5449bc9191abe9b2df2e2770cbc6685ad8daaebb3d9b194ec9ab3516eac2b7d'
PRIOR_LOCK='fad5b85aa4ea340edc5121833243a9705b8ed8e385ec19b9100ba673bddca092'
SUSTAINED={'low_sustained','high_sustained'}
STRONG={'high_sustained','burst'}
VIEWS=('full','a','b')

def read_record(root,pre):
    P=lambda s:root/'raw'/(pre+s)
    ch=m.table(P('_channels.tsv'));names=[r['name'] for r in ch]
    assert len(ch)==256 and all(r['type']=='EMG' and r['units']=='uV' for r in ch)
    assert len({r['group'] for r in ch})==4 and all(len({r['group'] for r in ch[i:i+64]})==1 for i in range(0,256,64))
    a=b.bdf_selected(P('_emg.bdf'),names)
    meta=json.loads(P('_physio.json').read_text())
    assert meta['SamplingFrequency']==2048 and meta['StartTime']==0 and meta['Units']=='N'
    assert meta['Columns']==['thumb','index','middle','ring','little']
    force=np.loadtxt(P('_physio.tsv.gz'),delimiter='\t')
    assert force.shape==(len(a),5)
    boundaries=[float(r['onset'])*2048 for r in m.table(P('_events.tsv')) if r['value']=='boundary']
    ix=[];features={k:[] for k in VIEWS};forces=[];excluded=0
    edges=np.round(np.arange(6)*204.8).astype(int)
    for i in range(0,len(a)-1023,1024):
        if any(i<x+1024 and i+1024>x-1024 for x in boundaries):excluded+=1;continue
        sd=[];f=[]
        for s,e in zip(edges[:-1],edges[1:]):
            sd.append(a[i+s:i+e].std(0).reshape(4,8))
            f.append(float(np.max(np.abs(np.median(force[i+s:i+e],axis=0)))))
        sd=np.asarray(sd)
        features['full'].append(np.median(sd,axis=-1))
        features['a'].append(np.median(sd[:,:,::2],axis=-1))
        features['b'].append(np.median(sd[:,:,1::2],axis=-1))
        forces.append(f);ix.append(i)
    fv=np.asarray(forces,float).reshape(-1,5)
    cat=np.asarray([b.force_proxy(x) for x in fv])
    stable=(cat=='quiet')&np.isfinite(fv).all(1)&(np.ptp(fv,axis=1)<=.1)
    return {'features':{k:np.asarray(v).reshape(-1,5,4) for k,v in features.items()},'force':cat,'stable':stable,'index':np.asarray(ix,dtype=int),'n':len(a),'excluded':excluded}

def ratio_ok(ref,other,lo=.8,hi=1.25):
    if ref is None or other is None:return False
    q=other['median']/ref['median']
    return bool(np.isfinite(q).all() and ((q>=lo)&(q<=hi)).all())

def fit_part(data,mask):
    return {k:b.fit_reference(data['features'][k][mask],data['force'][mask]=='quiet') for k in VIEWS}

def fit_local(data):
    idx=data['index'];n=data['n'];h1=idx+1024<=.2*n
    fit=idx+1024<=.4*n;h2=(idx>=.2*n)&fit;quiet=data['force']=='quiet'
    full=fit_part(data,fit);first=fit_part(data,h1);second=fit_part(data,h2)
    counts=[int(np.sum(h&quiet)) for h in (h1,h2)]
    # Require common finite input by view within each half, not just force-quiet labels.
    finite=np.logical_and.reduce([np.isfinite(data['features'][k]).all((1,2)) for k in VIEWS])
    common_counts=[int(np.sum(h&quiet&finite)) for h in (h1,h2)]
    if min(common_counts)<10:reason='insufficient_half_coverage'
    elif any(x[k] is None for x in (full,first,second) for k in VIEWS):reason='invalid_reference'
    elif not all(ratio_ok(first[k],second[k]) for k in VIEWS):reason='prefix_state_shift'
    else:reason='qualified'
    # v3.0 comparator, prefix partition exact.
    seed=first['full']
    _,sc,updates=b.apply_contiguous(data['features']['full'][h2],idx[h2],seed,np.ones(4),quiet[h2],True)
    return {'fixed':full,'first':first,'second':second,'qualified':reason=='qualified','reason':reason,
            'counts':counts,'common_counts':common_counts,'seed':seed,'legacy_scale':sc,'legacy_fit_updates':updates}

def choose_transfer(source,target):
    if target is None or not target['qualified']:return None,'target_unqualified'
    if source is None or not source['qualified']:return target['fixed'],'local_source_unqualified'
    if all(ratio_ok(source['fixed'][k],part[k]) for part in (target['first'],target['second']) for k in VIEWS):
        return source['fixed'],'transfer_compatible'
    return target['fixed'],'local_incompatible'

def support(force,stable,features,ref):
    if force!='quiet':return 'force_'+str(force)
    if ref is None:return 'ambiguous_force_quiet'
    sides=[b.states(features[k],ref[k]) for k in ('a','b')]
    if stable and all(s=='quiet' for ss in sides for s in ss):return 'supported_quiet'
    if any(a in SUSTAINED and c in SUSTAINED for a,c in zip(*sides)):return 'sustained_discordance'
    return 'ambiguous_force_quiet'

def candidate_states(feature,ref,scale):
    if ref is None:return ['unknown']*4
    # Preserve the strong/burst boundary exactly; only the quiet/low separator moves.
    q=ref['q75']*scale
    return [b.prev.side_state(feature[:,j],q[j],ref['high'][j]) for j in range(4)]

def lower_step(ref,scale,full,supports):
    scale=np.asarray(scale,float).copy()
    if ref is None:return scale,'unqualified'
    if full.shape!=(20,5,4) or len(supports)!=20:return scale,'partial'
    eligible=(np.asarray(supports)=='supported_quiet')&np.isfinite(full).all((1,2))
    if eligible.sum()<10:return scale,'insufficient_independent_support'
    ratio=np.median(full[eligible].reshape(-1,4),axis=0)/ref['median']
    if not np.isfinite(ratio).all() or ((ratio<.9)|(ratio>1.1)).any():return scale,'anchor_excursion'
    cap=np.minimum(1.1,(ref['q75']+ref['high'])/(2*ref['q75']))
    out=np.clip(scale+np.clip(ratio-scale,-.025,.025),.9,cap)
    return out,'updated' if np.any(np.abs(out-scale)>1e-12) else 'unchanged'

def gated_stream(data,mask,ref):
    idx=data['index'][mask];x=data['features']['full'][mask]
    features={k:data['features'][k][mask] for k in VIEWS};force=data['force'][mask];stable=data['stable'][mask]
    support_ref=ref
    supports=[support(f,s,{k:features[k][i] for k in VIEWS},support_ref) for i,(f,s) in enumerate(zip(force,stable))]
    sc=np.ones(4);rows=[];updates=Counter()
    cuts=np.r_[0,np.flatnonzero(np.diff(idx)!=1024)+1,len(idx)]
    for lo,hi in zip(cuts[:-1],cuts[1:]):
        for st in range(lo,hi,20):
            stop=min(st+20,hi)
            # Classification before update; no use of current or later block to select scale.
            for i in range(st,stop):
                state=b.peripheral_state(candidate_states(x[i],None if ref is None else ref['full'],sc))
                rows.append({'sample':int(idx[i]),'support':supports[i],'state':state if ref is not None else 'unqualified','scale':sc.tolist()})
            if stop-st==20:
                sc,status=lower_step(None if ref is None else ref['full'],sc,x[st:stop],supports[st:stop]);updates[status]+=1
            else:updates['partial']+=1
    return rows,dict(updates)

def record_audit(data,local,source=None,is_mvc=False):
    idx=data['index'];feat=data['features']['full'];force=data['force']
    ev=np.ones(len(idx),bool) if is_mvc else idx>=.4*data['n']
    fixed=local['fixed']['full'] if local else None
    seed=local['seed'] if local else None
    scale=local['legacy_scale'] if local else np.ones(4)
    if is_mvc:
        legacy=[{'sides':b.states(w,seed,scale)} for w in feat[ev]]
        old_updates={}
    else:legacy,_,old_updates=b.apply_contiguous(feat[ev],idx[ev],seed,scale,force[ev]=='quiet',True)
    ref=local['fixed'] if local and local['qualified'] else None
    gate,updates=gated_stream(data,ev,ref)
    transfer_rows=None;decision=None;transfer_updates={}
    if source is not None or (not is_mvc and local and local.get('session2',False)):
        if not is_mvc:
            chosen,decision=choose_transfer(source,local);transfer_rows,transfer_updates=gated_stream(data,ev,chosen)
    counts=defaultdict(Counter);rows=[]
    for j,(i,w,f,old,g) in enumerate(zip(idx[ev],feat[ev],force[ev],legacy,gate)):
        st=b.peripheral_state(b.states(w,fixed))
        dy=b.peripheral_state(old['sides'])
        c=counts[str(f)];c['windows']+=1
        for name,value in [('fixed',st),('old_dynamic',dy),('candidate',g['state']),('support',g['support'])]:c[name+'_'+value]+=1
        c['fixed->candidate_'+st+'->'+g['state']]+=1
        if ref is not None:
            assert (st=='strong_or_burst')==(g['state']=='strong_or_burst')
        row={'sample':int(i),'force':str(f),'fixed':st,'old_dynamic':dy,'candidate':g['state'],'support':g['support'],'scale':g['scale']}
        if transfer_rows is not None:
            trref=source['fixed']['full'] if source is not None else None
            tr=b.peripheral_state(b.states(w,trref)) if trref is not None else 'unqualified'
            gt=transfer_rows[j]['state'];c['ungated_transfer_'+tr]+=1;c['gated_transfer_'+gt]+=1
            row.update(ungated_transfer=tr,gated_transfer=gt,transfer_scale=transfer_rows[j]['scale'])
        rows.append(row)
    finite=np.isfinite(feat).all((1,2))
    return {'seconds':data['n']/2048,'excluded_boundary':data['excluded'],'evaluation_windows':int(ev.sum()),
            'finite_eval':int(np.sum(ev&finite)),'reference_status':local['reason'] if local else 'missing_random_reference',
            'fit_half_quiet':local['counts'] if local else None,'fit_half_common':local['common_counts'] if local else None,
            'fixed_ref':fixed is not None,'old_ref':seed is not None,'local_qualified':ref is not None,
            'legacy_updates':old_updates,'candidate_updates':updates,'transfer_decision':decision,'transfer_updates':transfer_updates,
            'counts':{k:dict(v) for k,v in counts.items()}},rows

def audit(root,selection,availability):
    results=[];locks=[];assets={}
    for cohort in ('development','prospective'):
        plan=selection[cohort];av=availability[cohort]
        assert set(av['prefixes']).isdisjoint(av['unavailable'])
        assert set(av['prefixes'])|set(av['unavailable'])==set(plan['prefixes'])
        assert set(av['paths'])<=set(plan['paths'])
        assets[cohort]=m.verified(root,root/'manifest-source.json',av['paths'])
        data={};fit={};bad={}
        for pre in av['prefixes']:
            try:
                data[pre]=read_record(root,pre)
            except (AssertionError,ValueError,KeyError,OSError) as e:
                bad[pre]={'status':'structural_failure','detail':type(e).__name__}
            if pre in data and pre.endswith('-random'):
                fit[pre]=fit_local(data[pre])
                fit[pre]['session2']='/ses-2/' in pre
        for pre in plan['prefixes']:
            base={'run':pre,'cohort':cohort,'task':pre.rsplit('-',1)[-1],'subject':pre.split('/')[0],'session':pre.split('/')[1]}
            if pre in av['unavailable']:
                results.append(base|{'status':'unavailable','detail':av['unavailable'][pre]});continue
            if pre in bad:
                results.append(base|bad[pre]);continue
            is_mvc=pre.endswith('-mvc')
            random=pre.rsplit('-',1)[0]+'-random'
            local=fit.get(random)
            source=fit.get(random.replace('/ses-2/','/ses-1/').replace('_ses-2_','_ses-1_')) if '/ses-2/' in pre and not is_mvc else None
            res,rows=record_audit(data[pre],local,source,is_mvc)
            results.append(base|{'status':'analyzed'}|res);locks.append(base|{'rows':rows})
            print(pre,res['reference_status'],res['transfer_decision'],res['evaluation_windows'],flush=True)
    return {'assets':assets,'records':results},locks

def main():
    p=argparse.ArgumentParser()
    for k in ('data','availability','prior-result','prior-lock','output','lock'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();assert not a.output.exists() and not a.lock.exists()
    assert digest(a.prior_result)==PRIOR_RESULT and digest(a.prior_lock)==PRIOR_LOCK
    prior=json.loads(a.prior_result.read_text())['risk']
    assert prior['risk_budget']==.01 and prior['min_recall']==.1
    selection=json.loads((ROOT/'docs/v310-selection.json').read_text());av=json.loads(a.availability.read_text())
    r,l=audit(a.data,selection,av)
    a.lock.write_text(json.dumps(l,indent=2,allow_nan=False)+'\n')
    out={'risk':prior|{'v300_result_sha256':PRIOR_RESULT,'v300_lock_sha256':PRIOR_LOCK,'status':'unchanged_prior_policy_no_certificate','new_commands':0},
         'audit':r,'availability':av,'availability_sha256':digest(a.availability),'lock_sha256':digest(a.lock),
         'seal':{str(x.relative_to(ROOT)):digest(x) for x in (Path(__file__).resolve(),ROOT/'docs/v310-protocol.md',ROOT/'docs/v310-selection.json')}}
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
