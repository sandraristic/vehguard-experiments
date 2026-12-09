import json,hashlib,mmap,re,importlib.machinery,pathlib
from itertools import zip_longest
D=pathlib.Path(__file__).parent; ROOT=D.parent
c=importlib.machinery.SourceFileLoader('codec',str(D/'evidence_codec.txt')).load_module(); v=importlib.machinery.SourceFileLoader('validator',str(ROOT/'validate_signals.py')).load_module()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
results=[]
for e in json.loads((D/'evidence_manifest.txt').read_text()):
 orig=ROOT/e['original']; compact=D/e['compact']; assert sha(orig)==e['original_sha256']; assert sha(compact)==e['compact_sha256']; r=dict(file=compact.name,trials=0,rows=0,comparisons=0,mismatches=0,original_sha256=e['original_sha256'],compact_sha256=e['compact_sha256'])
 with orig.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m,compact.open() as g:
  starts=[x.start() for x in re.finditer(rb'\{"config":\{"target":',m)]; meta=json.loads(m[:starts[0]]+b']}'); header=json.loads(next(g)); assert header['metadata']==meta and header['original_sha256']==r['original_sha256']; assert header['order']==[list(x) for x in c.ORDER] and header['fields']==c.F; assert len(starts)==e['trials']==meta['plannedTrials']==len(e['trial_hashes']); assert meta['complete'] and not meta.get('interruptionReason'); identities=set()
  for i,(a,line) in enumerate(zip_longest(starts,g)):
   assert a is not None and line is not None; b=starts[i+1]-1 if i+1<len(starts) else len(m)-2; original=json.loads(m[a:b].rstrip()); rec=json.loads(line); t=c.unpack(rec['trial']); h=c.digest(t); identity=[t['config']['configurationId'],t['scenario'],t['seed']]; assert identity+[h]==e['trial_hashes'][i]; assert tuple(identity) not in identities; identities.add(tuple(identity)); assert h==rec['trial_sha256']==c.digest(original) and t==original
   report=v.validate(dict(meta,trials=[t],plannedTrials=1)); assert report['status']=='PASS',report['issues']; r['trials']+=1; r['rows']+=report['rowsChecked']; r['comparisons']+=report['comparisons']; r['mismatches']+=report['mismatchCount']
 r['status']='PASS'; results.append(r); print(r,flush=True)
(D/'full_study_check.json').write_text(json.dumps(dict(status='PASS',scope='Original and compact byte hashes, metadata, trial identity and semantic hashes, equality with original objects, and per-trial numerical revalidation. Not source provenance or physical paint validation.',datasets=results,total_trials=sum(x['trials'] for x in results),total_rows=sum(x['rows'] for x in results),total_comparisons=sum(x['comparisons'] for x in results)),indent=2))
