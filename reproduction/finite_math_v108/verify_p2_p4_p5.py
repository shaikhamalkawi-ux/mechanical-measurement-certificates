"""Independent finite oracles for P2/P4/P5. Not a raw experiment or proof of global novelty."""
import itertools as it, json
from pathlib import Path
import argparse
from fractions import Fraction as Q
import numpy as np
from scipy.optimize import linprog
rng=np.random.default_rng(20261211)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out;out.mkdir(parents=True,exist_ok=True)

def W(path,closed=False):
    edges=list(zip(path,path[1:]))
    if closed:edges.append((path[-1],path[0]))
    return sum(Q(f+g,2)*(y-x) for (x,f),(y,g) in edges)
# P2 verify coefficients by perturbing individual missing values on both channels, open and closed.
c=0
for _ in range(128):
    n=int(rng.integers(3,8)); p=[tuple(map(int,x)) for x in rng.integers(-4,5,(n,2))]
    for i in range(1,n-1):
        for coord in range(2):
            y=list(p); v=list(y[i]);v[coord]+=1;y[i]=tuple(v)
            exp=Q((p[i+1][0]-p[i-1][0]) if coord==1 else (p[i-1][1]-p[i+1][1]),2)
            for cl in (False,True): assert W(y,cl)-W(p,cl)==exp;c+=1
# P4 independent exhaustive exact corner product vs path DP.
num=0;corners=0
for _ in range(128):
    n=int(rng.integers(2,7)); boxes=[]
    for j in range(n):
        x=sorted(map(int,rng.integers(-3,4,2)));f=sorted(map(int,rng.integers(-3,4,2)))
        boxes.append(list(set(it.product(x,f))))
    paths=list(it.product(*boxes));corners+=len(paths)
    for closed in (False,True):
        v=[W(p,closed) for p in paths]
        extrema=[]
        for first in boxes[0]:
            lo=hi={first:Q(0)}
            for nxt in boxes[1:]:
                lo2={q:min(s+W([p,q]) for p,s in lo.items()) for q in nxt};hi2={q:max(s+W([p,q]) for p,s in hi.items()) for q in nxt};lo,hi=lo2,hi2
            extrema.extend((min(s+(W([p,first]) if closed else 0) for p,s in lo.items()),max(s+(W([p,first]) if closed else 0) for p,s in hi.items())))
        assert min(extrema)==min(v) and max(extrema)==max(v);num+=1
# P5 independent LP: x and e variables, gauge x[0]=0, |(z_i+1-z_i)-(x_i+1-x_i)-(e_i+1-e_i)|<=d_i.
# For R/U/D use all pair inequalities, not the published prefix implementation. For T use edge epigraphs.
checks=0;maxerr=0
for _ in range(160):
    n=int(rng.integers(1,8));z=rng.integers(-8,9,n).tolist();r=rng.integers(0,4,n).tolist();d=rng.integers(0,4,n-1).tolist();s=[0]+np.cumsum(d).tolist()
    rise=max([0]+[z[j]-z[i]-(s[j]-s[i])-r[i]-r[j] for i,j in it.combinations(range(n),2)]);fall=max([0]+[z[i]-z[j]-(s[j]-s[i])-r[i]-r[j] for i,j in it.combinations(range(n),2)])
    def dual(p):
        pp=(0,)+p+(0,)
        return sum(a*(z[i+1]-z[i])-d[i]*abs(a) for i,a in enumerate(p))-sum(r[i]*abs(pp[i+1]-pp[i]) for i in range(n))
    T=max(dual(p) for p in it.product((-1,0,1),repeat=n-1))
    expected={'R':max(rise,fall),'U':rise,'D':fall,'T':T}
    for name in expected:
        m=2*n+(n-1 if name=='T' else 1)
        if m==2*n: # singleton T
            assert T==0;checks+=1;continue
        A=[];B=[]
        for i in range(n-1):
            a=np.zeros(m);a[i+1]=1;a[i]=-1;a[n+i+1]=1;a[n+i]=-1
            A.extend((a,-a));B.extend((z[i+1]-z[i]+d[i],-z[i+1]+z[i]+d[i]))
        cvec=np.zeros(m);cvec[2*n:]=1
        if name=='T':
            for i in range(n-1):
                for sign in (-1,1):
                    a=np.zeros(m);a[i+1]=sign;a[i]=-sign;a[2*n+i]=-1;A.append(a);B.append(0)
        else:
            for i,j in it.combinations(range(n),2):
                for sign in ((1,-1) if name=='R' else (1,) if name=='U' else (-1,)):
                    a=np.zeros(m);a[j]=sign;a[i]=-sign;a[-1]=-1;A.append(a);B.append(0)
        res=linprog(cvec,A_ub=np.array(A) if A else None,b_ub=B if B else None,bounds=[(0,0)]+[(None,None)]*(n-1)+[(-x,x) for x in r]+[(0,None)]*(m-2*n),method='highs')
        assert res.success,(name,res.message);err=abs(res.fun-expected[name]);assert err<1e-8;maxerr=max(maxerr,err);checks+=1
res={'P2_exact_unit_perturbations':c,'P4_exact_open_closed_checks':num,'P4_corner_path_count_per_variant':corners,'P5_cases':160,'P5_independent_LP_value_checks':checks,'P5_max_abs_discrepancy':maxerr,'scope':'Finite software QA: LP numerical oracle, not exact LP certificates or independent experimental observations.'}
(out/'Additional_Math_QA.json').write_text(json.dumps(res,indent=2));print(res)
