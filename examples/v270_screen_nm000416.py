import hashlib,json,urllib.request,concurrent.futures,collections,csv,io,re
from pathlib import Path
root=Path('data/nm000416-v270');ent=json.loads((root/'manifest-source.json').read_text());ch=[a for a in ent if a['path'].endswith('_channels.tsv') and not a['path'].startswith('derivatives/')]
uniq={a['checksum']:a for a in ch};meta=[a for a in ent if a['path'] in ('README.md','dataset_description.json')]
def fetch(a):
 p=root/'metadata'/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  with urllib.request.urlopen(a['url'],timeout=25) as u:b=u.read()
  p.write_bytes(b)
 b=p.read_bytes()
 assert len(b)==a['size']
 h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() if a['checksum_algorithm']=='git' else hashlib.sha256(b).hexdigest()
 assert h==a['checksum'];return a,b
with concurrent.futures.ThreadPoolExecutor(8) as pool:
 results=list(pool.map(fetch,list(uniq.values())+meta))
tables={}
for a,b in results:
 if not a['path'].endswith('_channels.tsv'):continue
 rows=list(csv.DictReader(io.StringIO(b.decode()),delimiter='\t'))
 tables[a['checksum']]={'types':dict(collections.Counter(r['type'] for r in rows)),'channel_names':[r['name'] for r in rows],
      'force_named':[r['name'] for r in rows if re.search(r'force|grip|dynam|load.?cell|torque',r['name'],re.I)],'emg_count':sum(r['type']=='EMG' or 'emg' in r['name'].lower() for r in rows),'path':a['path']}
out={'dataset':'nm000416','version':'v1.0.3','manifest_count':len(ent),'channels_tables':len(ch),'verified_unique_tables':len(tables),'verified_meta':len(meta),
     'subjects':len({a['path'].split('/')[0] for a in ch}),'eeg_manifest_count':sum(a['path'].endswith('.eeg') for a in ent),
     'runs_with_emg':sum(tables[a['checksum']]['emg_count']>0 for a in ch),'runs_with_force_named':sum(bool(tables[a['checksum']]['force_named']) for a in ch),
     'tasks':dict(collections.Counter(re.search('task-([^_]+)',a['path'])[1] for a in ch)),'tables':tables,'signal_files_downloaded':len(list(root.rglob('*.eeg')))}
Path('results/v270-nm000416-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='tables'})
