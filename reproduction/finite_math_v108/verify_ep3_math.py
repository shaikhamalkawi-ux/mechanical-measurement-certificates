from itertools import product
from fractions import Fraction
from collections import Counter
import json, random
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out;out.mkdir(parents=True,exist_ok=True)

def metrics(y):
    k=len(y)
    R=max(y)-min(y) if k else 0
    T=sum(abs(y[i+1]-y[i]) for i in range(k-1))
    E=max([0]+[min(y[j]-y[i],y[j]-y[h]) for i in range(k) for j in range(i+1,k) for h in range(j+1,k)]+[min(y[i]-y[j],y[h]-y[j]) for i in range(k) for j in range(i+1,k) for h in range(j+1,k)])
    return (R,T,E)

def interval_formula(I):
    R=max(0,max(a for a,b in I)-min(b for a,b in I))
    J=I[0];T=0
    for a,b in I[1:]:
        jl,ju=J
        if b<jl:
            T+=jl-b;J=(b,b)
        elif a>ju:
            T+=a-ju;J=(a,a)
        else:J=(max(a,jl),min(b,ju))
    E=0
    for j in range(1,len(I)-1):
        a,b=I[j]
        low_prev=min(v for u,v in I[:j]);low_after=min(v for u,v in I[j+1:])
        high_prev=max(u for u,v in I[:j]);high_after=max(u for u,v in I[j+1:])
        E=max(E,a-max(low_prev,low_after),min(high_prev,high_after)-b)
    return (R,T,E)

types=[(a,b) for a in range(-1,3) for b in range(a,3)]
cases=paths=0
for k in range(1,5):
    for I in product(types, repeat=k):
        predicted=interval_formula(I)
        observed=list(product(*(range(a,b+1) for a,b in I)))
        possible=[metrics(y) for y in observed]
        minima=tuple(min(x[i] for x in possible) for i in range(3))
        assert minima==predicted,(I,'bad scalar',minima,predicted)
        assert minima in possible,(I,'no common witness',minima)
        cases+=1;paths+=len(observed)
# Exact trapezoid box corner DP oracle, including closed path and end-point coupling.
def weight(p,q):
    xp,fp=p;xq,fq=q
    return Fraction(fp+fq,2)*(xq-xp)
def corners(x0,x1,f0,f1):
    return tuple(dict.fromkeys((x,f) for x in (x0,x1) for f in (f0,f1)))
def dp(V,closed):
    ranges=[]
    for start in V[0]:
      state={start:(Fraction(0),Fraction(0))}
      for nodes in V[1:]:
        state={q:(min(l+weight(p,q) for p,(l,u) in state.items()),max(u+weight(p,q) for p,(l,u) in state.items())) for q in nodes}
      if closed:
        ranges.append((min(l+weight(q,start) for q,(l,u) in state.items()), max(u+weight(q,start) for q,(l,u) in state.items())))
      else:ranges.append((min(x[0] for x in state.values()),max(x[1] for x in state.values())))
    return (min(x[0] for x in ranges),max(x[1] for x in ranges))
rng=random.Random(20261211);cornerchecks=0
for _ in range(300):
    V=[]
    for i in range(3):
      x0=rng.randrange(-2,3);x1=x0+rng.randrange(0,3)
      f0=rng.randrange(-2,3);f1=f0+rng.randrange(0,3)
      V.append(corners(x0,x1,f0,f1))
    for closed in (False,True):
      allvals=[]
      for walk in product(*V):
        val=sum((weight(walk[i],walk[i+1]) for i in range(2)),Fraction(0))
        if closed:val+=weight(walk[-1],walk[0])
        allvals.append(val)
      assert dp(V,closed)==(min(allvals),max(allvals)),(V,closed,dp(V,closed))
      cornerchecks+=1
# independent enumeration of 256 functions on three predicates.
truths=list(product((0,1),repeat=3))
counts=Counter()
for truthvals in product((0,1),repeat=8):
 if any(truthvals[i]>truthvals[j] for i,x in enumerate(truths) for j,y in enumerate(truths) if all(a<=b for a,b in zip(x,y))):continue
 if len(set(truthvals))==1:n=0
 else:
  maxfalse=[x for i,x in enumerate(truths) if truthvals[i]==0 and not any(truthvals[j]==0 and x!=y and all(a<=b for a,b in zip(x,y)) for j,y in enumerate(truths))]
  n=sum(2 if x[2]==0 else 1 for x in maxfalse)
 counts[n]+=1
assert dict(sorted(counts.items()))=={0:2,1:3,2:5,3:7,4:2,5:1}
# P6 archetypal joint case using exact rational witnesses.
xR=(Fraction(0),Fraction(2),Fraction(1),Fraction(3))
xT=(Fraction(0),Fraction(2),Fraction(2),Fraction(4))
xFail=(Fraction(0),Fraction(2),Fraction(3,2),Fraction(7,2))
assert metrics(xR)[:2]==(3,5)
assert metrics(xT)[:2]==(4,4)
assert metrics(xFail)[:2]==(Fraction(7,2),Fraction(9,2))
assert metrics(xFail)[0]<Fraction(18,5) and metrics(xFail)[1]<Fraction(23,5)
output={
'P3_interval_cases':cases,
'P3_integer_completions':paths,
'P3_incorrect_minima':0,
'P3_missing_joint_witness':0,
'P4_exact_fraction_vertex_vs_DP_checks':cornerchecks,
'P4_mismatches':0,
'P6_all_monotone_truth_tables':sum(counts.values()),
'P6_branch_count_distribution':dict(sorted(counts.items())),
'P6_original_joint_example_exact_paths':3,
'qualifier':'Finite exact arithmetic under enumerated rational/integer fixtures; not a universal proof or independent human referee.'}
(out/'REFEREE_FINITE_MATH_QA.json').write_text(json.dumps(output,indent=2))
print(json.dumps(output,indent=2))
