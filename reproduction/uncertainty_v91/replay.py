"""V91: exact integer interval travel audit on verified provider-processed loops.
Usage: python replay.py /path/to/40_original_mats /new/output/directory
"""
import csv,hashlib,json,math,sys,platform,itertools,random
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from scipy.io import loadmat
from scipy.optimize import linprog
R=Path(__file__).resolve().parent
H=lambda x:hashlib.sha256(x).hexdigest()

def clip(t,a,b):return min(max(t,a),b)
def interval_min(lo,hi):
    """m_i+dist(t,[a_i,b_i]) value function on I_i; reconstruct a minimizer."""
    a,b=lo[0],hi[0];cost=0;states=[(a,b)]
    for l,u in zip(lo[1:],hi[1:]):
        if l>b:cost+=l-b;a=b=l
        elif u<a:cost+=a-u;a=b=u
        else:a,b=max(a,l),min(b,u)
        states.append((a,b))
    y=[a]
    for l,u in reversed(states[:-1]):y.append(clip(y[-1],l,u))
    y.reverse();assert all(l<=t<=u for t,l,u in zip(y,lo,hi));assert sum(abs(v-u) for u,v in zip(y,y[1:]))==cost
    # Simultaneously attain the minimum range by clipping a minimum-TV path.
    L=max(lo);U=min(hi);a,b=(U,L) if U<L else (L,L)
    y=[clip(t,a,b) for t in y];assert all(l<=t<=u for t,l,u in zip(y,lo,hi));assert sum(abs(v-u) for u,v in zip(y,y[1:]))==cost
    assert max(y)-min(y)==max(0,L-U)
    return cost,y

def excursion(x):
    n=len(x);p=[x[0]];q=[x[0]];r=[x[-1]];s=[x[-1]]
    for v in x[1:]:p.append(min(p[-1],v));q.append(max(q[-1],v))
    for v in reversed(x[:-1]):r.append(min(r[-1],v));s.append(max(s[-1],v))
    r.reverse();s.reverse()
    return max([0]+[max(min(x[j]-p[j-1],x[j]-r[j+1]),min(q[j-1]-x[j],s[j+1]-x[j])) for j in range(1,n-1)])

def brute(lo,hi):
    # independent exact DP across all integer points in small intervals
    d={x:0 for x in range(lo[0],hi[0]+1)}
    for a,b in zip(lo[1:],hi[1:]):d={x:min(v+abs(x-z) for z,v in d.items()) for x in range(a,b+1)}
    return min(d.values())

def lp(lo,hi):
    n=len(lo);A=np.zeros((2*(n-1),2*n-1));
    for j in range(n-1):
        A[2*j,j]=-1;A[2*j,j+1]=1;A[2*j,n+j]=-1
        A[2*j+1,j]=1;A[2*j+1,j+1]=-1;A[2*j+1,n+j]=-1
    r=linprog(np.r_[np.zeros(n),np.ones(n-1)],A_ub=A,b_ub=np.zeros(2*(n-1)),bounds=list(zip(lo,hi))+[(0,None)]*(n-1),method='highs');assert r.success
    return r.fun

def partition_dp(z,e):
    # Independent O(n^2) truncated-variation calculation (floating check).
    d=np.zeros(len(z));z=np.asarray(z,float)
    for j in range(1,len(z)):d[j]=np.max(d[:j]+np.maximum(0,np.abs(z[j]-z[:j])-2*e))
    return max(d)

def scale_x(x):
    ratios=[float(z).as_integer_ratio() for z in x];D=math.lcm(20,*(b for a,b in ratios));return [a*(D//b) for a,b in ratios],D

def tests():
    rng=random.Random(910001);n_brute=n_lp=0
    for k in range(1000):
        n=rng.randrange(2,10);lo=[rng.randrange(-7,8) for _ in range(n)];hi=[l+rng.randrange(0,7) for l in lo]
        t,y=interval_min(lo,hi);assert t==brute(lo,hi);n_brute+=1
        if k<100:assert abs(t-lp(lo,hi))<1e-8;n_lp+=1
    return n_brute,n_lp

def main():
    raw,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=False)
    for line in (R/'PRE_EXECUTION_SHA256.txt').read_text().splitlines():
        h,n=line.split(maxsplit=1);assert H((R/n.strip()).read_bytes())==h
    b,l=tests();regs=list(csv.DictReader((R/'source_register.csv').open()));assert len(regs)==40
    roster=[];rows=[];n_partition=0;max_dp_diff=0;arrays=set();missing=[]
    for reg in regs:
        p=raw/(reg['filename']+'.bin')
        if not p.exists():p=raw/reg['filename']
        if not p.exists():missing.append(reg['condition']);continue
        data=p.read_bytes();assert len(data)==int(reg['bytes']) and H(data)==reg['sha256'],reg['condition']
        y=np.asarray(loadmat(p,variable_names=['hyst'])['hyst'],dtype=float)
        assert y.shape==(571,2) and np.isfinite(y).all();ah=H(y.astype('<f8').tobytes(order='C'));assert ah==reg['array_sha256'] and ah not in arrays;arrays.add(ah)
        x=y[:,0];ix,D=scale_x(x);n=len(ix);fulltv=sum(abs(u-v) for u,v in zip(ix,ix[1:]));fullr=max(ix)-min(ix);fulle=excursion(ix)
        assert fulltv>0
        roster.append(dict(condition=reg['condition'],source_sha256=reg['sha256'],array_sha256=ah,role_S11=reg['role'],samples=n,scale_denominator=str(D),full_travel_um=fulltv/D,full_range_um=fullr/D,full_excursion_um=fulle/D))
        for frac,pos in [(0.,0.)]+list(itertools.product((.1,.3),(.15,.5,.85))):
            m=round(frac*n);s=1+round(pos*(n-m-2)) if m else 0;v=[i for i in range(n) if not s<=i<s+m];z=[ix[i] for i in v];zfloat=x[v]
            tv=sum(abs(u-w) for u,w in zip(z,z[1:]));rg=max(z)-min(z);ex=excursion(z)
            previous=None
            for er in (0,1,2):
                e=(D//20)*er;lo=[t-e for t in z];hi=[t+e for t in z];sharp,path=interval_min(lo,hi)
                adjacent=sum(max(0,abs(u-w)-2*e) for u,w in zip(z,z[1:]));range_lb=max(0,rg-2*e);exc_lb=max(0,ex-2*e)
                assert adjacent<=sharp<=tv<=fulltv;assert range_lb==max(path)-min(path)
                assert range_lb<=rg<=fullr and exc_lb<=ex<=fulle
                if previous is not None:assert sharp<=previous
                previous=sharp
                pvalue=partition_dp(zfloat,er*.05);diff=abs(sharp/D-pvalue);max_dp_diff=max(max_dp_diff,diff);assert diff<=1e-8*(1+abs(sharp/D));n_partition+=1
                # complete with preceding observed sample: exact TV attainment across missing indices
                fullpath=[None]*n
                for i,t in zip(v,path):fullpath[i]=t
                for i in range(1,n):
                    if fullpath[i] is None:fullpath[i]=fullpath[i-1]
                assert sum(abs(u-w) for u,w in zip(fullpath,fullpath[1:]))==sharp
                assert max(fullpath)-min(fullpath)==range_lb
                rows.append(dict(condition=reg['condition'],role_S11=reg['role'],frac=frac,pos=pos,start=s,missing=m,retained=len(v),eps_um=er*.05,scale_denominator=str(D),sharp_travel_integer=str(sharp),adjacent_integer=str(adjacent),range_integer=str(range_lb),excursion_integer=str(exc_lb),sharp_travel_um=sharp/D,adjacent_um=adjacent/D,stored_visible_travel_um=tv/D,stored_full_travel_um=fulltv/D,stored_full_range_um=fullr/D,stored_full_excursion_um=fulle/D,range_lower_um=range_lb/D,excursion_lower_um=exc_lb/D,sharp_retention_full=sharp/fulltv,adjacent_retention_full=adjacent/fulltv,sharp_retention_visible=sharp/tv if tv else None,adjacent_retention_visible=adjacent/tv if tv else None,additional_travel_um=(sharp-adjacent)/D,additional_fraction_full=(sharp-adjacent)/fulltv,sharp_positive=sharp>0,adjacent_positive=adjacent>0,strict_improvement=sharp>adjacent))
    d=pd.DataFrame(rows);assert len(d)==len(roster)*7*3
    def save(df,n):df.to_csv(out/n,index=False,lineterminator='\n',float_format='%.17g')
    save(pd.DataFrame(roster),'source_receipts.csv');save(d,'decisions.csv')
    group=[]
    for (f,e),g in d.groupby(['frac','eps_um'],sort=True):
        group.append(dict(frac=f,eps_um=e,cases=len(g),conditions=g.condition.nunique(),strict_improvements=int(g.strict_improvement.sum()),adjacent_zero_sharp_positive=int((~g.adjacent_positive & g.sharp_positive).sum()),median_sharp_retention_full=g.sharp_retention_full.median(),median_adjacent_retention_full=g.adjacent_retention_full.median(),median_sharp_retention_visible=g.sharp_retention_visible.median(),median_adjacent_retention_visible=g.adjacent_retention_visible.median(),median_extra_um=g.additional_travel_um.median(),median_extra_fraction_full=g.additional_fraction_full.median(),min_extra_um=g.additional_travel_um.min(),max_extra_um=g.additional_travel_um.max()))
    save(pd.DataFrame(group),'summary.csv')
    # macro (equal masks per condition): recordwise median (not independent statistical inference)
    save(d.groupby(['condition','frac','eps_um'],sort=True)[['sharp_retention_full','adjacent_retention_full','additional_fraction_full','additional_travel_um']].median().reset_index(),'by_condition.csv')
    qa=dict(planned_sources=40,verified_sources=len(roster),missing_sources=missing,distinct_pair_arrays=len(arrays),stored_pairs=len(roster)*571,mask_cases=len(roster)*6,complete_controls=len(roster),exact_scenario_checks=len(rows),joint_range_travel_attainments=len(rows),integer_DP_checks=b,LP_checks=l,partition_DP_checks=n_partition,max_float_DP_difference_um=max_dp_diff,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__,physical_bound_verified=False)
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(pd.DataFrame(group).to_string(index=False))
if __name__=='__main__':main()
