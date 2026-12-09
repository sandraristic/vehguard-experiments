import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

BUDGETS = dict(speed=250, steering=200, acceleration=450, assist=500, battery=2200, temperature=2600, range=4500)
PERIODS = dict(speed=50, steering=50, acceleration=100, assist=100, battery=1000, temperature=1000, range=2000)
POLICIES = ('connection', 'global', 'specific')
METRICS = ('exposure', 'freshTime', 'staleTime', 'falseWarning', 'freshBlockedPct', 'firstStaleMs', 'firstWarningMs', 'warningOffsetMs', 'detectionLagMs', 'firstFreshAfterFaultMs', 'recoveryMs', 'restorationAfterFreshMs')
TOL = 1e-6

def require(condition, message):
    if not condition:
        raise ValueError(message)

def number(v):
    return type(v) in (int, float) and math.isfinite(v)

def equal(a, b):
    return (a is None and b is None) or (number(a) and number(b) and abs(a-b) <= TOL)

def calculate(intervals, budget, affected):
    # Partition each observed interval at reference expiry and fault boundaries.
    totals = defaultdict(float)
    stale_events, warning_events, detected, fresh_after, accepted_after = [], [], [], [], []
    for o in intervals:
        source = o['sourceMs']
        if source is None:
            continue
        lo, hi = max(3000, o['renderedAt']), min(12000, o['at'])
        if hi <= lo:
            continue
        expiry = source + budget
        cuts = sorted({lo, hi, *(x for x in (expiry, 4000, 8000) if lo < x < hi)})
        for a, b in zip(cuts, cuts[1:]):
            fresh = (a+b)/2 <= expiry
            totals['freshTime' if fresh else 'staleTime'] += b-a
            if fresh and not o['accepted']:
                totals['falseWarning'] += b-a
            if not fresh and o['accepted']:
                totals['exposure'] += b-a
            if affected and 4000 <= a < 8000:
                if not fresh: stale_events.append(a)
                if not o['accepted']: warning_events.append(a)
                if not fresh and not o['accepted']: detected.append(a)
        if affected and source >= 8000 and lo >= 8000 and lo <= expiry:
            fresh_after.append(lo)
            if o['accepted']: accepted_after.append(lo)
    first = lambda values: min(values) if values else None
    stale, warning, detection, fresh = map(first, (stale_events, warning_events, detected, fresh_after))
    recovered = first(accepted_after) if stale is not None or warning is not None else None
    diff = lambda a,b: a-b if a is not None and b is not None else None
    return {**{k: totals[k] for k in METRICS[:4]}, 'freshBlockedPct': 100*totals['falseWarning']/totals['freshTime'] if totals['freshTime'] else None,
            'firstStaleMs': stale, 'firstWarningMs': warning, 'warningOffsetMs': diff(warning, stale), 'detectionLagMs': diff(detection, stale),
            'firstFreshAfterFaultMs': fresh, 'recoveryMs': diff(recovered,8000), 'restorationAfterFreshMs': diff(recovered,fresh)}

def validate(data):
    require(isinstance(data,dict) and data.get('version') == '3.0.0', 'Only v3.0.0 evidence is supported.')
    require(data.get('referenceBudgets') == BUDGETS, 'Unexpected reference budgets.')
    trials = data.get('trials')
    require(isinstance(trials,list) and trials, 'No trials to validate.')
    report = dict(status='PASS', validator='1.0', tolerance=TOL, trialCount=len(trials), rowsChecked=0, comparisons=0, mismatchCount=0, issues=[], examples=[], scope='Corrected per-signal metrics, observed interval coverage and policy decisions; not trace authenticity, legacy summary, physical paint or scientific validity.')
    def issue(message):
        report['mismatchCount'] += 1
        if len(report['issues']) < 100: report['issues'].append(message)
    identities = set()
    for i, trial in enumerate(trials):
        cfg, scenario, seed = trial['config'], trial['scenario'], trial['seed']
        require(scenario in ('nominal','replay','silence','jitter','disconnect') and cfg['target'] in BUDGETS, 'Invalid scenario/target')
        require(all(number(cfg[k]) and cfg[k]>0 for k in ('referenceScale','globalMs','multiplier')), 'Invalid configuration')
        identity=(cfg.get('configurationId'),scenario,seed)
        if identity in identities: issue(f'Trial {i+1}: duplicate trial identity')
        identities.add(identity)
        groups = defaultdict(list)
        for o in trial['observations']:
            p,s,a,b,source = (o[k] for k in ('policy','signal','renderedAt','at','sourceMs'))
            # Zero-duration observations are valid; they contribute no measured time.
            require(p in POLICIES and s in BUDGETS and number(a) and number(b) and 0<=a<=b<=12000 and b-a<=500+TOL, 'Invalid observation interval')
            require(source is None or (number(source) and 0<=source<=a), 'Invalid source timestamp')
            require(type(o['accepted']) is bool and type(o['connected']) is bool, 'Invalid observation flags')
            connected = not (scenario=='disconnect' and 4000<=a<8000)
            expected = source is not None and connected and (p=='connection' or a-source <= (cfg['globalMs'] if p=='global' else PERIODS[s]*cfg['multiplier']))
            if o['connected'] != connected or o['accepted'] != expected: issue(f'Trial {i+1}: {p}/{s} decision mismatch at {a}')
            groups[p,s].append(o)
        rows = {}
        scales = set((.75,1,1.25,cfg['referenceScale']))
        for row in trial['signalRows']:
            key=(row['policy'],row['signal'],row['evaluationScale'])
            if key in rows: issue(f'Trial {i+1}: duplicate result row {key}')
            rows[key]=row
            if any(row.get(k)!=v for k,v in cfg.items()) or row.get('scenario')!=scenario or row.get('seed')!=seed: issue(f'Trial {i+1}: row metadata mismatch {key}')
        expected_keys={(p,s,scale) for p in POLICIES for s in BUDGETS for scale in scales}
        if set(rows)!=expected_keys: issue(f'Trial {i+1}: missing or unexpected result rows')
        for p in POLICIES:
            for s in BUDGETS:
                obs=groups[p,s]
                if not obs or abs(obs[0]['renderedAt'])>TOL or abs(obs[-1]['at']-12000)>TOL or any(abs(x['at']-y['renderedAt'])>TOL for x,y in zip(obs,obs[1:])): issue(f'Trial {i+1}: incomplete or unordered intervals {p}/{s}')
                for scale in sorted(scales):
                    key=(p,s,scale)
                    if key not in rows: continue
                    predicted=calculate(obs,BUDGETS[s]*scale,scenario!='nominal' and (scenario=='disconnect' or s==cfg['target']))
                    report['rowsChecked']+=1
                    for metric,value in predicted.items():
                        actual=rows[key].get(metric)
                        match=metric in rows[key] and equal(actual,value)
                        report['comparisons']+=1
                        example=dict(trial=i+1,scenario=scenario,seed=seed,policy=p,signal=s,scale=scale,metric=metric,application=actual,python=value,difference=actual-value if number(actual) and number(value) else None,match=match)
                        if len(report['examples'])<36 or (not match and len(report['examples'])<136): report['examples'].append(example)
                        if not match: issue(f'Trial {i+1}: {key} {metric}: application={actual}, Python={value}')
    planned=data.get('plannedTrials')
    complete=data.get('complete') is True and type(planned) is int and planned==len(trials) and not data.get('interruptionReason')
    report['complete']=complete
    report['status']='FAIL' if report['mismatchCount'] else 'PASS' if complete else 'INCONCLUSIVE'
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('evidence',nargs='?',type=Path); p.add_argument('--output',type=Path); a=p.parse_args()
    try:
        raw=a.evidence.read_bytes() if a.evidence else sys.stdin.buffer.read()
        result=validate(json.loads(raw)); result['sha256']=hashlib.sha256(raw).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError) as e:
        result=dict(status='INCONCLUSIVE',error=str(e),scope='Evidence could not be validated.')
    out=json.dumps(result,ensure_ascii=True,allow_nan=False)
    if a.output: a.output.write_text(out+'\n')
    else: print(out)
if __name__=='__main__': main()
