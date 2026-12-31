"""Four behavioral force phases and run-disjoint retrospective risk audit, v2.4."""
import argparse,json,re,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from . import invasive_force as iv,force_drift as fd,onset_quality as o,motion_alignment as m,risk as r,intent_evidence as ie,temporal as t,fewshot as f,sequential as s,contrastive as c,calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
REST,HOLD,TARGET,RELEASE,UNKNOWN=r.REST,r.OTHER,r.LEFT,6,o.UNKNOWN
KNOWN=(REST,HOLD,TARGET,RELEASE);CLASSES=(REST,HOLD,RELEASE,UNKNOWN)
METHODS=('binary','four_phase');ALPHA=.05/(16*2*2*7)
TH=((.1,.3),(.15,.4),(.2,.5))

def tally(rows):
    return {str(k):sum(p['category']==k for p in rows) for k in (*KNOWN,UNKNOWN)}

def releases(det):
    """First sustained low stretch after an observed active onset, never across a gap."""
    on,states,quiet=det;ans=[]
    for i in np.flatnonzero((states[1:]==0)&(states[:-1]==1))+1:
        prev=on[on<=i*50-500]
        if len(prev) and i+10<=len(states) and np.all(quiet[i:i+10]) and np.all(states[i-10:i]==1):
            ans.append(int(i*50))
    return np.asarray(ans,int)

def join_groups(a,b):
    """Unique mutually compatible interval clusters; union <=150ms."""
    out=[]
    for x in a:
        y=[v for v in b if max(x[1],v[1])-min(x[0],v[0])<=150]
        if len(y)!=1:continue
        z=y[0]
        if sum(max(q[1],z[1])-min(q[0],z[0])<=150 for q in a)==1:out.append((min(x[0],z[0]),max(x[1],z[1])))
    return out

def phase_rows(x,z):
    ds1=[m.detect_speed(x,*v) for v in TH];ds2=[m.detect_speed(z,*v) for v in TH];ds=ds1+ds2
    nr=len(x)*50;rr,ri,_=o.consensus_slots(nr,ds1);cr,ci,_=o.consensus_slots(nr,ds2)
    joint=iv.combine(rr,cr);rel=[releases(q) for q in ds]
    ga,_=o.consensus_onsets(rel[:3]);gb,_=o.consensus_onsets(rel[3:]);groups=join_groups(ga,gb)
    on=np.concatenate([q[0] for q in ds]);all_rel=np.concatenate(rel);props=np.sort(np.r_[on,all_rel])
    states=np.stack([q[1] for q in ds]);out=[];rec=[];used=set()
    for a,b,j in zip(rr,cr,joint):
        d=j['deadline'];i=d//50;old=j['category'];cat=UNKNOWN;interval=None
        near=[q for q in groups if d+150<=q[0] and q[1]<=d+350]
        upcoming=all_rel[(all_rel>=d)&(all_rel<d+350)]
        if old==TARGET:cat=TARGET;interval=j['interval']
        elif len(near)==1 and np.all(states[:,i-4:i]==1) and not ((on>=d)&(on<d+350)).any() and np.all((upcoming>=near[0][0])&(upcoming<near[0][1])):
            cat=RELEASE;interval=near[0]
            if interval in used:raise ValueError('duplicate release')
            used.add(interval)
        elif old==REST and not len(upcoming):cat=REST
        elif old==HOLD and np.all(x[i-4:i]>=.5) and np.all(z[i-4:i]>=.5) and not ((all_rel>=d-200)&(all_rel<d+350)).any():
            settled=all(len(q[0][q[0]<d]) and q[0][q[0]<d][-1]<=d-500 for q in ds)
            if settled:cat=HOLD
        row={'deadline':d,'category':int(cat),'interval':interval};out.append(row)
        q=dict(row)
        if cat==UNKNOWN and i>=20 and not ((props>=d-1000)&(props<d+350)).any():
            xa=x[i-20:i];za=z[i-20:i]
            if np.isfinite(xa).all() and np.isfinite(za).all():
                prop=REST if np.all(xa<=.1) and np.all(za<=.1) else HOLD if np.all(xa>=.5) and np.all(za>=.5) else UNKNOWN
                a0,b0=a['category'],b['category']
                if prop!=UNKNOWN and UNKNOWN in (a0,b0) and a0 in (UNKNOWN,prop) and b0 in (UNKNOWN,prop):
                    q['category']=prop
        rec.append(q)
    return {'raw_rows':rr,'clean_rows':cr,'rows':joint,'raw_intervals':ri,'clean_intervals':ci,'strict_rows':out,'recovered_rows':rec,
            'release_intervals':groups,'release_proposals':int(sum(map(len,rel)))}

def phase_gate(parts):
    rows=[]
    for j,p in enumerate(parts):
        cnt=tally(p);n=sum(cnt.values());known=n-cnt[str(UNKNOWN)];ratio=known/n if n else 0.
        checks={'known_fraction':ratio>=.6,'targets':cnt[str(TARGET)]>=o.MIN_TARGETS[j],
                'quiet':cnt[str(REST)]>=5,'active':cnt[str(HOLD)]+cnt[str(RELEASE)]>=5,'hold':cnt[str(HOLD)]>=5,'release':cnt[str(RELEASE)]>=2}
        rows.append({'counts':cnt,'known_fraction':ratio,'checks':checks,'pass':all(checks.values())})
    return {'passed':all(p['pass'] for p in rows),'parts':rows}

def one_record(root,pre):
    P=lambda q:root/'raw'/(pre+q);stem='_desc-1kHz_ieeg'
    hdr=P(stem+'.vhdr').read_text();ch=m.table(P('_channels.tsv'));meta=json.loads(P(stem+'.json').read_text())
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',hdr,re.M);names=[v['name'] for v in ch]
    assert [v[1] for v in h]==names and 'MULTIPLEXED' in hdr and 'IEEE_FLOAT_32' in hdr
    assert int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])==len(h)
    assert float(re.search(r'SamplingInterval=([\d.]+)',hdr)[1])==1000 and meta['SamplingFrequency']==1000
    assert 'DataFile='+P(stem+'.eeg').name in hdr and 'MarkerFile='+P(stem+'.vmrk').name in hdr
    path=P(stem+'.eeg')
    if path.stat().st_size%(4*len(h)):raise ValueError('file size')
    raw=np.memmap(path,dtype='<f4',mode='r').reshape(-1,len(h))
    if abs((len(raw)-1)/1000-meta['RecordingDuration'])>.0011:raise ValueError('duration mismatch')
    neural=[i for i,q in enumerate(ch) if q['type'] in ('ECOG','SEEG','DBS') and q['status']=='good']
    if not neural or not np.isfinite(raw[:,neural]).all():raise ValueError('neural signals')
    pairs=[(names.index('MOV_'+ss),names.index('MOV_'+ss+'_CLEAN')) for ss in ('LEFT','RIGHT') if 'MOV_'+ss in names and 'MOV_'+ss+'_CLEAN' in names]
    if not pairs:raise ValueError('no paired force')
    n=len(raw)//50;e=[int(n*k) for k in (0,.4,.55,.7,.85,1)]
    xf=np.median(raw[:n*50,[a for a,b in pairs]].reshape(n,50,len(pairs)),axis=1);cf=np.median(raw[:n*50,[b for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
    ra,rb,rv=fd.ranges(xf,e[1]);ca,cb,cv=fd.ranges(cf,e[1]);v=rv&cv;x=fd.force_level(xf,ra,rb,v);z=fd.force_level(cf,ca,cb,v)
    parts=[];summary=[]
    for a,b in zip(e,e[1:]):
        p=phase_rows(x[a:b],z[a:b]);parts.append({'start_bin':a,'end_bin':b}|p)
        summary.append({'baseline':o.tally(p['rows']),'strict':tally(p['strict_rows']),'recovered':tally(p['recovered_rows']),
          'background_rest_recovered':sum(q['category']==REST and r0['category']==UNKNOWN for q,r0 in zip(p['recovered_rows'],p['strict_rows'])),
          'background_hold_recovered':sum(q['category']==HOLD and r0['category']==UNKNOWN for q,r0 in zip(p['recovered_rows'],p['strict_rows'])),
          'target_recovered':sum(q['category']==TARGET and r0['category']==UNKNOWN for q,r0 in zip(p['recovered_rows'],p['strict_rows'])),
          'release_intervals':len(p['release_intervals']),'release_proposals':p['release_proposals']})
    info={'run':pre,'subject':pre.split('/')[0],'hemisphere':pre.split('/')[1],'seconds':len(raw)/1000,
         'neural_channels':len(neural),'ecog_channels':sum(ch[i]['type']=='ECOG' for i in neural),'stn_channels':sum(ch[i]['name'].startswith('STN_') for i in neural),
         'valid_force_pairs':int(v.sum()),'parts':summary,'legacy_gate':o.coverage_gate([{'counts':p['baseline']} for p in summary]),
         'strict_gate':phase_gate([p['strict_rows'] for p in parts]),'recovered_gate':phase_gate([p['recovered_rows'] for p in parts]),'model':None}
    # data layout retained only for deterministic exact montage comparison and private processing
    spec={'file':path,'channels':len(h),'neural':neural,'montage':tuple((names[i],ch[i]['type']) for i in neural)}
    return info,{'run':pre,'parts':parts},spec

def observations(y,score,th):
    y=np.asarray(y);cmd=(score>0)&(score>=th);bad=cmd&(y!=TARGET)
    q={'all':(int(bad.sum()),len(y)),'negative':(int(bad.sum()),int((y!=TARGET).sum()))}
    q.update({'state_'+str(k):(int((bad&(y==k)).sum()),int((y==k).sum())) for k in CLASSES})
    q['recall']=(int((cmd&(y==TARGET)).sum()),int((y==TARGET).sum()))
    return q

def choose_fast(y,score):
    """Exactly the legacy threshold rank for single-slot trials; grouped scores, O(n log n)."""
    y=np.asarray(y);score=np.asarray(score)
    if len(y)!=len(score) or not np.isfinite(score).all():raise ValueError('scores')
    n={k:v[1] for k,v in observations(y,score,2.).items()};best=None;diag=None;bt=dt=2.;seen={k:0 for k in n}
    idx=np.argsort(-score,kind='stable');idx=idx[score[idx]>0];k=0
    while True:
        th=2. if k==0 else float(score[idx[k-1]])
        # k==0 evaluates reject-all first; later tied thresholds included as a group
        rc=seen['recall'];r_ok=n['recall']>0 and rc>=s.RECALL*n['recall']-1e-10
        risk_ok=all(seen[q]<=s.BUDGET*n[q]+1e-10 for q in n if q!='recall')
        rank=(rc,rc,-seen['all'],-seen['all'],th)
        if risk_ok and r_ok and (best is None or rank>best):best=rank;bt=th
        if r_ok:
            worst=max((seen[q]/n[q] if n[q] else 0.) for q in n if q!='recall')
            dr=(-worst,-seen['all'],rc,rc,th)
            if diag is None or dr>diag:diag=dr;dt=th
        if k==len(idx):break
        j=k+1
        while j<len(idx) and score[idx[j]]==score[idx[k]]:j+=1
        for v in y[idx[k:j]]:
            if v==TARGET:seen['recall']+=1
            else:seen['all']+=1;seen['negative']+=1;seen['state_'+str(v)]+=1
        k=j
    th=bt if best is not None else dt if diag is not None else 2.
    q=observations(y,score,th)
    return {'threshold':th,'risk_recall_feasible':best is not None and s.observed_pass(q,False),'empirical_risk_feasible':best is not None,
       'all_background_observed':all(v[1]>0 for k,v in q.items() if k!='recall'),'diagnostic_fallback':best is None,'tune':q}

def risk_result(y,sc,ids):
    tune,audit,test=ids[2:];p=choose_fast(y[tune],sc[tune]);th=p['threshold'] if p['risk_recall_feasible'] else 2.
    au=observations(y[audit],sc[audit],th);lim=f.bounds(au,ALPHA);gate=f.audit_gate(p,au,lim)
    obs=observations(y[test],sc[test],th);diag=observations(y[test],sc[test],p['threshold'])
    need=cal.zero_needed(s.BUDGET,ALPHA)
    return {'policy':p,'threshold':th,'audit':au,'audit_bounds':lim,'gate':bool(gate),'test':obs,'gated_test':obs if gate else f.zero_counts(obs),
         'diagnostic_test':diag,'nominal_zero_error_n':need,'audit_shortfall':{k:max(0,need-v[1]) for k,v in au.items() if k!='recall'},
         'empirical_pass':bool(s.observed_pass(obs)),'test_AUC':{str(k):c.auc(sc[test][y[test]==TARGET],sc[test][y[test]==k]) for k in CLASSES}}

def features(spec,part):
    raw=np.memmap(spec['file'],dtype='<f4',mode='r').reshape(-1,spec['channels']);out=[]
    for v in part['recovered_rows']:
        d=part['start_bin']*50+v['deadline'];out.append(m.spectral(raw[d-200:d,spec['neural']],1000))
    return np.array(out)

def run_models(folds,gate):
    """Each fold list of same-montage (spec,part) segments. No features before gate."""
    if not gate['passed']:return None
    xs=[];ys=[];ids=[];pos=0
    for group in folds:
        yy=np.array([q['category'] for spec,p in group for q in p['recovered_rows']],int)
        xx=np.vstack([features(spec,p) for spec,p in group if p['recovered_rows']])
        xs.append(xx);ys.append(yy);ids.append(np.arange(pos,pos+len(yy)));pos+=len(yy)
    x=np.vstack(xs);y=np.concatenate(ys);fit=np.r_[ids[0],ids[1]];fit=fit[y[fit]!=UNKNOWN]
    test=ids[-1];known=test[y[test]!=UNKNOWN];out={}
    binary=ie.model(x[fit],(y[fit]==TARGET).astype(int))
    four=ie.model(x[fit],y[fit])
    p=t.predict(binary,x,(1,0))[:,0];q=t.predict(four,x,KNOWN)
    for name,sc in [('binary',p),('four_phase',q[:,KNOWN.index(TARGET)])]:out[name]=risk_result(y,sc,ids)
    pred=np.array(KNOWN)[q[known].argmax(1)]
    out['four_phase']['known_test_confusion']={str(k):{str(l):int(((y[known]==k)&(pred==l)).sum()) for l in KNOWN} for k in KNOWN}
    out['fit_known_counts']={str(k):int((y[fit]==k).sum()) for k in KNOWN}
    out['strict_paired_empirical']=bool(f.strict_empirical(out['four_phase']['test'],out['binary']['test']))
    out['audit_1s_nonoverlap_blocks']=sum(len(p['recovered_rows'])//5 for _,p in folds[3])
    out['test_1s_nonoverlap_blocks']=sum(len(p['recovered_rows'])//5 for _,p in folds[4])
    return out

def primary_order(entries):
    all_runs=sorted((v for v in entries if v['path'].startswith('sub-') and v['path'].endswith('_ieeg.eeg')),key=lambda a:(-a['size'],a['path']))
    pres=[a['path'].rsplit('_desc-',1)[0] for a in all_runs];seen=set();anchors=[]
    for p in pres:
        su=p.split('/')[0]
        if su not in seen:anchors.append(p);seen.add(su)
    if len(pres)!=73 or len(anchors)!=16:raise ValueError('pinned cohort size changed')
    return anchors,pres

def choose_group(vals):
    groups=defaultdict(list)
    for info,lock,spec in vals:groups[(info['hemisphere'],spec['montage'])].append((info,lock,spec))
    eligible=[(k,v) for k,v in groups.items() if len(v)>=3]
    if not eligible:return None
    _,v=sorted(eligible,key=lambda kv:(-len(kv[1]),-sum(q[0]['seconds'] for q in kv[1]),kv[0]))[0]
    return sorted(v,key=lambda q:(int(re.search(r'run-(\d+)$',q[0]['run'])[1]),q[0]['run']))

def cross_run(vals):
    group=choose_group(vals)
    if group is None:return {'eligible_montage':False,'reason':'fewer than three exactly compatible runs','model':None}
    a=group[0];cut=1+(len(group)-1)//2;aud=group[1:cut];test=group[cut:]
    folds=[[(a[2],a[1]['parts'][i])] for i in range(3)]
    folds += [[(z[2],p) for z in v for p in z[1]['parts'][1:]] for v in (aud,test)]
    labels=[[q for _,p in part for q in p['recovered_rows']] for part in folds]
    gate=phase_gate(labels)
    return {'eligible_montage':True,'source_run':a[0]['run'],'audit_runs':[z[0]['run'] for z in aud],'test_runs':[z[0]['run'] for z in test],
            'gate':gate,'audit_slots':len(labels[3]),'test_slots':len(labels[4]),'model':run_models(folds,gate)}

def run(root,manifest,prior_lock):
    entries=json.loads(manifest.read_text());anchors,pres=primary_order(entries);prior=json.loads(prior_lock.read_text())
    old={p['run']:p for p in prior}
    names=[a['path'] for a in entries if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(p+'_') for p in pres)]
    assets=m.verified(root,manifest,names);infos=[];locks=[];groups=defaultdict(list);failed=[]
    for pre in pres:
        try:info,l,sp=one_record(root,pre)
        except (ValueError,AssertionError,KeyError,IndexError) as e:
            if pre in old:raise
            failed.append({'run':pre,'reason':type(e).__name__+': '+str(e)});continue
        info['cohort']='reused_anchor' if pre in old else 'new_anchor' if pre in anchors else 'additional_run'
        if pre in old:
            p=old[pre]['parts'];assert len(p)==len(l['parts'])
            for v,w in zip(p,l['parts']):
                assert {k:w[k] for k in v}==json.loads(json.dumps(v)) or json.loads(json.dumps({k:w[k] for k in v}))==v
            info['v230_lock_identical']=True
        if pre in anchors:
            info['model']=run_models([[(sp,p)] for p in l['parts']],info['recovered_gate'])
        groups[info['subject']].append((info,l,sp));infos.append(info);locks.append(l)
        print('verified',pre,info['cohort'],info['recovered_gate']['passed'],flush=True)
    cross={su:cross_run(v) for su,v in sorted(groups.items())}
    return {'dataset':'nm000405','version':'v1.0.3','manifest_sha256':digest(manifest),'prior_lock_sha256':digest(prior_lock),'risk_alpha':ALPHA,
      'full_four_modalities':False,'assets':assets,'expected_runs':73,'expected_subjects':16,'anchors':anchors,'failed':failed,'runs':infos,'cross_run':cross},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--prior-lock',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.root/'manifest-source.json',a.prior_lock);a.lock.write_text(json.dumps(l,indent=2)+'\n')
    deps=[Path(__file__),ROOT/'neuroimplant/invasive_force.py',ROOT/'neuroimplant/force_drift.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v240-protocol.md']
    a.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in deps},'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
