from pathlib import Path
from itertools import product
from fractions import Fraction
from collections import defaultdict
import csv, hashlib, io, json, math, random, sys
import numpy as np
from scipy.io import loadmat
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
from inherited_joint_witness import solve
H=lambda b:hashlib.sha256(b).hexdigest()
HERE=Path(__file__).resolve().parent

def wr(rows,p):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def exact_range(z,r,d):
    # Prefix extrema of z_i +/- accumulated budget.
    s=0; R=0; up=-z[0]-r[0]; down=z[0]-r[0]
    for j in range(1,len(z)):
        s+=d[j-1]
        R=max(R,z[j]-s-r[j]+up,-z[j]-s-r[j]+down)
        up=max(up,-z[j]+s-r[j]);down=max(down,z[j]+s-r[j])
    return R

def range_witness(z,r,d,R):
    # Lipschitz majorant of l=z-R-r, using two path sweeps.
    l=[v-R-e for v,e in zip(z,r)]; b=l.copy()
    for i in range(1,len(b)):b[i]=max(b[i],b[i-1]-d[i-1])
    for i in range(len(b)-2,-1,-1):b[i]=max(b[i],b[i+1]-d[i])
    x=[max(0,min(R,v-bi)) for v,bi in zip(z,b)]
    assert all(abs(v-bi-xi)<=ri for v,bi,xi,ri in zip(z,b,x,r))
    assert all(abs(y-a)<=di for a,y,di in zip(b,b[1:],d))
    assert max(x)-min(x)==R
    return x,b

def exact_tv(z,r,d):
    states=(-1,0,1); D={0:0}
    for i,di in enumerate(d):
        delta=z[i+1]-z[i]
        D={p:p*delta-di*abs(p)+max(v-r[i]*abs(p-q) for q,v in D.items()) for p in states}
    return max(v-r[-1]*abs(p) for p,v in D.items())

def brute_dual(z,r,d):
    vals=[]
    for p in product((-1,0,1),repeat=len(d)):
        p0=(0,)+p+(0,)
        vals.append(sum(p[i]*(z[i+1]-z[i])-d[i]*abs(p[i]) for i in range(len(d)))-sum(r[i]*abs(p0[i+1]-p0[i]) for i in range(len(z))))
    return max(vals)

def lp(z,r,d,kind,range_cap=None):
    # Independent primal: x,b,e are explicit variables; gauge b[0]=0.
    # z=x+b+e; range variable upper/lower; absolute first differences epigraph.
    n=len(z); N=4*n+1; ilo=3*n; ihi=3*n+1; it=3*n+2
    eq=lil_matrix((n,N));c=np.zeros(N);rhs=[]; rr=[]
    for i in range(n):eq[i,i]=eq[i,n+i]=eq[i,2*n+i]=1
    def row(pairs,limit):rr.append(pairs);rhs.append(limit)
    for i in range(n):
        row([(i,1),(ihi,-1)],0);row([(ilo,1),(i,-1)],0)
    for i,di in enumerate(d):
        row([(n+i+1,1),(n+i,-1)],di);row([(n+i,1),(n+i+1,-1)],di)
        row([(i+1,1),(i,-1),(it+i,-1)],0);row([(i,1),(i+1,-1),(it+i,-1)],0)
    if range_cap is not None:row([(ihi,1),(ilo,-1)],range_cap)
    A=lil_matrix((len(rr),N));
    for j,pairs in enumerate(rr):
        for i,a in pairs:A[j,i]=a
    bounds=[(None,None)]*n+[(0,0)]+[(None,None)]*(n-1)+[(-ri,ri) for ri in r]+[(None,None)]*2+[(0,None)]*(n-1)
    if kind=='R':c[ihi]=1;c[ilo]=-1
    else:c[it:]=1
    opt=linprog(c,A_ub=A.tocsr(),b_ub=rhs,A_eq=eq.tocsr(),b_eq=z,bounds=bounds,method='highs')
    assert opt.success,opt.message
    x=opt.x[:n];b=opt.x[n:2*n];e=opt.x[2*n:3*n]
    assert np.max(np.abs(x+b+e-np.array(z)))<=1e-6
    assert np.max(np.abs(e)-np.array(r))<=1e-6
    if n>1:assert np.max(np.abs(np.diff(b))-np.array(d))<=1e-6
    if range_cap is not None:assert np.ptp(x)<=range_cap+1e-6
    return float(opt.fun)

def main(raw,out):
    out.mkdir(parents=True,exist_ok=False); rng=random.Random(9604); small=[]; dual=0; zero=0; errR=0.;errT=0.
    for j in range(500):
        n=rng.randint(1,9); z=[rng.randint(-10,10) for _ in range(n)];r=[rng.randint(0,3) for _ in z];d=[rng.randint(0,4) for _ in range(n-1)]
        R=exact_range(z,r,d);T=exact_tv(z,r,d);range_witness(z,r,d,R)
        a=lp(z,r,d,'R');b=lp(z,r,d,'T');errR=max(errR,abs(a-R));errT=max(errT,abs(b-T));assert abs(a-R)<1e-7 and abs(b-T)<1e-7
        if n<=7:assert T==brute_dual(z,r,d);dual+=1
        old=solve([v-e for v,e in zip(z,r)],[v+e for v,e in zip(z,r)])[0]; assert (exact_range(z,r,[0]*(n-1)),exact_tv(z,r,[0]*(n-1)))==old[:2];zero+=1
        small.append(dict(case=j,z=str(z),r=str(r),d=str(d),R=R,T=T,lp_R=a,lp_T=b,zero_drift_parity=True,dual_enumerated=n<=7))
    assert exact_range([0,3,3,6],[0]*4,[1]*3)==3 and exact_tv([0,3,3,6],[0]*4,[1]*3)==4
    assert lp([0,3,3,6],[0]*4,[1]*3,'T',3)==5
    wr(small,out/'small_oracles.csv')
    reg=list(csv.DictReader((HERE/'source_register.csv').open()));assert len(reg)==40
    metrics=[];dec=[];receipts=[];archive_lp=[];counts=defaultdict(lambda:[0]*10);invalid=0;maxref=0
    for row in reg:
        p=raw/(row['filename']+'.bin');p=p if p.exists() else raw/row['filename'];data=p.read_bytes();assert H(data)==row['sha256'] and len(data)==int(row['bytes'])
        arr=np.asarray(loadmat(io.BytesIO(data),variable_names=['hyst'])['hyst'],dtype='<f8');assert arr.shape==(571,2) and np.isfinite(arr).all() and H(arr.tobytes(order='C'))==row['array_sha256']
        receipts.append(dict(condition=row['condition'],filename=row['filename'],sha256=H(data),array_sha256=H(arr.tobytes(order='C'))))
        ratios=[float(x).as_integer_ratio() for x in arr[:,0]];n=len(ratios);D=math.lcm(40*(n-1),*(b for a,b in ratios));x=[a*(D//b) for a,b in ratios]
        fullR=max(x)-min(x);fullT=sum(abs(a-b) for a,b in zip(x,x[1:]))
        for q in (Fraction(1,20),Fraction(1,10)):
            Q=int(q*D);r=Q//2;assert Q==2*r and Q%(n-1)==0;step=Q//(n-1)
            for pattern in ('ramp','tent'):
                bias=[-r+step*(i if pattern=='ramp' else min(i,n-1-i)) for i in range(n)];e=[r if i%2==0 else -r for i in range(n)]
                zfull=[a+b+c for a,b,c in zip(x,bias,e)];assert max(map(abs,bias))<=r and all(abs(a-b)<=step for a,b in zip(bias,bias[1:]))
                for frac,pos in [(0.,0.)]+list(product((.1,.3),(.15,.5,.85))):
                    m=round(frac*n);s=1+round(pos*(n-m-2)) if m else 0;v=[i for i in range(n) if not s<=i<s+m];z=[zfull[i] for i in v];d=[step*(j-i) for i,j in zip(v,v[1:])];rv=[r]*len(z)
                    R=exact_range(z,rv,d);T=exact_tv(z,rv,d);range_witness(z,rv,d,R)
                    boxR,boxT,_=solve([a-Q for a in z],[a+Q for a in z])[0];badR,badT,_=solve([a-r for a in z],[a+r for a in z])[0]
                    assert boxR<=R<=fullR and boxT<=T<=fullT
                    assert R<=badR and T<=badT
                    invalid+=int(badR>fullR or badT>fullT)
                    metrics.append(dict(condition=row['condition'],q_um=float(q),pattern=pattern,frac=frac,pos=pos,n_retained=len(z),full_R_um=fullR/D,full_T_um=fullT/D,box_R_um=boxR/D,box_T_um=boxT/D,drift_R_um=R/D,drift_T_um=T/D,invalid_common_R_um=badR/D,invalid_common_T_um=badT/D))
                    if q==Fraction(1,20) and pattern=='ramp' and frac==.1 and pos==.5:
                        zz=np.array([a/D for a in z]);zz-=zz[0]; rr=[r/D]*len(z);dd=[a/D for a in d]
                        lpR=lp(zz,rr,dd,'R');lpT=lp(zz,rr,dd,'T');conditional=lp(zz,rr,dd,'T',R/D+1e-8)
                        assert abs(lpR-R/D)<1e-6 and abs(lpT-T/D)<1e-6 and conditional>=T/D-1e-6
                        archive_lp.append(dict(condition=row['condition'],R_exact=R/D,T_exact=T/D,R_lp=lpR,T_lp=lpT,T_at_R_min=conditional,tradeoff=conditional-T/D,cap_relaxation_um=1e-8))
                    for a in (Fraction(1,2),Fraction(1),Fraction(2),Fraction(5),Fraction(10)):
                        A=a*D
                        f=lambda r,t:(int(r>=A),int(t>=A),int(r>=A and t>=4*A))
                        b0=f(boxR,boxT);b1=f(R,T);true=f(fullR,fullT);bad=f(badR,badT)
                        assert all(u<=w<=y for u,w,y in zip(b0,b1,true))
                        dec.append(dict(condition=row['condition'],q_um=float(q),pattern=pattern,frac=frac,pos=pos,a_um=float(a),**{f'{tag}_{k}':vv for tag,ff in [('full',true),('box',b0),('drift',b1),('invalid_common',bad)] for k,vv in zip(['R','T','RT_AND'],ff)}))
                        key=(float(q),'MASKED' if frac else 'CONTROL',float(a));vv=[1,*b0,*b1,*true];vsum=counts[key];
                        for i,y in enumerate(vv):vsum[i]+=y
    wr(receipts,out/'source_receipts.csv');wr(metrics,out/'metric_ledger.csv');wr(dec,out/'decision_ledger.csv');wr(archive_lp,out/'archive_lp.csv')
    summary=[]
    for (q,scope,a),v in sorted(counts.items()):summary.append(dict(q_um=q,scope=scope,a_um=a,count=v[0],**{f'{tag}_{k}':vv for tag,ff in [('box',v[1:4]),('drift',v[4:7]),('full',v[7:10])] for k,vv in zip(['R','T','RT_AND'],ff)}))
    wr(summary,out/'summary.csv')
    qa=dict(small_LP_cases=len(small),small_max_range_gap=errR,small_max_T_gap=errT,ternary_dual_enum_cases=dual,zero_drift_parity=zero,counterexample=dict(z=[0,3,3,6],r=[0]*4,d=[1]*3,R_min=3,T_min=4,T_at_R_min=5),source_count=len(receipts),masked=len([a for a in metrics if a['frac']]),controls=len([a for a in metrics if not a['frac']]),threshold_rows=len(dec),range_witness_checks=len(metrics)+len(small),archive_LP_cases=len(archive_lp),archive_max_range_gap=max(abs(a['R_exact']-a['R_lp']) for a in archive_lp),archive_max_T_gap=max(abs(a['T_exact']-a['T_lp']) for a in archive_lp),archive_tradeoff_gt_1e_6=sum(a['tradeoff']>1e-6 for a in archive_lp),invalid_constant_offset_exceeds_full_R_or_T=invalid,nesting_or_reference_violations=0,physical_calibration=False,independent_experiment=False,sharp_E_general=False)
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(*summary,sep='\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
