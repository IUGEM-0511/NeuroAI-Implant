"""Independent invasive grip-force cohort; raw/clean are same-sensor label proxies."""
import argparse,json,re
from pathlib import Path
import numpy as np
from . import force_drift as fd,onset_quality as o,motion_alignment as m,risk as r,intent_evidence as ie,temporal as t
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
ALPHA=.05/(6*6)

def select(entries):
    seen=set();out=[]
    for a in sorted((x for x in entries if x['path'].startswith('sub-') and x['path'].endswith('_ieeg.eeg')),key=lambda x:(-x['size'],x['path'])):
        su=a['path'].split('/')[0]
        if su not in seen:seen.add(su);out.append(a['path'].rsplit('_desc-',1)[0])
        if len(out)==6:break
    if len(out)!=6:raise ValueError('six distinct candidates')
    return out

def combine(a,b):
    if len(a)!=len(b):raise ValueError('different grids')
    out=[]
    for x,y in zip(a,b):
        if x['deadline']!=y['deadline']:raise ValueError('different deadlines')
        d=x['deadline'];cat=x['category'];interval=None
        if cat!=y['category']:cat=o.UNKNOWN
        elif cat==r.LEFT:
            lo=min(x['interval'][0],y['interval'][0]);hi=max(x['interval'][1],y['interval'][1])
            if hi-lo<=150 and d+150<=lo and hi<=d+350:interval=(lo,hi)
            else:cat=o.UNKNOWN
        out.append({'deadline':d,'category':int(cat),'interval':interval})
    return out

def one_run(root,pre):
    P=lambda s:root/'raw'/(pre+s);stem='_desc-1kHz_ieeg'
    hdr=P(stem+'.vhdr').read_text();ch=m.table(P('_channels.tsv'));meta=json.loads(P(stem+'.json').read_text())
    h=re.findall(r'^Ch(\d+)=([^,]+),[^,]*,([^,]+),([^,\n]+)',hdr,re.M)
    names=[v['name'] for v in ch]
    assert [v[1] for v in h]==names
    assert 'MULTIPLEXED' in hdr and 'IEEE_FLOAT_32' in hdr and int(re.search(r'NumberOfChannels=(\d+)',hdr)[1])==len(h)
    assert float(re.search(r'SamplingInterval=([\d.]+)',hdr)[1])==1000 and meta['SamplingFrequency']==1000
    assert 'DataFile='+P(stem+'.eeg').name in hdr and 'MarkerFile='+P(stem+'.vmrk').name in hdr
    file=P(stem+'.eeg')
    if file.stat().st_size%(4*len(h)):raise ValueError('file size')
    raw=np.memmap(file,dtype='<f4',mode='r').reshape(-1,len(h))
    if abs((len(raw)-1)/1000-meta['RecordingDuration'])>.0011:raise ValueError('duration mismatch')
    neural=[i for i,q in enumerate(ch) if q['type'] in ('ECOG','SEEG','DBS') and q['status']=='good']
    if not neural or not np.isfinite(raw[:,neural]).all():raise ValueError('neural signals')
    pairs=[(names.index('MOV_'+s),names.index('MOV_'+s+'_CLEAN')) for s in ('LEFT','RIGHT') if 'MOV_'+s in names and 'MOV_'+s+'_CLEAN' in names]
    if not pairs:raise ValueError('missing paired force channels')
    n=len(raw)//50;edges=[int(n*f) for f in (0,.4,.55,.7,.85,1)]
    xf=np.median(raw[:n*50,[a for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
    cf=np.median(raw[:n*50,[b for a,b in pairs]].reshape(n,50,len(pairs)),axis=1)
    ra,rb,rv=fd.ranges(xf,edges[1]);ca,cb,cv=fd.ranges(cf,edges[1]);valid=rv&cv
    x=fd.force_level(xf,ra,rb,valid);z=fd.force_level(cf,ca,cb,valid)
    info={'subject':pre.split('/')[0],'run':pre,'seconds':len(raw)/1000,'neural_channels':len(neural),
       'ecog_channels':sum(ch[i]['type']=='ECOG' for i in neural),'stn_channels':sum(ch[i]['name'].startswith('STN_') for i in neural),
       'paired_force_channels':len(pairs),'valid_force_pairs':int(valid.sum()),'emg_channels':meta['EMGChannelCount'],'aligned_sample_grid':True,
       'independent_hardware_timing_verified':False,'same_sensor_raw_clean':True,'parts':[],'decode':None}
    lock=[]
    for a,b in zip(edges,edges[1:]):
        d1=[m.detect_speed(x[a:b],*t) for t in ((.1,.3),(.15,.4),(.2,.5))]
        d2=[m.detect_speed(z[a:b],*t) for t in ((.1,.3),(.15,.4),(.2,.5))]
        rr,ri,_=o.consensus_slots((b-a)*50,d1);cr,ci,_=o.consensus_slots((b-a)*50,d2);joint=combine(rr,cr)
        info['parts'].append({'start_bin':a,'end_bin':b,'raw_counts':o.tally(rr),'clean_counts':o.tally(cr),'counts':o.tally(joint),
          'raw_onsets':len(ri),'clean_onsets':len(ci),'matched_onsets_250ms':o.paired_counts([v[0] for v in ri],[v[0] for v in ci],250),
          'class_disagreements':sum(v['category']!=w['category'] for v,w in zip(rr,cr))})
        lock.append({'start_bin':a,'end_bin':b,'raw_rows':rr,'clean_rows':cr,'rows':joint,'raw_intervals':ri,'clean_intervals':ci})
    info['coverage_gate']=o.coverage_gate(info['parts'])
    if info['coverage_gate']['passed']:
        y=np.array([q['category'] for p in lock for q in p['rows']]);ed=np.r_[0,np.cumsum([len(p['rows']) for p in lock])];ids=[np.arange(a,b) for a,b in zip(ed,ed[1:])]
        features=[]
        for p in lock:
            for q in p['rows']:
                d=p['start_bin']*50+q['deadline']
                features.append(m.spectral(raw[d-200:d,neural],1000))
        f=np.array(features);fit=np.r_[ids[0],ids[1]];fit=fit[y[fit]!=o.UNKNOWN]
        mdl=ie.model(f[fit],(y[fit]==r.LEFT).astype(int));score=t.predict(mdl,f,(1,0))[:,0]
        info['decode']=ie.risk_eval(y,{'fixed200':score},ids[2],ids[3],ids[4],list(o.CLASSES),ALPHA)['fixed200']
        info['decode']['label_proxy_only']=True
    return info,{'run':pre,'parts':lock}

def run(root,manifest):
    entries=json.loads(manifest.read_text());pres=select(entries)
    names=[a['path'] for a in entries if a['path'] in ('README.md','LICENSE','dataset_description.json') or any(a['path'].startswith(p+'_') for p in pres)]
    assets=m.verified(root,manifest,names);rows=[];locks=[]
    for pre in pres:
        a,b=one_run(root,pre);rows.append(a);locks.append(b);print('verified',pre,'gate',a['coverage_gate']['passed'],flush=True)
    return {'dataset':'nm000405','version':'v1.0.3','license':'CC0-1.0 (source README)','manifest_sha256':digest(manifest),'risk_alpha':ALPHA,
       'full_four_modalities':False,'assets':assets,'runs':rows},locks

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--lock',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.lock.exists() or a.output.exists():raise ValueError('existing output')
    z,l=run(a.root,a.root/'manifest-source.json');a.lock.write_text(json.dumps(l,indent=2)+'\n')
    deps=[Path(__file__),ROOT/'neuroimplant/force_drift.py',ROOT/'neuroimplant/onset_quality.py',ROOT/'neuroimplant/motion_alignment.py',ROOT/'neuroimplant/intent_evidence.py',ROOT/'docs/v230-protocol.md']
    a.output.write_text(json.dumps({'seal':{str(p.relative_to(ROOT)):digest(p) for p in deps},'lock_sha256':digest(a.lock),'result':z},indent=2)+'\n')
if __name__=='__main__':main()
