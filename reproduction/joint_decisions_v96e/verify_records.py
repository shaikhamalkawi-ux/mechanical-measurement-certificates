"""Verify every stored certificate, branch coverage and query/formula binding, without solving an LP."""
import csv,json,sys
from collections import defaultdict
from pathlib import Path
from run import verify, MET, minima, false_sets, monotone_tables
p=Path(sys.argv[1]);case_list=list(map(json.loads,(p/'certificate_inputs.jsonl').read_text().splitlines()));cases={r['case']:(r['z'],r['r'],r['d'],r['scale']) for r in case_list};assert len(cases)==len(case_list)
records=list(map(json.loads,(p/'certificates.jsonl').read_text().splitlines()));rows=list(csv.DictReader((p/'joint_decision_ledger.csv').open()));ledger={int(row['query']):row for row in rows};assert len(ledger)==len(rows)
groups=defaultdict(list)
for rec in records:
    row=ledger[rec['query']];assert rec['case']==row['case'] and rec['subset']==row['subset'];z,r,d,scale=cases[rec['case']];assert scale>0 and len(z)==len(r)==len(d)+1 and min(r)>=0 and all(x>=0 for x in d)
    assert set(rec['thresholds'])==set(rec['subset']);assert all(a>0 for a in rec['thresholds'].values());assert all(float(row['a'+a])==t/scale for a,t in rec['thresholds'].items())
    groups[rec['query']].append(rec)
assert set(groups)==set(ledger)
for q,rr in groups.items():
    row=ledger[q];lp=int(row['LP_branches']);a=rr[0];assert all(r['thresholds']==a['thresholds'] for r in rr)
    if lp==0:assert len(rr)==1 and a['kind'] in ('individual','nominal') and 'orientation' not in a
    else:
        assert len(rr)==lp and all(r['kind'] in ('dual','primal','unresolved') for r in rr)
        assert sorted(r['orientation'] for r in rr)==(['D','U'] if 'E' in a['subset'] else ['N'])
v,counts=verify(cases,records);assert set(v)==set(ledger)
for q,row in ledger.items():assert v[q]==int(row['exact'])
bycase=defaultdict(dict)
for row in rows:
    if row['panel']=='SMALL':bycase[row['case']][tuple(row['subset'])]=int(row['exact'])
formulas=list(csv.DictReader((p/'small_monotone_formulas.csv').open()));tables=monotone_tables();seen=set();cache={}
for row in formulas:
    key=(row['case'],int(row['table']));assert key not in seen;seen.add(key);f=tables[key[1]];assert row['truth_table']==''.join(map(str,f));ss=false_sets(f);assert row['false_sets']==';'.join(''.join(x) for x in ss)
    for a in range(8):assert (not f[a])==any(all(not a&(1<<MET.index(m)) for m in s) for s in ss)
    vs=[bycase[key[0]][s] for s in ss];assert int(row['exact'])==(0 if 0 in vs else (-1 if -1 in vs else 1))
assert len(seen)==len(bycase)*len(tables)
print(json.dumps({'verified_decisions':len(v),'proof_records':len(records),'kinds':counts,'unresolved_decisions':sum(x==-1 for x in v.values()),'verified_formula_rows':len(seen),'optimizer_calls':0,'note':'shared exact LP constraint builder and metric code; independently read stored records'},indent=2))
