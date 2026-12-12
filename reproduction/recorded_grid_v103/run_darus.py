#!/usr/bin/env python3
"""Recorded-grid only, exact dyadic arithmetic; no physical calibration claim."""
import argparse,csv,hashlib,json,sys,collections
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
from statistics import median
import numpy as np
import h5py
ROOT=Path(__file__).resolve().parent
P=argparse.ArgumentParser();P.add_argument('--source-dir',type=Path,required=True);P.add_argument('--out',type=Path,required=True);a=P.parse_args()
assert not sys.flags.optimize
assert hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest()=='5181323fdb73337d1adb1a04aa846fcf19419bc24c927032a5a0b10f50a83dea'
assert hashlib.sha256((ROOT/'source_grid_lock.csv').read_bytes()).hexdigest()=='bfc48a447775b0658200edb34f264e576bd249260d84413874f6b74119d1a363'
reg=list(csv.DictReader((ROOT/'source_grid_lock.csv').open()));assert len(reg)==26 and len({r['sha256'] for r in reg})==26

def dyadic(x):
 ratios=[float(v).as_integer_ratio() for v in x];s=max(d for n,d in ratios);assert all(s%d==0 for n,d in ratios)
 y=[n*(s//d) for n,d in ratios];assert all(Q(i,s)==Q(float(v)) for i,v in zip(y,x));return y,s

def rte(x):
 lo=hi=x[0];rise=fall=travel=0;prev=x[0]
 for v in x[1:]:
  rise=max(rise,v-lo);fall=max(fall,hi-v);lo=min(lo,v);hi=max(hi,v);travel+=abs(v-prev);prev=v
 return hi-lo,travel,min(rise,fall)

def e_triple(x):
 n=len(x);smin=[0]*n;smax=[0]*n;smin[-1]=smax[-1]=x[-1]
 for i in range(n-2,-1,-1):smin[i]=min(x[i],smin[i+1]);smax[i]=max(x[i],smax[i+1])
 lo=hi=x[0];best=0
 for i in range(1,n-1):
  v=x[i];best=max(best,min(v-lo,v-smin[i+1]),min(hi-v,smax[i+1]-v));lo=min(lo,v);hi=max(hi,v)
 return best

def masks(n):
 for f in (Q(1,10),Q(3,10)):
  m=round(f*n)
  for p in (Q(15,100),Q(1,2),Q(85,100)):
   s=1+round(p*(n-m-2));assert 1<=s and s+m<n
   yield float(f),float(p),s,m

def work2(x,f):return sum((a+b)*(v-u) for u,v,a,b in zip(x,x[1:],f,f[1:]))
def edge(a,b):return (a[1]+b[1])*(b[0]-a[0])
def corners(x,f):return tuple(product(sorted(set(x)),sorted(set(f))))
def dp(xs,fs):
 v=corners(xs[0],fs[0]);lo=[0]*len(v);hi=lo.copy();el=eh=0
 for ix,iff in zip(xs[1:],fs[1:]):
  w=corners(ix,iff);ee=[[edge(p,q) for q in w] for p in v]
  ll=[min(lo[i]+ee[i][j] for i in range(len(v))) for j in range(len(w))]
  hh=[max(hi[i]+ee[i][j] for i in range(len(v))) for j in range(len(w))]
  el+=min(map(min,ee));eh+=max(map(max,ee));v,lo,hi=w,ll,hh
 return min(lo),max(hi),el,eh

def affine(xs,fs,hidden,loss):
 x=[i[0] for i in xs];f=[i[0] for i in fs]
 if loss=='force':
  cs=[x[i+1]-x[i-1] for i in hidden];box=[fs[i] for i in hidden]
  for i in hidden:f[i]=0
 else:
  cs=[f[i-1]-f[i+1] for i in hidden];box=[xs[i] for i in hidden]
  for i in hidden:x[i]=0
 c=work2(x,f);return c+sum(min(k*p,k*q) for k,(p,q) in zip(cs,box)),c+sum(max(k*p,k*q) for k,(p,q) in zip(cs,box)),all(k==0 for k in cs)

def read(r):
 p=a.source_dir/r['filename'];p=p if p.is_file() else p.with_suffix(p.suffix+'.bin');b=p.read_bytes()
 assert len(b)==int(r['bytes']) and hashlib.sha256(b).hexdigest()==r['sha256'] and hashlib.md5(b).hexdigest()==r['publisher_md5'],r['filename']
 with h5py.File(p,'r') as h:
  roots=[k for k in h if k!='#refs#'];assert len(roots)==1;g=h[roots[0]];Y=g['Y'];X=g['X']
  def deref(k,i):return h[Y[k][i,0]][()].ravel()
  names=[''.join(map(chr,deref('Name',i))) for i in range(len(Y['Name']))]
  vals={}
  for name in ['F_nut_sum','x_meas_table','sigEnable']:
   assert names.count(name)==1; i=names.index(name); vals[name]=(deref('Data',i),int(deref('XIndex',i).item())-1)
  f,fi=vals['F_nut_sum'];x,xi=vals['x_meas_table'];en,ei=vals['sigEnable'];assert (fi,xi,ei)==(0,1,0)
  tf=h[X['Data'][fi,0]][()].ravel();tx=h[X['Data'][xi,0]][()].ravel()
 assert all(v.dtype.kind=='f' and v.dtype.itemsize==8 and np.isfinite(v).all() for v in (f,x,tf,tx))
 assert len(f)==len(tf)==len(en)==int(r['force_samples']) and len(x)==len(tx)==int(r['table_samples'])
 assert np.all(np.diff(tf)>0) and np.all(np.diff(tx)>0) and np.array_equal(tf,tx[::4]) and np.all(en==1)
 assert len(tf)==int(r['exact_common_timestamps']) and len(tf)>=41
 return x,f,tf,tx

def csvout(name,rows):
 assert rows
 with (a.out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def js(name,obj):(a.out/name).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')

def qstr(v):return str(v)

a.out.mkdir(parents=True,exist_ok=True)
# Complete cohort identity/admission before optional secondary work.
cohort=[]
for r in reg:
 x,f,tf,tx=read(r);cohort.append((r,x,f,tf,tx))
assert sum(len(f) for r,x,f,tf,tx in cohort)==286331
assert sum(len(x) for r,x,f,tf,tx in cohort)==1145315
motion=[];idrows=[];commits=[];grades=[];receipts=[];checks=collections.Counter()
for r,x,f,tf,tx in cohort:
 n=len(f);N=4*(n-1)+1;xx,sx=dyadic(x[:N]);ff,sf=dyadic(f);xc=xx[::4]
 full=rte(xx);coarse=rte(xc);assert all(0<=b<=v for b,v in zip(coarse,full))
 repeat=[v for v in xc[:-1] for j in range(4)]+[xc[-1]]
 assert len(repeat)==N and repeat[::4]==xc and rte(repeat)==coarse
 for y,m in [(xx,full),(xc,coarse),(repeat,coarse)]:assert e_triple(y)==m[2];checks['excursion_independent']+=1
 checks['common_minimum_witness']+=1
 mrow=dict(file=r['filename'],full_rows=len(x),matched_force_rows=n,dense_rows_on_common_support=N,terminal_rows_excluded=len(x)-N,missing_force_rows=N-n,scale_x=sx)
 for k,u,v in zip('RTE',full,coarse):
  mrow.update({k+'_dense_m':float(Q(u,sx)),k+'_retained_m':float(Q(v,sx)),k+'_retained_pct':float(100*Q(v,u)) if u else '',k+'_equal':u==v})
 motion.append(mrow)
 missing=[i for i in range(1,N-1) if i%4!=0];assert len(missing)==N-n
 nonzero=[i for i in missing if xx[i+1]!=xx[i-1]];base=[0]*N;base[::4]=ff
 w0=work2(xx,base);wcoarse=work2(xc,ff);witness=nonzero[0] if nonzero else None
 # Exact direct change for hypothetical missing force +1 N; no reference dense force.
 change=0
 if witness is not None:
  base[witness]+=sf;w1=work2(xx,base);change=w1-w0;assert change==sf*(xx[witness+1]-xx[witness-1]) and change!=0;checks['nonidentifiability_witness']+=1
 idrows.append(dict(file=r['filename'],dense_rows=N,missing_force_rows=len(missing),nonzero_missing_coefficients=len(nonzero),zero_missing_coefficients=len(missing)-len(nonzero),dense_work_identifiable=not nonzero,first_nonzero_missing_index0=witness if witness is not None else '',coefficient_m_exact=qstr(Q(xx[witness+1]-xx[witness-1],2*sx)) if witness is not None else '',one_newton_change_Nm=float(Q(change,2*sx*sf)),one_newton_change_Nm_exact=qstr(Q(change,2*sx*sf)),common_grid_open_integral_Nm=float(Q(wcoarse,2*sx*sf)),common_grid_open_integral_Nm_exact=qstr(Q(wcoarse,2*sx*sf))))
 checks['exact_dyadic_coordinates']+=len(xx)+len(ff)
 receipts.append(dict(file=r['filename'],publisher_file_id=r['publisher_file_id'],sha256=r['sha256'],publisher_md5=r['publisher_md5'],bytes=r['bytes'],force_rows=n,table_rows=len(x),exact_stride4=True,all_enabled=True,all_finite=True,source_admitted='KEEP_LIMITED_STORED_GRID'))
 # Conditional intervals: only visible values used in corners/scale; outside-gap exact part identical across modes.
 # Compute unchanged singleton-edge contribution using two visible fragments, never across the gap.
 for frac,pos,s,m in masks(n):
  outside=work2(xc[:s],ff[:s])+work2(xc[s+m:],ff[s+m:]);vscale=sum(abs((u+v)*(q-p)) for p,q,u,v in zip(xc[:s-1],xc[1:s],ff[:s-1],ff[1:s]))+sum(abs((u+v)*(q-p)) for p,q,u,v in zip(xc[s+m:-1],xc[s+m+1:],ff[s+m:-1],ff[s+m+1:]))
  xb=(min(xc[:s]+xc[s+m:]),max(xc[:s]+xc[s+m:]));fb=(min(ff[:s]+ff[s+m:]),max(ff[:s]+ff[s+m:]))
  xxseg=xc[s-1:s+m+1];ffseg=ff[s-1:s+m+1];assert len(xxseg)==m+2
  for loss in ('force','displacement','paired'):
   xs=[(v,v) if i in (0,m+1) or loss=='force' else xb for i,v in enumerate(xxseg)]
   fs=[(v,v) if i in (0,m+1) or loss=='displacement' else fb for i,v in enumerate(ffseg)]
   l,h,el,eh=dp(xs,fs);assert el<=l<=h<=eh;checks['edge_relaxation']+=1
   if loss!='paired':
    aa,bb,zz=affine(xs,fs,range(1,m+1),loss);assert (l,h)==(aa,bb);assert not zz or l==h;checks['affine_crosscheck']+=1
   # reverse traversal is exact sign reversal, independent DP direction check on all cases
   rl,rh,rel,reh=dp(xs[::-1],fs[::-1]);assert (rl,rh,rel,reh)==(-h,-l,-eh,-el);checks['reverse_dp']+=1
   row=dict(file=r['filename'],n=n,mask_fraction=frac,nominal_position=pos,start0=s,length=m,loss=loss,scale_x=sx,scale_f=sf,lo_work2=l+outside,hi_work2=h+outside,edge_lo_work2=el+outside,edge_hi_work2=eh+outside,visible_abs_edge_work2=vscale,narrow=(5*(h-l)<=vscale) if vscale else None)
   commits.append(row)
   # Defer grading until entire set of intervals committed on disk; hold exact bounds and hidden-reference tests.
   grades.append((xs,fs,xxseg,ffseg,outside))
 print(r['filename'],n,'matched',flush=True)
assert len(commits)==468
csvout('interval_commit.csv',commits)
results=[]
for row,(xs,fs,xseg,fseg,outside) in zip(commits,grades):
 prem=all(xs[i][0]<=xseg[i]<=xs[i][1] and fs[i][0]<=fseg[i]<=fs[i][1] for i in range(1,len(xs)-1))
 ref=work2(xseg,fseg)+outside;contain=row['lo_work2']<=ref<=row['hi_work2'];assert not prem or contain
 w=row['hi_work2']-row['lo_work2'];ew=row['edge_hi_work2']-row['edge_lo_work2'];assert w<=ew
 results.append(dict(row,reference_work2=ref,reference_inside=contain,premise_holds=prem,narrow_and_premise=bool(prem and row['narrow']),zero_width=w==0,width_reduction_pct=float(100*Q(ew-w,ew)) if ew else ''))
csvout('source_receipts.csv',receipts);csvout('motion.csv',motion);csvout('dense_integral_identifiability.csv',idrows);csvout('interval_graded.csv',results)
summary={'files':len(cohort),'force_rows':sum(m['matched_force_rows'] for m in motion),'table_rows':sum(m['full_rows'] for m in motion),'dense_common_support_rows':sum(m['dense_rows_on_common_support'] for m in motion),'terminal_rows_excluded':sum(m['terminal_rows_excluded'] for m in motion),'motion':{},'missing_force_rows':sum(i['missing_force_rows'] for i in idrows),'nonzero_missing_coefficients':sum(i['nonzero_missing_coefficients'] for i in idrows),'dense_identifiable_records':sum(i['dense_work_identifiable'] for i in idrows),'conditional_intervals':{},'checks':dict(checks),'premise_satisfying_outside':sum(r['premise_holds'] and not r['reference_inside'] for r in results),'scope':'same 26 H4 records from one apparatus; recorded-grid comparison, not independent calibration or physical work; no manuscript change'}
for k in 'RTE':
 ratios=[m[k+'_retained_pct'] for m in motion if m[k+'_retained_pct']!=''];summary['motion'][k]={'positive_denominator':len(ratios),'equal':sum(m[k+'_equal'] for m in motion),'min_pct':min(ratios) if ratios else None,'median_pct':median(ratios) if ratios else None,'max_pct':max(ratios) if ratios else None}
for loss in ('force','displacement','paired'):
 g=[r for r in results if r['loss']==loss];summary['conditional_intervals'][loss]={'cases':len(g),**{k:sum(bool(r[k]) for r in g) for k in ('reference_inside','premise_holds','narrow','narrow_and_premise','zero_width')},'median_width_reduction_pct':median([r['width_reduction_pct'] for r in g if r['width_reduction_pct']!=''])}
js('summary.json',summary);print(json.dumps(summary,indent=2),flush=True)
