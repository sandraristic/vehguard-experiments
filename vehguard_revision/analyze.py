import json, hashlib, mmap, re, itertools, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import binomtest
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data'); out=Path(__file__).parent
files={'main':('vehguard-browser-evidence (16).json','vehguard_main_validation.json'),'sensitivity':('vehguard-browser-evidence(1).json','vehguard_sensitivity_validation.json'),'delay':('vehguard-browser-evidence (1)(2).json','vehguard_delay_validation.json')}
rows=[]; audits=[]; timings=[]; gap_effects=[]; all_durations=[]
budgets=dict(speed=250,steering=200,acceleration=450,assist=500,battery=2200,temperature=2600,range=4500)
for study,(name,report) in files.items():
 p=root/name; r=json.loads((root/report).read_text()); h=hashlib.file_digest(p.open('rb'),'sha256').hexdigest(); assert h==r['sha256'] and r['status']=='PASS'
 with p.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
  starts=[x.start() for x in re.finditer(rb'\{"config":\{"target":',m)]; assert len(starts)==r['trialCount']
  ids=set(); gaps=[]
  for i,start in enumerate(starts):
   end=starts[i+1]-1 if i+1<len(starts) else len(m)-2
   t=json.loads(m[start:end].rstrip()); c=t['config']; identity=(c['configurationId'],t['scenario'],t['seed']); assert identity not in ids;ids.add(identity)
   # Count the common observation grid once, not 21 times.
   grid=sorted({(o['renderedAt'],o['at']) for o in t['observations'] if o['at']>o['renderedAt']})
   from collections import Counter, defaultdict
   counts=Counter((o['renderedAt'],o['at']) for o in t['observations'] if o['at']>o['renderedAt']); assert set(counts.values())=={21}
   durations=np.array([b-a for a,b in grid]); gaps.append(float(durations.max())); all_durations.extend((study,float(v)) for v in durations)
   timings.append(dict(study=study,configurationId=c['configurationId'],scenario=t['scenario'],seed=t['seed'],n=len(durations),min_ms=durations.min(),mean_ms=durations.mean(),median_ms=np.median(durations),p95_ms=np.quantile(durations,.95),p99_ms=np.quantile(durations,.99),max_ms=durations.max(),**{f'gt_{k}':int((durations>k).sum()) for k in (50,100,150)}))
   if t['scenario']!='nominal':
    acc=defaultdict(lambda: [0.,0.,0.])
    for o in t['observations']:
     if t['scenario']!='disconnect' and o['signal']!=c['target']: continue
     if o['sourceMs'] is None: continue
     lo=max(3000,o['renderedAt']); hi=min(12000,o['at'])
     if hi<=lo: continue
     fresh=max(0,min(hi,o['sourceMs']+budgets[o['signal']])-lo); stale=hi-lo-fresh
     for cutoff in (50,100,150,500):
      if o['at']-o['renderedAt']>cutoff: continue
      v=acc[o['policy'],cutoff]; v[0]+=stale*o['accepted']; v[1]+=fresh*(not o['accepted']); v[2]+=fresh
    for (policy,cutoff),(exp,blocked,fresh) in acc.items(): gap_effects.append(dict(study=study,configurationId=c['configurationId'],scenario=t['scenario'],target=c['target'],seed=t['seed'],policy=policy,cutoff_ms=cutoff,exposure=exp,freshBlockedPct=100*blocked/fresh if fresh else np.nan))
   for x in t['signalRows']: rows.append(dict(study=study,**x))
  audits.append(dict(study=study,trials=len(ids),rows=sum(x['study']==study for x in rows),max_observation_interval_ms=max(gaps),sha256=h,validation=r['status']))
d=pd.DataFrame(rows); d.to_csv(out/'signal_metrics.csv',index=False);pd.DataFrame(audits).to_csv(out/'audit.csv',index=False)
# target only, except disconnect: sum durations and pool fresh withholding; latency means remain per-signal.
a=d[(d.signal==d.target)|(d.scenario=='disconnect')].copy(); a.loc[a.scenario=='disconnect','signal']='all'; keys=['study','configurationId','target','fault','scenario','seed','policy','evaluationScale','globalMs','multiplier','delayFactor']; metrics=['exposure','freshBlockedPct','detectionLagMs','recoveryMs']; a=a.groupby(keys,dropna=False).agg(exposure=('exposure','sum'),freshTime=('freshTime','sum'),freshWithheldMs=('falseWarning','sum'),detectionLagMs=('detectionLagMs','mean'),recoveryMs=('recoveryMs','mean')).reset_index(); a['freshBlockedPct']=100*a.freshWithheldMs/a.freshTime.replace(0,np.nan); a.to_csv(out/'trial_metrics.csv',index=False)
gkeys=[x for x in keys if x!='seed']; summary=a.groupby(gkeys)[metrics].agg(['count','mean','std','median','min','max']);summary.columns=['_'.join(x) for x in summary.columns];summary.reset_index().to_csv(out/'descriptive.csv',index=False)
# Main study, fault runs, scale 1, pair by seed. Exact two-sided sign test, Holm across all 42 planned contrasts (including ties). Percentile paired bootstrap CI exploratory.
b=a[(a.study=='main')&(a.scenario!='nominal')&(a.evaluationScale==1)]; rng=np.random.default_rng(20261208); results=[]
for cfg,g in b.groupby('configurationId'):
 for metric in ['exposure','freshBlockedPct']:
  w=g.pivot(index='seed',columns='policy',values=metric)
  for p,q in itertools.combinations(['connection','global','specific'],2):
   delta=(w[p]-w[q]).dropna().to_numpy(); n=len(delta); pos=int((delta>1e-6).sum());neg=int((delta< -1e-6).sum()); ties=n-pos-neg
   pv=binomtest(pos,pos+neg,.5).pvalue if pos+neg else 1.; boot=delta[rng.integers(0,n,(20000,n))].mean(axis=1); lo,hi=np.quantile(boot,[.025,.975]); results.append(dict(configuration=cfg,scenario=g.scenario.iloc[0],target=g.target.iloc[0],metric=metric,policy_a=p,policy_b=q,n=n,mean_difference=delta.mean(),median_difference=np.median(delta),ci_low=lo,ci_high=hi,a_lower=neg,a_higher=pos,ties=ties,paired_dominance=(neg-pos)/n,p_raw=pv))
z=pd.DataFrame(results); order=z.p_raw.sort_values().index; z.loc[order,'p_holm']=np.minimum(1,np.maximum.accumulate(z.loc[order,'p_raw'].to_numpy()*np.arange(len(z),0,-1)));z.to_csv(out/'paired_comparisons.csv',index=False)
# descriptive Pareto on mean exposure and blocked percentage
pareto=[]
for key,g in a[a.scenario!='nominal'].groupby([x for x in gkeys if x!='policy']):
 m=g.groupby('policy')[['exposure','freshBlockedPct']].mean()
 for p,row in m.iterrows():
  dominators=[q for q,r in m.iterrows() if q!=p and (r<=row+1e-6).all() and (r<row-1e-6).any()];pareto.append(dict(zip([x for x in gkeys if x!='policy'],key),policy=p,**row.to_dict(),dominated_by=';'.join(dominators),pareto=not dominators))
pd.DataFrame(pareto).to_csv(out/'pareto.csv',index=False)
pd.DataFrame(timings).to_csv(out/'timing_per_trial.csv',index=False); pd.DataFrame(gap_effects).to_csv(out/'gap_sensitivity.csv',index=False)
td=pd.DataFrame(all_durations,columns=['study','ms']); ts=td.groupby('study').ms.agg(n='size',minimum='min',mean='mean',median='median',p95=lambda x:x.quantile(.95),p99=lambda x:x.quantile(.99),maximum='max',gt50=lambda x:(x>50).sum(),gt100=lambda x:(x>100).sum(),gt150=lambda x:(x>150).sum()); ts.to_csv(out/'timing_summary.csv'); print(ts.to_string())
print(pd.DataFrame(audits).to_string(index=False));print(b.groupby(['configurationId','policy'])[metrics[:2]].agg(['mean','std']).round(3).to_string());print('Holm significant',sum(z.p_holm<.05),'of',len(z));print(z[z.p_holm<.05].to_string(index=False));print('configs',d.groupby('study').configurationId.nunique())

# Verify unfiltered reintegration and compare mean-level ordering for each cutoff.
g=pd.DataFrame(gap_effects); b=a.query("scenario!='nominal' and evaluationScale==1"); join_keys=['study','configurationId','scenario','target','seed','policy']; j=b.merge(g.query('cutoff_ms==500'),on=join_keys,suffixes=('_orig','_recalc'),validate='one_to_one'); assert len(j)==len(b)
for c in ['exposure','freshBlockedPct']: assert (j[c+'_orig']-j[c+'_recalc']).abs().max()<1e-6
m=g.groupby(['study','configurationId','policy','cutoff_ms'])[['exposure','freshBlockedPct']].mean().reset_index(); checks=[]
for (study,cfg), x in m.groupby(['study','configurationId']):
 def relations(k):
  z=x[x.cutoff_ms==k].set_index('policy')[['exposure','freshBlockedPct']]; return {(i,j):tuple(np.where(abs(z.loc[i]-z.loc[j])<=1e-6,0,np.sign(z.loc[i]-z.loc[j]))) for i in z.index for j in z.index if i<j}
 for k in (50,100,150): checks.append(dict(study=study,configurationId=cfg,cutoff_ms=k,ordering_unchanged=relations(k)==relations(500)))
pd.DataFrame(checks).to_csv(out/'gap_ordering.csv',index=False)
