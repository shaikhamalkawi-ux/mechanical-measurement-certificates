"""Independent floating-point LP oracle: explicit x,b,e variables (not the browser tableau).
Numerical agreement is a software diagnostic, not a proof of physical premises.
"""
import json, subprocess, random, itertools, sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
P=Path(__file__).resolve().parent

def oracle(z,r,d,selected,th=None,orientation=None):
    n=len(z); ix=list(range(n)); ib=list(range(n,2*n)); ie=list(range(2*n,3*n)); a=[]; rhs=[]
    metrics=list(selected); joint=th is not None; N=3*n+1+(n-1 if 'T' in metrics else 0); v=3*n; t=list(range(v+1,N));
    def add(coeff,val):
        row=np.zeros(N)
        for j,b in coeff:row[j]+=b
        a.append(row); rhs.append(val)
    eq=[]
    for i in range(n):
        row=np.zeros(N); row[ix[i]]=row[ib[i]]=row[ie[i]]=1;eq.append(row)
    for i,di in enumerate(d):
        add([(ib[i+1],1),(ib[i],-1)],di);add([(ib[i],1),(ib[i+1],-1)],di)
    msign=1 if joint else -1
    for key in metrics:
        limit=th[key] if joint else 0
        if key=='T':
            for i,j in enumerate(t):
                for sg in [-1,1]:add([(ix[i+1],sg),(ix[i],-sg),(j,-1)],0)
            add([(j,1) for j in t]+[(v,msign)],limit)
        else:
            for i in range(n-1):
                for j in range(i+1,n):
                    for sg in ([-1,1] if key=='R' else [1 if orientation=='U' else -1]):add([(ix[j],sg),(ix[i],-sg),(v,msign)],limit)
        # ensure nonnegative metric (margin <= threshold for strict branch)
        add([(v,msign)],limit)
    bounds=[(None,None)]*(2*n)+[(-q,q) for q in r]+[(None,None) if joint else (0,None)]+[(0,None)]*len(t)
    bounds[ib[0]]=(0,0)
    c=np.zeros(N);c[v]=-1 if joint else 1
    res=linprog(c,A_ub=np.array(a),b_ub=np.array(rhs),A_eq=np.array(eq),b_eq=np.array(z),bounds=bounds,method='highs')
    if not res.success:raise RuntimeError(res.message)
    return res.x[v]

def main():
    rng=random.Random(96061);cases=[];subsets=[['R','T'],['R','E'],['T','E'],['R','T','E']]
    for i in range(220):
        n=rng.randint(2,9); z=[rng.randint(-20,20)/2 for _ in range(n)];r=[rng.randint(0,5)/2 for _ in range(n)];d=[rng.randint(0,5)/2 for _ in range(n-1)]
        if i%6==0:d=[0]*(n-1)
        th={k:rng.randint(1,40)/2 for k in ['R','T','E']};cases.append(dict(z=z,r=r,d=d,th=th,subsets=subsets))
    # Shift thresholds just above individual minima to stress genuine joint ambiguity.
    for i in range(40):
        n=rng.randint(3,8);z=[rng.randint(-12,12) for _ in range(n)];r=[rng.randint(0,2) for _ in range(n)];d=[rng.randint(1,4) for _ in range(n-1)];R=oracle(z,r,d,['R']);T=oracle(z,r,d,['T']);E=min(oracle(z,r,d,['E'],orientation='U'),oracle(z,r,d,['E'],orientation='D'))
        th={k:round(a,6)+0.5 for k,a in zip(['R','T','E'],[R,T,E])};cases.append(dict(z=z,r=r,d=d,th=th,subsets=subsets))
    cases.append(dict(z=[0,3,3,6],r=[0]*4,d=[1]*3,th={'R':3.5,'T':4.5,'E':1},subsets=subsets))
    js=json.loads(subprocess.run(['node',str(P/'oracle_runner.js')],input=json.dumps(cases),text=True,capture_output=True,check=True).stdout)
    cnt=0;orcount=0;unknown=0;exact_branch=0;dual=0;primal=0;maxerr=0
    for i,(a,b) in enumerate(zip(cases,js)):
        z,r,d,th=(a[k] for k in ['z','r','d','th']);U=oracle(z,r,d,['E'],orientation='U');D=oracle(z,r,d,['E'],orientation='D');expected={'R':oracle(z,r,d,['R']),'T':oracle(z,r,d,['T']),'E':min(U,D),'U':U,'D':D}
        for k,v in expected.items():
            err=abs(float(Fraction(b['minima'][k]))-v);maxerr=max(maxerr,err);assert err<1e-7,(i,k,err);cnt+=1
        for s,q in zip(a['subsets'],b['decisions']):
            margins=[oracle(z,r,d,s,th,ori) for ori in (['U','D'] if 'E' in s else [None])];good=max(margins)<=1e-8; status=q['status'];
            if status=='unresolved':unknown+=1
            else:assert (status=='universal')==good,(i,s,status,margins,a,q);orcount+=1
            if q.get('branches'):
                exact_branch+=1
                for b1 in q['branches']:
                    dual+=b1['status']=='universal';primal+=b1['status']=='counterexample'
    print(json.dumps({'independent_lp_cases':len(cases),'scalar_checks':cnt,'joint_or_checks':orcount,'unresolved':unknown,'joint_requests_requiring_exact_solver':exact_branch,'dual_branches_verified':dual,'primal_branches_verified':primal,'max_absolute_difference':maxerr,'pass':True,'scope':'synthetic software cross-check against SciPy HiGHS; not new experimental validation'},indent=2))
if __name__=='__main__':main()
