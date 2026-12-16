import argparse, csv, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import linprog
TOL=1e-9
EXPECTED='09fd00a5e33d696e56d6500fa8353b3c38d6284ceb47b70e662874189fa9e0fe'
def integ(x,f): return float(np.dot(np.diff(x), (f[1:]+f[:-1])/2))
def block(x,a,b,lo,hi):
    x=np.asarray(x,float); lo=np.asarray(lo,float); hi=np.asarray(hi,float)
    dx=np.diff(x); assert len(dx)==len(lo)==len(hi) and np.all(lo<=hi)
    q=b-a-lo.sum(); cap=hi-lo
    if q < -TOL or q>cap.sum()+TOL: return None
    q=float(np.clip(q,0,cap.sum()))
    w=np.cumsum(dx[::-1])[::-1]-dx/2
    # Stable ordering; for monotonically ordered weights, reversing or natural order is exact.
    if np.all(np.diff(w)>=0): order=np.arange(len(w))
    elif np.all(np.diff(w)<=0): order=np.arange(len(w)-1,-1,-1)
    else: order=np.argsort(w,kind='stable')
    vals=[]; paths=[]
    for ix in (order,order[::-1]):
        u=lo.copy(); r=q
        for j in ix:
            inc=min(r,cap[j]); u[j]+=inc; r-=inc
        f=np.r_[a,a+np.cumsum(u)]; assert abs(f[-1]-b)<=1e-7
        vals.append(integ(x,f)); paths.append(f)
    return vals,paths

def lpblock(x,a,b,lo,hi):
    n=len(x); dx=np.diff(x); c=np.zeros(n); c[:-1]+=dx/2; c[1:]+=dx/2
    D=np.zeros((n-1,n)); j=np.arange(n-1); D[j,j]=-1; D[j,j+1]=1
    bounds=[(a,a)]+[(None,None)]*(n-2)+[(b,b)]
    r=[linprog(sign*c,A_ub=np.r_[D,-D],b_ub=np.r_[hi,-lo],bounds=bounds,method='highs') for sign in [1,-1]]
    if all(z.status==2 for z in r):return None
    assert all(z.success for z in r)
    return [r[0].fun,-r[1].fun]

def verify(x,a,b,lo,hi):
    o=block(x,a,b,lo,hi); p=lpblock(x,a,b,lo,hi)
    assert (o is None)==(p is None)
    if o is None:return 0,False
    v,paths=o; err=max(abs(np.array(v)-p)); assert err<1e-7
    for f in paths:
        assert abs(f[0]-a)<1e-7 and abs(f[-1]-b)<1e-7
        assert (np.diff(f)>=lo-1e-7).all() and (np.diff(f)<=hi+1e-7).all()
    return float(err),True

def main():
    ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args(); out=a.output;out.mkdir(exist_ok=True,parents=True)
    raw=a.input.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        d=pd.read_excel(io.BytesIO(z.read('Load_Values.ods')),engine='odf',usecols='A:D')
    assert list(d.columns)==['A/A','Depth (mm)','Weight (g)','Force (N)'] and len(d)==24
    assert np.array_equal(d.iloc[:,0].to_numpy(),np.arange(1,25))
    x=d.iloc[:,1].to_numpy(float); f=d.iloc[:,3].to_numpy(float)
    assert np.isfinite(x).all() and np.isfinite(f).all() and np.all(np.diff(x)>0) and np.all(np.diff(f)>=0)
    conversion_error=float(np.max(np.abs(f-d.iloc[:,2].to_numpy(float)*9.81/1000)))
    assert conversion_error<1e-10
    k=float(np.max(np.diff(f[:12])/np.diff(x[:12]))); x=x[12:]; f=f[12:]; ref=integ(x,f); testmax=float(np.max(np.diff(f)/np.diff(x)))
    rows=[]; data_lp=0; data_err=0
    for m in [1,2,3]:
        for s in range(1,len(x)-m):
            e=s+m; sl=slice(s-1,e+1); X=x[sl];F=f[sl]; dx=np.diff(X); D=F[-1]-F[0]; base=ref-integ(X,F)
            # base is computed strictly from unaffected visible edges, never from hidden values for reporting.
            assert abs(base-(integ(x[:s],f[:s])+integ(x[e:],f[e:])))<1e-10
            base=integ(x[:s],f[:s])+integ(x[e:],f[e:]); w0=block(X,F[0],F[-1],np.zeros(len(dx)),np.full(len(dx),D))[0]; W=w0[1]-w0[0]
            for factor in [1.,1.1,1.25,1.5,2.]:
                K=k*factor; lo=np.zeros(len(dx));hi=K*dx
                opt=block(X,F[0],F[-1],lo,hi); err,ok=verify(X,F[0],F[-1],lo,hi); data_lp+=2;data_err=max(data_err,err)
                premise=bool(np.all(np.diff(F)<=hi+TOL)); r={'missing_first_row':s+13,'missing_last_row':e+12,'missing_count':m,'factor':factor,'K_N_per_mm':K,'visible_min_K':D/(X[-1]-X[0]),'hidden_required_K':float(np.max(np.diff(F)/dx)),'visible_feasible':ok,'hidden_premise':premise,'monotone_lower':base+w0[0],'monotone_upper':base+w0[1],'monotone_width':W,'reference_N_mm':ref}
                if opt is not None:
                    l,u=base+np.array(opt[0]); r.update(lower=l,upper=u,width=u-l,width_reduction=1-(u-l)/W,reference_inside=bool(l-TOL<=ref<=u+TOL))
                    if premise: assert r['reference_inside']
                rows.append(r)
    df=pd.DataFrame(rows); df.to_csv(out/'mask_results.csv',index=False,float_format='%.12g'); summaries=[]
    for factor,g in df.groupby('factor'):
        feasible=g[g.visible_feasible]; valid=g[g.hidden_premise]; summary={'factor':factor,'K_N_per_mm':k*factor,'masks':len(g),'feasible':len(feasible),'hidden_premise_valid':len(valid),'hidden_premise_invalid_but_feasible':int((g.visible_feasible & ~g.hidden_premise).sum()),'reference_inside':int(feasible.reference_inside.eq(True).sum()),'median_reduction_feasible_pct':float(100*feasible.width_reduction.median()) if len(feasible) else None,'median_reduction_valid_pct':float(100*valid.width_reduction.median()) if len(valid) else None,'full_suffix_cap_valid':bool(testmax<=k*factor+TOL)}; summaries.append(summary)
    pd.DataFrame(summaries).to_csv(out/'summary.csv',index=False,float_format='%.12g')
    rng=np.random.default_rng(109); checks=0; good=0; bad=0; maxerr=0
    for i in range(600):
        n=int(rng.integers(3,19)); X=np.r_[0,np.cumsum(rng.normal(size=n-1))]; lo=rng.uniform(-2,1,n-1); hi=lo+rng.uniform(0,3,n-1); F=np.r_[rng.normal(),np.zeros(n-1)]; F[1:]=F[0]+np.cumsum(rng.uniform(lo,hi)); anchors=np.unique(np.r_[0,rng.choice(np.arange(1,n-1),size=int(rng.integers(0,min(4,n-2)+1)),replace=False),n-1])
        # perturb one block only to test infeasibility
        for j,(s,e) in enumerate(zip(anchors[:-1],anchors[1:])):
            b=F[e];
            if i%4==0 and j==0:b=F[s]+hi[s:e].sum()+.1
            err,ok=verify(X[s:e+1],F[s],b,lo[s:e],hi[s:e]);maxerr=max(maxerr,err);good+=ok;bad+=not ok;checks+=2
    qa={'input_sha256':EXPECTED,'input_md5':hashlib.md5(raw).hexdigest(),'workbook_rows':24,'force_conversion_max_abs_error_N':conversion_error,'K0_N_per_mm':k,'test_max_slope_N_per_mm':testmax,'reference_N_mm':ref,'masks':len(df)//5,'data_lp_calls':data_lp,'max_data_lp_discrepancy':data_err,'generated_records':600,'random_feasible_blocks':good,'random_infeasible_blocks':bad,'random_lp_calls':checks,'max_random_lp_discrepancy':maxerr,'status':'PASS','numpy':np.__version__,'pandas':pd.__version__}
    (out/'qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(pd.DataFrame(summaries).to_string(index=False))
if __name__=='__main__':main()
