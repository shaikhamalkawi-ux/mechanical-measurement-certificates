"""Public synthetic-only extract of V108 audit/independent_audit.py.
Private archive checks and provider-ledger reaggregation are deliberately excluded.
The finite P3, E-identity and P6 enumeration bodies are retained verbatim.
"""
from pathlib import Path
from itertools import product, combinations
import csv, json, argparse
parser=argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
out=parser.parse_args().out;out.mkdir(parents=True,exist_ok=True)
q={}
# Independent exact exhaustive oracle for P3 on an integer grid. This is finite QA, not proof of general theorem.
# Enumerate each feasible integer sequence and compare minima, rather than call the old verifier.
def metrics(x):
 R=max(x)-min(x);T=sum(abs(b-a) for a,b in zip(x,x[1:])); E=0
 for i,j,k in combinations(range(len(x)),3):
  E=max(E,min(x[j]-x[i],x[j]-x[k]),min(x[i]-x[j],x[k]-x[j]))
 return R,T,E
def independent_formula(I):
 L=max(a for a,b in I);U=min(b for a,b in I);R=max(0,L-U)
 a,b=I[0];T=0;J=[(a,b)]
 for l,u in I[1:]:
  if l>b:T+=l-b;a=b=l
  elif u<a:T+=a-u;a=b=u
  else:a,b=max(l,a),min(u,b)
  J.append((a,b))
 E=max([0]+[max(I[j][0]-max(min(I[i][1] for i in range(j)),min(I[i][1] for i in range(j+1,len(I)))),min(max(I[i][0] for i in range(j)),max(I[i][0] for i in range(j+1,len(I))))-I[j][1]) for j in range(1,len(I)-1)])
 y=[J[-1][0]]
 for l,u in J[-2::-1]:y.append(max(l,min(u,y[-1])))
 y=y[::-1]
 if L<=U:y=[L]*len(I)
 else:y=[min(L,max(U,v)) for v in y]
 assert all(l<=v<=u for (l,u),v in zip(I,y))
 assert metrics(y)==(R,T,E)
 return R,T,E
# 0..2 for lengths 1..5, all six nonempty closed integer endpoint intervals.
ints=list(combinations(range(3),2))+[(i,i) for i in range(3)]
ct=paths=0
for n in range(1,6):
 vals={x:metrics(x) for x in product(range(3),repeat=n)}
 for I in product(ints,repeat=n):
  obs=[vals[x] for x in product(*(range(l,u+1) for l,u in I))]
  target=tuple(min(v[j] for v in obs) for j in range(3)); assert target in obs
  assert independent_formula(I)==target,(I,target)
  ct+=1;paths+=len(obs)
q['P3_integer_grid']={'interval_sequences':ct,'integer_completions':paths,'all_joint_minima_match':True}
# Verify E = min(max drawup, max drawdown) for a separate exact sample family.
N=0
for n in range(1,8):
 for x in product(range(4),repeat=n):
  U=max([0]+[x[j]-x[i] for i,j in combinations(range(n),2)]);D0=max([0]+[x[i]-x[j] for i,j in combinations(range(n),2)])
  assert metrics(x)[2]==min(U,D0);N+=1
q['E_directional_identity_integer_sequences']=N
# P6 all truth tables: exact truth-table reduction, branch counts, all 20 monotone functions including constants.
assign=list(product((0,1),repeat=3)); le=lambda a,b:all(x<=y for x,y in zip(a,b)); funcs=[]
for f in product((0,1),repeat=8):
 if any(f[i]>f[j] for i,a in enumerate(assign) for j,b in enumerate(assign) if le(a,b)):continue
 clauses=[]
 if 0<sum(f)<8:
  for i,a in enumerate(assign):
   if f[i]==0 and not any(i!=j and f[j]==0 and le(a,b) for j,b in enumerate(assign)):
    clauses.append(tuple(k for k in range(3) if a[k]==0))
  assert all(f[i]==int(all(any(a[k] for k in c) for c in clauses)) for i,a in enumerate(assign))
 branch=sum(1+int(2 in c) for c in clauses)
 funcs.append({'truth_table':''.join(map(str,f)),'clauses':';'.join(''.join('RTE'[k] for k in c) for c in clauses),'LP_branches':branch,'constant':sum(f) in (0,8)})
assert len(funcs)==20 and max(f['LP_branches'] for f in funcs)==5
with (out/'P6_monotone_truth_tables.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(funcs[0]));w.writeheader();w.writerows(funcs)
q['P6']={'monotone_truth_tables':len(funcs),'nonconstant':18,'assignment_checks':18*8,'maximum_clauses':max(len(f['clauses'].split(';')) if f['clauses'] else 0 for f in funcs),'maximum_LP_branches':5,'maximum_branch_functions':[f['truth_table'] for f in funcs if f['LP_branches']==5]}
(out/'Independent_Math_QA.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
