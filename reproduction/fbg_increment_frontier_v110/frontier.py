'''Retrospective FBG premise frontier. Exact rational arithmetic on nominal decimal units;
independent LP oracle in force coordinates. No hidden values passed to visible_bounds.
Usage: python frontier.py original_force_archive.zip output_directory
'''
import csv, hashlib, io, json, sys, zipfile, xml.etree.ElementTree as ET
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import linprog
EXPECTED='09fd00a5e33d696e56d6500fa8353b3c38d6284ceb47b70e662874189fa9e0fe'

def read_source(path, nominal=True):
    raw=Path(path).read_bytes(); assert hashlib.sha256(raw).hexdigest()==EXPECTED
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        with zipfile.ZipFile(io.BytesIO(z.read('Load_Values.ods'))) as w:
            root=ET.fromstring(w.read('content.xml'))
    ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','p':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
    attr='{'+ns['o']+'}value'; rows=root.findall('.//t:table/t:table-row',ns)
    cells=rows[0].findall('t:table-cell',ns)
    assert [c.find('p:p',ns).text for c in cells[:4]]==['A/A','Depth (mm)','Weight (g)','Force (N)']
    vals=[]; display=[]
    for row in rows[1:]:
        c=row.findall('t:table-cell',ns)
        if len(c)>=4 and all(attr in v.attrib for v in c[:4]):
            vals.append([Q(v.attrib[attr]) for v in c[:4]])
            display.append([Q(v.findtext('p:p',namespaces=ns).replace(',','.')) for v in c[:4]])
    assert len(vals)==24 and [r[0] for r in vals]==list(range(1,25))
    # Decimal displays specify the nominal tabular grid and weights; remove stored binary-decimal residue.
    assert max(abs(r[j]-d[j]) for r,d in zip(vals,display) for j in [1,2])<Q('1e-12')
    x=tuple(r[1] for r in display); f=tuple(r[2]*Q('0.00981') for r in display)
    assert all(r[3]==v for r,v in zip(display,f))
    if not nominal:
        x=tuple(r[1] for r in vals); f=tuple(r[2]*Q('0.00981') for r in vals)
    err=max(abs(r[3]-v) for r,v in zip(vals,f));assert err<Q('0.0000000001')
    assert all(a<b for a,b in zip(x,x[1:])) and all(a<=b for a,b in zip(f,f[1:]))
    return x,f,err

def integral(x,f): return sum((b-a)*(u+v)/2 for a,b,u,v in zip(x,x[1:],f,f[1:]))

def visible_min(x,a,b):
    assert len(x)>=2 and all(u<v for u,v in zip(x,x[1:])) and b>=a
    return (b-a)/(x[-1]-x[0])

def visible_bounds(x,a,b,K):
    '''Only visible grid and force anchors; no reference data argument.'''
    if K<visible_min(x,a,b): return None
    lo=tuple(max(a,b-K*(x[-1]-u)) for u in x)
    hi=tuple(min(b,a+K*(u-x[0])) for u in x)
    return integral(x,lo),integral(x,hi)

def breakpoints(x,a,b):
    D=b-a; v=visible_min(x,a,b)
    return sorted(set([v]+[D/(u-x[0]) for u in x[1:-1]]+[D/(x[-1]-u) for u in x[1:-1]]))

def threshold(x,a,b,target):
    '''Hindsight only: first K admitting a specified integral via exact affine interpolation.'''
    bp=breakpoints(x,a,b)
    lo,hi=visible_bounds(x,a,b,bp[0])
    if lo<=target<=hi:return bp[0]
    lower=target<lo
    for k0,k1 in zip(bp,bp[1:]):
        b0=visible_bounds(x,a,b,k0)[0 if lower else 1]
        b1=visible_bounds(x,a,b,k1)[0 if lower else 1]
        if min(b0,b1)<=target<=max(b0,b1):
            assert b0!=b1
            return k0+(k1-k0)*(target-b0)/(b1-b0)
    raise ValueError('Target outside monotone-only interval')

def lp(x,a,b,K=None,target=None):
    '''Independent original force coordinate LP, optionally minimizes K with exact target equality.'''
    x=np.array(x,float);n=len(x);dx=np.diff(x); c=np.zeros(n);c[:-1]+=dx/2;c[1:]+=dx/2
    D=np.zeros((n-1,n));j=np.arange(n-1);D[j,j]=-1;D[j,j+1]=1
    bounds=[(float(a),float(a))]+[(None,None)]*(n-2)+[(float(b),float(b))]
    if target is not None:
        r=linprog(np.r_[np.zeros(n),1],A_ub=np.r_[np.c_[D,-dx],np.c_[-D,np.zeros(n-1)]],b_ub=np.zeros(2*(n-1)),A_eq=[np.r_[c,0]],b_eq=[float(target)],bounds=bounds+[(0,None)],method='highs')
        assert r.success,r.message
        return r.fun
    R=[linprog(sign*c,A_ub=np.r_[D,-D],b_ub=np.r_[float(K)*dx,np.zeros(n-1)],bounds=bounds,method='highs') for sign in (1,-1)]
    if all(r.status==2 for r in R):return None
    assert all(r.success for r in R)
    return (R[0].fun,-R[1].fun)

def write_csv(path, rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    nominal='--stored-decimals' not in sys.argv[3:];x,f,err=read_source(sys.argv[1],nominal);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    K0=max((b-a)/(v-u) for a,b,u,v in zip(f[:11],f[1:12],x[:11],x[1:12]));x=x[12:];f=f[12:];reference=integral(x,f)
    result=[]; legacy=[]; max_lp=0.; max_k=0.; lp_calls=0; mutations=0
    factors=[Q('1'),Q('1.10'),Q('1.25'),Q('1.50'),Q('2')]
    for m in (1,2,3):
        for s in range(1,len(x)-m):
            e=s+m;X=x[s-1:e+1];F=f[s-1:e+1];a,b=F[0],F[-1]
            # Compute once using visible anchors; evaluator below receives hidden record separately.
            vis=visible_min(X,a,b); maxcap=breakpoints(X,a,b)[-1]; base=visible_bounds(X,a,b,maxcap); W=base[1]-base[0]
            observed=[visible_bounds(X,a,b,K0*t) for t in factors]
            outside=integral(x[:s],f[:s])+integral(x[e:],f[e:])
            # Reference is evaluation only. Alter all hidden entries: same prediction by construction.
            target=integral(X,F); req=max((v-u)/(q-p) for u,v,p,q in zip(F,F[1:],X,X[1:]))
            ki=threshold(X,a,b,target); assert vis<=ki<=req
            assert visible_bounds(X,a,b,vis)[0]==visible_bounds(X,a,b,vis)[1]
            kerr=abs(float(ki)-lp(X,a,b,target=target));lp_calls+=1;max_k=max(max_k,kerr);assert kerr<1e-7
            # Check every affine breakpoint and midpoint against independent LP.
            bp=sorted(set(breakpoints(X,a,b)+[ki,req])); ks=sorted(set(bp+[(p+q)/2 for p,q in zip(bp,bp[1:])]))
            prev=None
            for K in ks:
                v=visible_bounds(X,a,b,K);p=lp(X,a,b,K);lp_calls+=2;assert p is not None
                error=max(abs(float(t)-u) for t,u in zip(v,p));max_lp=max(max_lp,error);assert error<1e-8
                if prev:assert v[0]<=prev[0] and v[1]>=prev[1]
                prev=v
            for t,o in zip(factors,observed):
                K=K0*t
                # Mutation of evaluation-only values; no access path to prediction function.
                mutated=(a,)+tuple(v+Q(1000) for v in F[1:-1])+(b,)
                assert integral(X,mutated)!=target
                assert visible_bounds(X,mutated[0],mutated[-1],K)==o;mutations+=1
                legacy.append(dict(mask_first=s+13,mask_last=e+12,factor=float(t),feasible=int(o is not None),valid=int(req<=K),inside=int(o is not None and o[0]<=target<=o[1]),width_reduction=(float(1-(o[1]-o[0])/W) if o else '')))
            width=visible_bounds(X,a,b,req);result.append(dict(mask_first=s+13,mask_last=e+12,missing_count=m,K_visible=float(vis),K_integral=float(ki),K_path=float(req),K_visible_over_K0=float(vis/K0),K_integral_over_K0=float(ki/K0),K_path_over_K0=float(req/K0),strict_visible_integral=int(vis<ki),strict_integral_path=int(ki<req),width_at_path_threshold=float(width[1]-width[0]),width_reduction_at_path_pct=float(100*(1-(width[1]-width[0])/W)),reference_at_visible_threshold=int(ki==vis),K_visible_exact=str(vis),K_integral_exact=str(ki),K_path_exact=str(req)))
    # Degeneracies / irregular grids and exact numerical oracle.
    cases=[((Q(0),Q(1),Q(3)),Q(2),Q(2)),((Q(0),Q(3)),Q(1),Q(4)),((Q(0),Q(1,10),Q(4),Q(11)),Q(-2),Q(6)),((Q(0),Q(1,1000),Q(1)),Q(0),Q(1,1000))]
    for X,a,b in cases:
        v=visible_min(X,a,b); assert visible_bounds(X,a,b,v)[0]==visible_bounds(X,a,b,v)[1]
        for K in set(breakpoints(X,a,b)+[v+1]):
            p=lp(X,a,b,K);lp_calls+=2;err0=max(abs(float(t)-u) for t,u in zip(visible_bounds(X,a,b,K),p));assert err0<1e-7;max_lp=max(max_lp,err0)
    write_csv(out/'frontier.csv',result);write_csv(out/'legacy_exact.csv',legacy)
    summary={ 'source_sha256':EXPECTED,'force_nominal_conversion_max_difference_N':float(err),'K0':float(K0),'reference_N_mm':float(reference),'masks':len(result),'strict_visible_integral':sum(r['strict_visible_integral'] for r in result),'strict_integral_path':sum(r['strict_integral_path'] for r in result),'reference_at_visible_threshold':sum(r['reference_at_visible_threshold'] for r in result),'max_ratio_visible':max(r['K_visible_over_K0'] for r in result),'max_ratio_integral':max(r['K_integral_over_K0'] for r in result),'max_ratio_path':max(r['K_path_over_K0'] for r in result),'median_ratio_visible':float(np.median([r['K_visible_over_K0'] for r in result])),'median_ratio_integral':float(np.median([r['K_integral_over_K0'] for r in result])),'median_ratio_path':float(np.median([r['K_path_over_K0'] for r in result])),'median_reduction_at_path_pct':float(np.median([r['width_reduction_at_path_pct'] for r in result])),'lp_calls':lp_calls,'max_lp_bound_discrepancy':max_lp,'max_lp_threshold_discrepancy':max_k,'hidden_mutations':mutations,'degenerate_cases':len(cases),'python':sys.version.split()[0],'numpy':np.__version__,'scipy':scipy.__version__,'coordinate_convention':'displayed nominal decimals' if nominal else 'stored decimal serializations (sensitivity only)','scope':'Retrospective diagnostic; no physical calibration or new holdout; dependent masks.' }
    (out/'frontier_qa.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
