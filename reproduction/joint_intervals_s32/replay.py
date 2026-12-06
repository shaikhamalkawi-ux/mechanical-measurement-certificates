"""Run: python replay.py RAW_DIR V91_DIR OUTPUT_DIR"""
import csv, hashlib, itertools, json, math, random, sys
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
import numpy as np
from scipy.io import loadmat
from joint_witness import solve, exhaustive, excursion, direct
R=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()

def tests():
    count=paths=0
    ints=list(itertools.combinations_with_replacement(range(3),2))
    for n in range(1,6):
        for I in itertools.product(ints,repeat=n):
            lo,hi=zip(*I);m,k=exhaustive(lo,hi);a,y=solve(lo,hi);assert a==m and direct(y)==m;count+=1;paths+=k
    rng=random.Random(920031);nr=pr=0
    for i in range(2000):
        n=rng.randint(2,7);lo=[rng.randint(-4,4) for j in range(n)];hi=[l+rng.randint(0,3) for l in lo];m,k=exhaustive(lo,hi);a,y=solve(lo,hi);assert a==m and direct(y)==m;nr+=1;pr+=k
    return dict(exhaustive_interval_sequences=count,exhaustive_integer_paths=paths,random_interval_sequences=nr,random_integer_paths=pr)

def save(rows,p):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def main():
    raw,old,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=False)
    for line in (R/'PRE_EXECUTION_SHA256.txt').read_text().splitlines():
        h,n=line.split(maxsplit=1);assert H((R/n.strip()).read_bytes())==h
    qa=tests();print(qa,flush=True)
    oldrows=list(csv.DictReader((old/'results/decisions.csv').open()));oldindex={(r['condition'],float(r['frac']),float(r['pos']),round(float(r['eps_um'])*20)):r for r in oldrows};assert len(oldindex)==840
    rows=[];summary=defaultdict(lambda:[0]*9);parity=0;sr=[]
    for reg in csv.DictReader((R/'source_register.csv').open()):
        p=raw/(reg['filename']+'.bin');p=p if p.exists() else raw/reg['filename'];b=p.read_bytes();assert len(b)==int(reg['bytes']) and H(b)==reg['sha256'];y=np.asarray(loadmat(p,variable_names=['hyst'])['hyst'],dtype=float);assert y.shape==(571,2) and H(y.astype('<f8').tobytes(order='C'))==reg['array_sha256'];sr.append(dict(condition=reg['condition'],file=reg['filename'],sha256=H(b),array_sha256=reg['array_sha256']))
        ratios=[float(z).as_integer_ratio() for z in y[:,0]];D=math.lcm(20,*(b for a,b in ratios));x=[a*(D//b) for a,b in ratios];n=len(x);full=(max(x)-min(x),sum(abs(u-v) for u,v in zip(x,x[1:])),excursion(x))
        for frac,pos in [(0.,0.)]+list(itertools.product((.1,.3),(.15,.5,.85))):
            m=round(frac*n);s=1+round(pos*(n-m-2)) if m else 0;v=[i for i in range(n) if not s<=i<s+m];z=[x[i] for i in v]
            for er in (0,1,2):
                e=(D//20)*er;lo=[t-e for t in z];hi=[t+e for t in z];(R0,T0,E0),path=solve(lo,hi);adj=sum(max(0,abs(u-w)-2*e) for u,w in zip(z,z[1:]));r=oldindex[(reg['condition'],frac,pos,er)];assert D==int(r['scale_denominator']) and (R0,T0,E0,adj)==tuple(int(r[k]) for k in ('range_integer','sharp_travel_integer','excursion_integer','adjacent_integer'));parity+=1
                fullpath=[None]*n
                for i,t in zip(v,path):fullpath[i]=t
                for i in range(1,n):
                    if fullpath[i] is None:fullpath[i]=fullpath[i-1]
                assert (max(fullpath)-min(fullpath),sum(abs(u-v) for u,v in zip(fullpath,fullpath[1:])),excursion(fullpath))==(R0,T0,E0)
                for a in (Fraction(1,2),Fraction(1),Fraction(2),Fraction(5),Fraction(10)):
                    aD=a*D;ft=full[1]>=aD;at=adj>=aD;st=T0>=aD;fj=full[0]>=aD and full[1]>=4*aD and full[2]>=aD/2;aj=R0>=aD and adj>=4*aD and E0>=aD/2;sj=R0>=aD and T0>=4*aD and E0>=aD/2
                    assert at<=st<=ft and aj<=sj<=fj
                    vals=[1,int(ft),int(at),int(st),int(st and not at),int(fj),int(aj),int(sj),int(sj and not aj)]
                    for i,b in enumerate(vals):summary[(frac,er,float(a))][i]+=b
                    rows.append(dict(condition=reg['condition'],frac=frac,pos=pos,eps_um=er/20,threshold_um=float(a),full_travel=int(ft),adjacent_travel=int(at),sharp_travel=int(st),full_joint=int(fj),adjacent_joint=int(aj),sharp_joint=int(sj),range_lb_um=R0/D,travel_lb_um=T0/D,excursion_lb_um=E0/D,adjacent_lb_um=adj/D))
    assert len(sr)==40 and parity==840 and len(rows)==4200
    save(sr,out/'source_receipts.csv');save(rows,out/'decisions.csv');save([dict(zip(('frac','eps_um','threshold_um','cases','full_travel','adjacent_travel','sharp_travel','additional_travel','full_joint','adjacent_joint','sharp_joint','additional_joint'),(frac,er/20,a,*vals))) for (frac,er,a),vals in sorted(summary.items())],out/'summary.csv')
    qa.update(source_files=len(sr),v91_exact_vector_parity=parity,joint_native_completions=parity,paired_threshold_comparisons=len(rows),physical_error_bound_verified=False)
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
if __name__=='__main__':main()
