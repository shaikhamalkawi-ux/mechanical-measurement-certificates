from pathlib import Path
from itertools import product, combinations
from fractions import Fraction as F
from collections import defaultdict
import csv, hashlib, io, json, math, random, sys
import numpy as np
from scipy.io import loadmat
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from inherited_v96d import exact_range, exact_tv
from inherited_joint_witness import solve, direct
HERE=Path(__file__).resolve().parent
MET=('R','T','E'); SUBSETS=[s for k in (1,2,3) for s in combinations(MET,k)]; H=lambda b:hashlib.sha256(b).hexdigest(); GRID=10**9

def csvout(rows,p):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def jsonl(rows,p):
    with p.open('w') as f:
        for row in rows:f.write(json.dumps(row,separators=(',',':'),sort_keys=True)+'\n')
def draw(x):
    lo=hi=x[0];u=d=0
    for v in x[1:]:u=max(u,v-lo);d=max(d,hi-v);lo=min(lo,v);hi=max(hi,v)
    return u,d
def metrics(x):
    u,d=draw(x);return dict(R=max(u,d),T=sum(abs(a-b) for a,b in zip(x,x[1:])),E=min(u,d),U=u,D=d)
def directional(z,r,d):
    s=0;u=v=0;up=-z[0]-r[0];down=z[0]-r[0]
    for j in range(1,len(z)):
        s+=d[j-1];u=max(u,z[j]-s-r[j]+up);v=max(v,-z[j]-s-r[j]+down);up=max(up,-z[j]+s-r[j]);down=max(down,z[j]+s-r[j])
    return u,v
def down_witness(z,r,d,h):
    b=[0]
    for v in d:b.append(b[-1]-v)
    lo=[a-bi-ri for a,bi,ri in zip(z,b,r)];hi=[a-bi+ri for a,bi,ri in zip(z,b,r)]
    x=[];p=lo[0]
    for l,u in zip(lo,hi):
        xx=max(l,p-h);assert xx<=u;x.append(xx);p=max(p,l)
    assert draw(x)[1]==h and all(abs(a-bi-xi)<=ri for a,bi,xi,ri in zip(z,b,x,r))
    assert all(abs(a-bb)<=di for a,bb,di in zip(b,b[1:],d))
    return x,b
def minima(z,r,d):
    u,v=directional(z,r,d);R=exact_range(z,r,d);T=exact_tv(z,r,d);assert R==max(u,v)
    x,b=down_witness(z,r,d,v);xx,bb=down_witness([-a for a in z],r,d,u)
    assert min(metrics(x)['E'],metrics([-a for a in xx])['E'])==min(u,v)
    return dict(R=R,T=T,E=min(u,v),U=u,D=v)
class LP:
    def __init__(self,z,r,d,scale,th,subset,orient,compact=True):
        n=len(z);self.n=n;self.rows=[];self.rhs=[];self.N=2*n+1;self.m=2*n
        def add(row,b=0):self.rows.append(row);self.rhs.append(F(b,scale))
        def var(k):v=list(range(self.N,self.N+k));self.N+=k;return v
        add({0:1});add({0:-1})
        for i,ri in enumerate(r):add({n+i:1},ri);add({n+i:-1},ri)
        for i,di in enumerate(d):
            delta=z[i+1]-z[i];p={i+1:1,i:-1,n+i+1:1,n+i:-1};add(p,delta+di);add({a:-b for a,b in p.items()},-delta+di)
        if 'R' in subset:
            tau=th['R']
            if compact:
                l,u=var(2)
                for i in range(n):add({i:1,u:-1});add({l:1,i:-1})
                add({u:1,l:-1,self.m:1},tau)
            else:
                add({self.m:1},tau)
                for i,j in combinations(range(n),2):add({j:1,i:-1,self.m:1},tau);add({i:1,j:-1,self.m:1},tau)
        if 'T' in subset:
            tt=var(n-1)
            for i,t in enumerate(tt):add({i+1:1,i:-1,t:-1});add({i+1:-1,i:1,t:-1})
            add({**{t:1 for t in tt},self.m:1},th['T'])
        if 'E' in subset:
            tau=th['E'];sign=1 if orient=='D' else -1;add({self.m:1},tau)
            if compact:
                pp=var(n-1)
                for i,p in enumerate(pp):
                    add({i:sign,p:-1})
                    if i:add({pp[i-1]:1,p:-1})
                    add({p:1,i+1:-sign,self.m:1},tau)
            else:
                for i,j in combinations(range(n),2):add({i:sign,j:-sign,self.m:1},tau)
        ii=[];jj=[];vv=[]
        for i,row in enumerate(self.rows):
            for j,a in row.items():ii.append(i);jj.append(j);vv.append(a)
        self.A=coo_matrix((vv,(ii,jj)),shape=(len(self.rows),self.N)).tocsr();self.c=np.zeros(self.N);self.c[self.m]=-1
    def opt(self):
        res=linprog(self.c,A_ub=self.A,b_ub=list(map(float,self.rhs)),bounds=[(None,None)]*self.N,method=('highs-ipm' if self.n>50 else 'highs'),options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert res.success,res.message;return res
    def verify_dual(self,items):
        acc=[F(0)]*self.N;u=F(0);seen=set()
        for i,p,q in items:
            assert 0<=i<len(self.rows) and i not in seen and q>0 and p>=0;seen.add(i);v=F(p,q);u+=v*self.rhs[i]
            for j,a in self.rows[i].items():acc[j]+=v*a
        if not all(v==int(j==self.m) for j,v in enumerate(acc)):return None
        return u
    def dual(self,res):
        for lim in (1000,1000000):
            yy=[F(float(v)).limit_denominator(lim) for v in -res.ineqlin.marginals]
            if min(yy)<0:continue
            y=[[i,v.numerator,v.denominator] for i,v in enumerate(yy) if v];u=self.verify_dual(y)
            if u is not None:return u,y
        return None,None

def verify_primal(e,c,z,r,d):
    assert len(e)==len(z) and len(c)==len(d) and all(abs(a)<=ri*GRID for a,ri in zip(e,r)) and all(abs(a)<=di*GRID for a,di in zip(c,d));x=[0]
    for i,ci in enumerate(c):x.append(x[-1]+(z[i+1]-z[i])*GRID-ci-e[i+1]+e[i])
    return metrics(x)
def repair(res,z,r,d,scale):
    n=len(z);q=lambda v:round(F(float(v))*scale*GRID);x=[q(v) for v in res.x[:n]];e=[max(-ri*GRID,min(ri*GRID,q(v))) for ri,v in zip(r,res.x[n:2*n])];c=[max(-di*GRID,min(di*GRID,(z[i+1]-z[i])*GRID-x[i+1]+x[i]-e[i+1]+e[i])) for i,di in enumerate(d)];return e,c,verify_primal(e,c,z,r,d)
def slack(m,ss,th,orient):return min(th[a]*GRID-m[orient if a=='E' else a] for a in ss)
def certify(case,query,z,r,d,scale,th,ss,m,certs,oracle=False,shortcuts=True):
    base=dict(case=case,query=query,subset=''.join(ss),thresholds={a:th[a] for a in ss});cons=any(m[a]>=th[a] for a in ss);nom=metrics(z)
    if shortcuts and cons:certs.append(dict(base,kind='individual',atom=next(a for a in ss if m[a]>=th[a])));return 1,0,0.
    if shortcuts and all(nom[a]<th[a] for a in ss):certs.append(dict(base,kind='nominal'));return 0,0,0.
    status=[];err=0.;k=0
    for orient in ('U','D') if 'E' in ss else ('N',):
        lp=LP(z,r,d,scale,th,ss,orient);res=lp.opt();k+=1;up,y=lp.dual(res);e,c,mp=repair(res,z,r,d,scale);s=slack(mp,ss,th,orient)
        if oracle:
            ref=LP(z,r,d,scale,th,ss,orient,False).opt();err=max(err,abs(res.fun-ref.fun));assert err<1e-6
        if up is not None and up<=0:
            assert s<=0;status.append(1);certs.append(dict(base,kind='dual',orientation=orient,upper=str(up),multipliers=y))
        elif s>0:status.append(0);certs.append(dict(base,kind='primal',orientation=orient,e=e,c=c,slack_ticks=s))
        else:status.append(-1);certs.append(dict(base,kind='unresolved',orientation=orient,solver_margin=-res.fun,upper=None if up is None else str(up)))
    ans=0 if 0 in status else (1 if all(v==1 for v in status) else -1);assert not (cons and ans==0);return ans,k,err

def verify(cases,certs):
    grouped=defaultdict(list);counts=defaultdict(int);cache={}
    for a in certs:
        case=a['case'];z,r,d,scale=cases[case];ss=tuple(a['subset']);th=a['thresholds'];kind=a['kind'];orient=a.get('orientation')
        if kind=='individual':
            if case not in cache:cache[case]=minima(z,r,d)
            assert a['atom'] in ss and cache[case][a['atom']]>=th[a['atom']];v=1
        elif kind=='nominal':assert all(metrics(z)[b]<th[b] for b in ss);v=0
        elif kind=='dual':
            up=LP(z,r,d,scale,th,ss,orient).verify_dual(a['multipliers']);assert up is not None and up<=0 and str(up)==a['upper'];v=1
        elif kind=='primal':
            s=slack(verify_primal(a['e'],a['c'],z,r,d),ss,th,orient);assert s==a['slack_ticks'] and s>0;v=0
        else:assert kind=='unresolved';v=-1
        counts[kind]+=1;grouped[a['query']].append((v,orient,ss))
    result={}
    for k,rr in grouped.items():
        vv=[v for v,o,ss in rr];ans=0 if 0 in vv else (-1 if -1 in vv else 1)
        if ans==1 and 'E' in rr[0][2] and rr[0][1] is not None:assert {o for v,o,ss in rr}=={'U','D'}
        result[k]=ans
    return result,dict(counts)

def monotone_tables():
    out=[f for f in product((0,1),repeat=8) if f[0]==0 and f[7]==1 and all(f[a]<=f[b] for a in range(8) for b in range(8) if a&b==a)];assert len(out)==18;return out
def false_sets(f):return [tuple(MET[j] for j in range(3) if not (a>>j)&1) for a in range(8) if f[a]==0 and all(f[a|(1<<j)]==1 for j in range(3) if not (a>>j)&1)]

def main(raw,out):
    out.mkdir(parents=True,exist_ok=False);cases={};certs=[];clauses=[];small=[];truth=[];receipts=[];arch=[];asum=defaultdict(lambda:[0]*7);lpcount=0;maxerr=0.;ident=0;zero=0;oracle_checks=0
    def check(case,panel,tid,z,r,d,scale,th,ss,m,full=None,oracle=False,shortcuts=True):
        nonlocal lpcount,oracle_checks,maxerr
        query=len(clauses);ans,k,err=certify(case,query,z,r,d,scale,th,ss,m,certs,oracle,shortcuts);lpcount+=k;oracle_checks+=k if oracle else 0;maxerr=max(maxerr,err);cons=int(any(m[a]>=th[a] for a in ss));ref='' if full is None else int(any(full[a]>=th[a] for a in ss));assert not(ans==1 and ref==0) and not(cons and ans==0)
        clauses.append(dict(query=query,case=case,panel=panel,threshold_id=tid,subset=''.join(ss),aR=th['R']/scale,aT=th['T']/scale,aE=th['E']/scale,conservative=cons,exact=ans,reference=ref,LP_branches=k));return ans
    for n in range(1,8):
        for x in product(range(3),repeat=n):assert tuple(metrics(x)[a] for a in MET)==direct(x);ident+=1
    rng=random.Random(9605)
    for j in range(500):
        n=rng.randint(1,8);z=[rng.randint(-10,10) for _ in range(n)];r=[rng.randint(0,3) for _ in z];d=[rng.randint(0,4) for _ in range(n-1)];m=minima(z,r,d)
        mm=minima(z,r,[0]*(n-1));old=solve([v-e for v,e in zip(z,r)],[v+e for v,e in zip(z,r)])[0];assert tuple(mm[a] for a in MET)==old;zero+=1
        up=LP(z,r,d,1,{'E':0},('E',),'U',False).opt().fun;down=LP(z,r,d,1,{'E':0},('E',),'D',False).opt().fun
        assert abs(up-m['U'])<1e-7 and abs(down-m['D'])<1e-7
        small.append(dict(case=j,z=str(z),r=str(r),d=str(d),**m,up_pairwise=up,down_pairwise=down,zero_drift_parity=True))
        if j<100:
            name=f'small_{j:03d}';z2=[2*a for a in z];r2=[2*a for a in r];d2=[2*a for a in d];m2={a:2*v for a,v in m.items()};th={a:rng.randint(1,25) for a in MET};cases[name]=(z2,r2,d2,2);vmap={}
            for ss in SUBSETS:vmap[ss]=check(name,'SMALL','seeded',z2,r2,d2,2,th,ss,m2,oracle=True,shortcuts=False)
            for i,f in enumerate(monotone_tables()):
                fs=false_sets(f);vs=[vmap[s] for s in fs];ans=0 if 0 in vs else (1 if all(v==1 for v in vs) else -1);minmask=sum((1<<a) for a,k in enumerate(MET) if m2[k]>=th[k]);cons=f[minmask];assert not(cons and ans==0)
                for mask in range(8):assert (f[mask]==0)==any(all(not mask&(1<<MET.index(a)) for a in s) for s in fs)
                truth.append(dict(case=name,table=i,truth_table=''.join(map(str,f)),false_sets=';'.join(''.join(s) for s in fs),conservative=cons,exact=ans))
    print('small checks complete',flush=True)
    name='V96D_counterexample';z=[0,30,30,60];r=[0]*4;d=[10]*3;cases[name]=(z,r,d,10);m=minima(z,r,d);assert (m['R'],m['T'],m['E'])==(30,40,0)
    for label,th,wanted in [('boundary',{'R':35,'T':45,'E':1},1),('higher_both',{'R':36,'T':46,'E':1},0),('lower_both',{'R':34,'T':44,'E':1},1)]:
        ans=check(name,'COUNTEREXAMPLE',label,z,r,d,10,th,('R','T'),m,oracle=True,shortcuts=False);assert ans==wanted
    reg=list(csv.DictReader((HERE/'source_register.csv').open()));assert len(reg)==40
    for row in reg:
        p=raw/(row['filename']+'.bin');p=p if p.exists() else raw/row['filename'];data=p.read_bytes();assert H(data)==row['sha256'] and len(data)==int(row['bytes']);arr=np.asarray(loadmat(io.BytesIO(data),variable_names=['hyst'])['hyst'],dtype='<f8');assert arr.shape==(571,2) and np.isfinite(arr).all() and H(arr.tobytes(order='C'))==row['array_sha256'];receipts.append(dict(condition=row['condition'],filename=row['filename'],sha256=H(data),array_sha256=H(arr.tobytes(order='C'))))
        ratios=[float(x).as_integer_ratio() for x in arr[:,0]];n=len(ratios);scale=math.lcm(2000,40*(n-1),*(b for a,b in ratios));x=[a*(scale//b) for a,b in ratios];full=metrics(x)
        for q in (F(1,20),F(1,10)):
            Q=int(q*scale);rr=Q//2;step=Q//(n-1);assert Q==2*rr and Q==step*(n-1)
            for pattern in ('ramp','tent'):
                bias=[-rr+step*(i if pattern=='ramp' else min(i,n-1-i)) for i in range(n)];e=[rr if i%2==0 else -rr for i in range(n)];zfull=[a+b+c for a,b,c in zip(x,bias,e)];assert max(map(abs,bias))<=rr and all(abs(a-b)<=step for a,b in zip(bias,bias[1:]))
                for frac,pos in [(0.,0.)]+list(product((.1,.3),(.15,.5,.85))):
                    gap=round(frac*n);start=1+round(pos*(n-gap-2)) if gap else 0;v=[i for i in range(n) if not start<=i<start+gap];z=[zfull[i] for i in v];r=[rr]*len(v);d=[step*(j-i) for i,j in zip(v,v[1:])];m=minima(z,r,d);box=dict(zip(MET,solve([a-Q for a in z],[a+Q for a in z])[0]));assert all(box[a]<=m[a]<=full[a] for a in MET)
                    arch.append(dict(condition=row['condition'],q_um=float(q),pattern=pattern,frac=frac,pos=pos,n_retained=len(v),**{f'{tag}_{a}_um':vv[a]/scale for tag,vv in [('box',box),('drift',m),('full',full)] for a in MET}))
                    for a in (F(1,2),F(1),F(2),F(5),F(10)):
                        th=dict(R=int(a*scale),T=int(4*a*scale),E=int(a*scale/2));count=asum[(float(q),'MASKED' if frac else 'CONTROL',float(a))];vv=[1,*[int(f['E']>=th['E']) for f in (box,m,full)],*[int(all(f[b]>=th[b] for b in MET)) for f in (box,m,full)]]
                        for i,y in enumerate(vv):count[i]+=y
                    if q==F(1,20) and pattern=='ramp' and frac==.1 and pos==.5:
                        name='archive_'+row['condition'];cases[name]=(z,r,d,scale);thresholds=[(f'fixed_{float(a):g}',dict(R=int(a*scale),T=int(4*a*scale),E=int(a*scale/2))) for a in (F(1,2),F(1),F(2),F(5),F(10))];thresholds +=[(f'near_min_{float(ep):g}',{b:m[b]+int(ep*scale) for b in MET}) for ep in (F(1,1000),F(1,200))]
                        for tid,th in thresholds:
                            for ss in [s for s in SUBSETS if len(s)>1]:check(name,'ARCHIVE',tid,z,r,d,scale,th,ss,m,full)
        print('archive',row['condition'],'complete',flush=True)
    verdict,proof_counts=verify(cases,certs);assert len(verdict)==len(clauses)
    for row in clauses:assert verdict[row['query']]==row['exact']
    summary=[dict(q_um=q,scope=s,a_um=a,n=v[0],box_E=v[1],drift_E=v[2],full_E=v[3],box_RTE_AND=v[4],drift_RTE_AND=v[5],full_RTE_AND=v[6]) for (q,s,a),v in sorted(asum.items())]
    agg=defaultdict(lambda:[0]*6)
    for row in clauses:
        k=(row['panel'],row['threshold_id'],row['subset']);v=agg[k];vv=[1,row['conservative'],int(row['exact']==1),int(row['exact']==0),int(row['exact']==-1),int(row['exact']==1 and not row['conservative'])]
        for i,y in enumerate(vv):v[i]+=y
    cs=[dict(panel=p,threshold_id=t,subset=s,n=v[0],conservative_yes=v[1],exact_yes=v[2],exact_no=v[3],unresolved=v[4],additional_yes=v[5]) for (p,t,s),v in sorted(agg.items())]
    for rows,n in [(small,'small_directional_oracle'),(truth,'small_monotone_formulas'),(clauses,'joint_decision_ledger'),(cs,'joint_summary'),(arch,'archive_metric_ledger'),(summary,'archive_E_summary'),(receipts,'source_receipts')]:csvout(rows,out/(n+'.csv'))
    jsonl([dict(case=k,z=v[0],r=v[1],d=v[2],scale=v[3]) for k,v in cases.items()],out/'certificate_inputs.jsonl');jsonl(certs,out/'certificates.jsonl')
    qa=dict(excursion_identity_sequences=ident,individual_directional_cases=len(small),zero_drift_parity=zero,small_pairwise_LP_branches=oracle_checks,small_max_margin_gap=maxerr,compact_LP_branches=lpcount,small_monotone_formulas=len(truth),small_formula_additional=sum(a['exact']==1 and not a['conservative'] for a in truth),source_files=len(receipts),masked=sum(a['frac']!=0 for a in arch),controls=sum(a['frac']==0 for a in arch),joint_queries=len(clauses),proof_records=len(certs),verified_proof_counts=proof_counts,verified_decisions=len(verdict),unresolved=sum(a['exact']==-1 for a in clauses),archive_universal_reference_violations=0,physical_calibration=False,independent_experiment=False)
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(*cs,sep='\n');print(*summary,sep='\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
