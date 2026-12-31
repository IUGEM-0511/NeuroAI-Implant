"""Same-record EMG/glove label-method checks; no intracranial data or decoder."""
import argparse,json
from pathlib import Path
import numpy as np
from . import drift_labels as d,onset_quality as o,motion_alignment as m,risk as r
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]

def bdf_read(path):
    """Strict common-rate BioSemi BDF reader, record-major 24-bit signed integers."""
    with path.open('rb') as f:
        h=f.read(256)
        if h[:8]!=b'\xffBIOSEMI':raise ValueError('not BDF')
        n=int(h[252:256]);nr=int(h[236:244]);secs=float(h[244:252]);hs=int(h[184:192]);x=f.read(n*256)
        if hs!=256+n*256 or nr<=0 or secs!=1:raise ValueError('unexpected BDF format')
        i=0;fields=[]
        for k in (16,80,8,8,8,8,8,80,8,32):
            fields.append([x[i+j*k:i+(j+1)*k].decode('ascii').strip() for j in range(n)]);i+=n*k
        ns=np.array([int(v) for v in fields[8]])
        if len(set(ns))!=1 or ns[0]!=100:raise ValueError('unexpected rate')
        raw=np.frombuffer(f.read(),dtype=np.uint8)
    if len(raw)!=nr*n*ns[0]*3:raise ValueError('BDF file size')
    z=raw.reshape(-1,3).astype(np.int32);num=z[:,0]+(z[:,1]<<8)+(z[:,2]<<16);num=np.where(num>=2**23,num-2**24,num)
    dig=num.reshape(nr,n,ns[0]).transpose(0,2,1).reshape(nr*ns[0],n)
    pmin,pmax,dmin,dmax=(np.asarray(fields[k],float) for k in (3,4,5,6))
    if np.any(pmax<=pmin) or np.any(dmax<=dmin) or np.any(dig<dmin) or np.any(dig>dmax):raise ValueError('BDF bounds')
    return (dig-dmin)*(pmax-pmin)/(dmax-dmin)+pmin,fields[0],int(ns[0]/secs)

def select(entries):
    q=sorted((a for a in entries if a['path'].startswith('sub-db1') and a['path'].endswith('task-exerciseA_emg.bdf')),key=lambda a:(a['size'],a['path']))
    return [a['path'][:-len('_emg.bdf')] for a in q[:3]]

def top3(x):
    if x.shape[1]<3:raise ValueError('too few valid channels')
    return np.sort(x,axis=1)[:,-3:].mean(1)

def fit_scaling(emg,glove,fit):
    e=np.quantile(abs(emg[:fit]),.2,axis=0);g=np.quantile(glove[:fit],.95,axis=0)-np.quantile(glove[:fit],.05,axis=0)
    ve=np.isfinite(e)&(e>0);vg=np.isfinite(g)&(g>0)
    if ve.sum()<3 or vg.sum()<3:raise ValueError('insufficient valid fit channels')
    return ve,e[ve],vg,g[vg]

def envelope_bins(emg,ref):
    assert len(emg)%5==0
    return top3(np.median(abs(emg/ref).reshape(-1,5,emg.shape[1]),axis=1))

def glove_bins(x,scale):
    assert len(x)%5==0
    # Differences within each measured 50ms bin; no previous/future partition sample.
    z=(x/scale).reshape(-1,5,x.shape[1]);vel=abs(np.diff(z,axis=1))*100
    return np.median(top3(vel.reshape(-1,vel.shape[-1])).reshape(-1,4),axis=1)

def mutual_delays(a,b,tol):
    a=np.asarray(a,int);b=np.asarray(b,int);out=[]
    if not len(a) or not len(b):return out
    for x in a:
        delta=abs(b-x);js=np.flatnonzero(delta==delta.min())
        if len(js)!=1 or delta[js[0]]>tol:continue
        y=b[js[0]];other=abs(a-y);k=np.flatnonzero(other==other.min())
        if len(k)==1 and a[k[0]]==x:out.append(int(x-y))
    return out

def comparison(rows,other,groups,gg):
    assert [a['deadline'] for a in rows]==[b['deadline'] for b in other]
    y=np.asarray([v['category'] for v in rows]);z=np.asarray([v['category'] for v in other])
    out={'slots':len(y),'both_known':int(((y!=o.UNKNOWN)&(z!=o.UNKNOWN)).sum()),
         'same_known':int(((y==z)&(y!=o.UNKNOWN)).sum()),'both_target':int(((y==r.LEFT)&(z==r.LEFT)).sum()),
         'same_quiet':int(((y==r.REST)&(z==r.REST)).sum()),'same_active':int(((y==r.OTHER)&(z==r.OTHER)).sum()),
         'confusion':{str(i):{str(j):int(((y==i)&(z==j)).sum()) for j in (r.LEFT,r.REST,r.OTHER,o.UNKNOWN)} for i in (r.LEFT,r.REST,r.OTHER,o.UNKNOWN)},'onsets':{}}
    delays={}
    for tol in (100,250,500):
        ds=mutual_delays([x for x,_ in groups],[x for x,_ in gg],tol);delays[str(tol)]=ds
        out['onsets'][str(tol)]={'emg':len(groups),'glove':len(gg),'matched':len(ds),'emg_unmatched':len(groups)-len(ds),'glove_unmatched':len(gg)-len(ds),
           'median_signed_emg_minus_glove_ms':float(np.median(ds)) if ds else None,
           'median_absolute_ms':float(np.median(np.abs(ds))) if ds else None}
    return out,delays

def one_record(root,pre):
    P=lambda s:root/'raw'/(pre+s)
    x,labels,rate=bdf_read(P('_emg.bdf'));ch=m.table(P('_channels.tsv'));meta=json.loads(P('_emg.json').read_text())
    if labels!=[q['name'] for q in ch] or len(labels)!=32 or rate!=100 or meta['SamplingFrequency']!=100 or len(x)/100!=meta['RecordingDuration']:raise ValueError('BDF metadata mismatch')
    emg=[i for i,c in enumerate(ch) if c['type']=='EMG' and c['status']=='good'];glove=[i for i,c in enumerate(ch) if c['name'].startswith('GLOVE') and c['status']=='good']
    if len(emg)!=10 or len(glove)!=22 or not np.isfinite(x).all():raise ValueError('unexpected channel groups')
    ev=m.table(P('_events.tsv'));on=np.array([float(q['onset']) for q in ev]);du=np.array([float(q['duration']) for q in ev])
    if (on<0).any() or (on+du>len(x)/rate+1e-6).any():raise ValueError('event outside file')
    max_error=float(max(np.max(abs(on*100-np.round(on*100))),np.max(abs(du*100-np.round(du*100))))*10)
    n=len(x)//5*5;bounds=[int(n*f//5)*5 for f in (0,.4,.55,.7,.85,1)]
    e=x[:,emg];g=x[:,glove];ve,er,vg,gr=fit_scaling(e,g,bounds[1])
    parts=[];locks=[];all_delays={method:{str(t):[] for t in (100,250,500)} for method in ('rolling','guarded')}
    for a,b in zip(bounds,bounds[1:]):
        eq=envelope_bins(e[a:b,ve],er);gq=glove_bins(g[a:b,vg],gr)
        ds=[m.detect_speed(gq,low,high) for low,high in ((.1,.5),(.15,.75),(.2,1.))]
        gg,gi,_=o.consensus_slots((b-a)*10,ds)
        p={'start_sample':a,'end_sample':b,'glove_counts':o.tally(gg),'glove_consensus_onsets':len(gi),'methods':{}}
        ll={'glove_rows':gg,'glove_intervals':gi,'methods':{}}
        for method in ('rolling','guarded'):
            de,_=d.detect_all(eq,method);ee,ei,_=o.consensus_slots((b-a)*10,de);res,ds=comparison(ee,gg,ei,gi)
            for k,v in ds.items():all_delays[method][k]+=v
            p['methods'][method]={'emg_counts':o.tally(ee),'emg_consensus_onsets':len(ei),'comparison':res}
            ll['methods'][method]={'rows':ee,'intervals':ei}
        parts.append(p);locks.append(ll)
    aggregate={}
    for method in ('rolling','guarded'):
        q=[p['methods'][method]['comparison'] for p in parts]
        total={k:sum(v[k] for v in q) for k in ('slots','both_known','same_known','both_target','same_quiet','same_active')}
        total['onsets']={}
        for k,ds in all_delays[method].items():
            total['onsets'][k]={x:sum(v['onsets'][k][x] for v in q) for x in ('emg','glove','matched','emg_unmatched','glove_unmatched')}
            total['onsets'][k]|={'median_signed_emg_minus_glove_ms':float(np.median(ds)) if ds else None,'median_absolute_ms':float(np.median(np.abs(ds))) if ds else None}
        total['emg_coverage_gate']=o.coverage_gate([{'counts':p['methods'][method]['emg_counts']} for p in parts])
        aggregate[method]=total
    return {'subject':pre.split('/')[0],'run':pre,'samples':len(x),'seconds':len(x)/100,'emg_channels':int(ve.sum()),'glove_channels':int(vg.sum()),
            'events':len(ev),'max_event_grid_error_ms':max_error,'same_bdf_common_axis':True,'hardware_delay_truth':False,
            'glove_coverage_gate':o.coverage_gate([{'counts':p['glove_counts']} for p in parts]),'parts':parts,'aggregate':aggregate}, {'run':pre,'parts':locks}

def run(root,manifest):
    src=json.loads(manifest.read_text());pres=select(src)
    names=['README.md','LICENSE','dataset_description.json']+[a['path'] for a in src if any(a['path'].startswith(p) for p in pres)]
    assets=m.verified(root,manifest,names);res=[];locks=[]
    for pre in pres:
        q,l=one_record(root,pre);res.append(q);locks.append(l)
    return {'dataset':'nm001298','version':'v1.0.2','license':'CC0-1.0','invasive':False,'neural_fit':False,'manifest_sha256':digest(manifest),'assets':assets,'records':res},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    q,l=run(a.root,a.root/'manifest-source.json');a.lock.write_text(json.dumps(l,indent=2)+'\n')
    seal={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'neuroimplant/drift_labels.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'docs/v210-protocol.md']}
    a.output.write_text(json.dumps({'seal':seal,'lock_sha256':digest(a.lock),'result':q},indent=2)+'\n')
if __name__=='__main__':main()
