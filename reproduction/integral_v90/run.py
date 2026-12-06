from pathlib import Path
import hashlib,itertools,json,sys,zipfile,platform
import numpy as np,pandas as pd,numba
from numba import njit
from source_parser import extract,sha
R=Path(__file__).resolve().parent
A=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=False)
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert H(A)=='019ad4435ddb868b60d9a7ee5353767dad8a47f64522cc47753e5748521b05e6'
ledger=pd.read_csv(R/'frozen_source_ledger.csv');ca=pd.read_csv(R/'frozen_ca_cycles.csv');assert len(ledger)==67 and len(ca)==6
@njit
def bounds(lo,hi,closed=False):
 n=len(lo);xs=np.empty((n,4));fs=np.empty((n,4))
 for i in range(n):
  for q in range(4):
   xs[i,q]=hi[i,0] if q>=2 else lo[i,0];fs[i,q]=hi[i,1] if q%2 else lo[i,1]
 bl=np.inf;bh=-np.inf;rl=0.;rh=0.
 for first in range(4 if closed else 1):
  a=np.zeros(4);b=np.zeros(4)
  if closed:
   for p in range(4):
    if p!=first:a[p]=np.inf;b[p]=-np.inf
  for i in range(1,n):
   na=np.full(4,np.inf);nb=np.full(4,-np.inf);el=np.inf;eh=-np.inf
   for p in range(4):
    for q in range(4):
     w=(fs[i-1,p]+fs[i,q])*(xs[i,q]-xs[i-1,p])*.5
     na[q]=min(na[q],a[p]+w);nb[q]=max(nb[q],b[p]+w);el=min(el,w);eh=max(eh,w)
   a=na;b=nb
   if first==0:rl+=el;rh+=eh
  if closed:
   for p in range(4):
    w=(fs[-1,p]+fs[0,first])*(xs[0,first]-xs[-1,p])*.5;a[p]+=w;b[p]+=w
  bl=min(bl,np.min(a));bh=max(bh,np.max(b))
 if closed:
  el=np.inf;eh=-np.inf
  for p in range(4):
   for q in range(4):
    w=(fs[-1,p]+fs[0,q])*(xs[0,q]-xs[-1,p])*.5;el=min(el,w);eh=max(eh,w)
  rl+=el;rh+=eh
 return bl,bh,rl,rh

def work(y):return float(np.dot(np.diff(y[:,0]),(y[1:,1]+y[:-1,1])*.5))
def exact_checks():
 rng=np.random.default_rng(900012);checks=0;single=0;paths=0
 for k in range(400):
  n=int(rng.integers(2,7));lo=rng.integers(-8,9,(n,2));hi=lo+rng.integers(0,8,(n,2))
  if k%3==0:hi[:,0]=lo[:,0]
  if k%3==1:hi[:,1]=lo[:,1]
  states=[list(set(itertools.product((int(l[0]),int(h[0])),(int(l[1]),int(h[1]))))) for l,h in zip(lo,hi)]
  vs=[[],[]]
  for path in itertools.product(*states):
   w=sum((f+g)*(z-x) for (x,f),(z,g) in zip(path,path[1:]));vs[0].append(w);vs[1].append(w+(path[-1][1]+path[0][1])*(path[0][0]-path[-1][0]));paths+=1
  for closed in (False,True):
   a,b,c,d=bounds(lo.astype(float),hi.astype(float),closed)
   assert (2*a,2*b)==(min(vs[closed]),max(vs[closed])) and c<=a<=b<=d;checks+=1
   if k%3 in (0,1):
    j=1 if k%3==0 else 0;base=lo.astype(float);base[:,j]=0
    def w(y):return work(y)+((y[-1,1]+y[0,1])*(y[0,0]-y[-1,0])/2 if closed else 0)
    co=[]
    for i in range(n):
     y=base.copy();y[i,j]=1;co.append(w(y))
    co=np.array(co);assert (a,b)==(np.minimum(co*lo[:,j],co*hi[:,j]).sum(),np.maximum(co*lo[:,j],co*hi[:,j]).sum());single+=1
 return dict(exhaustive_integer_corner_checks=checks,enumerated_corner_paths=paths,integer_affine_checks=single)
def make_box(m,s):
 l=np.nanmin(m,axis=0);u=np.nanmax(m,axis=0);eps=(u-l)*(.005 if s else 0)
 return np.where(np.isnan(m),l,m)-eps,np.where(np.isnan(m),u,m)+eps,eps
qa=exact_checks();dec=[];truth={};roster=[];grade_inputs=[];aff=nest=relax=0

def evalwindow(y,k):
 global aff,nest,relax
 n=len(y);assert n==480
 for L in (80,240):
  for pos in (.15,.5,.85):
   s=1+round(pos*(n-L-2));e=s+L;key=(k['record'],k['unit'],k['block'],L,pos)
   for kind,cols in [('force_only',(1,)),('displacement_only',(0,)),('paired',(0,1))]:
    m=y.copy();m[s:e,list(cols)]=np.nan;obs=np.isfinite(m).all(axis=1);ke=obs[1:]&obs[:-1];v=m[1:][ke];w=m[:-1][ke];scale=float(np.sum(np.abs((v[:,0]-w[:,0])*(v[:,1]+w[:,1])*.5)))
    prev=None
    for sc in (0,1):
     lo,hi,eps=make_box(m,sc);a,b,c,d=bounds(lo,hi);tol=1e-7+1e-10*max(abs(a),abs(b),abs(c),abs(d),1)
     assert a<=b+tol and c<=a+tol and b<=d+tol;relax+=1
     ident=l1=None
     if sc==0 and len(cols)==1:
      j=cols[0];op=m[:,1-j];co=np.zeros(n)
      if j==1:co[1:-1]=(op[2:]-op[:-2])*.5;co[0]=(op[1]-op[0])*.5;co[-1]=(op[-1]-op[-2])*.5
      else:co[1:-1]=(op[:-2]-op[2:])*.5;co[0]=-(op[0]+op[1])*.5;co[-1]=(op[-2]+op[-1])*.5
      assert abs(a-np.minimum(co*lo[:,j],co*hi[:,j]).sum())<=tol and abs(b-np.maximum(co*lo[:,j],co*hi[:,j]).sum())<=tol;aff+=1
      l1=float(np.abs(co[s:e]).sum());ident=int(np.count_nonzero(co[s:e])==0)
     if prev is not None:assert a<=prev[0]+tol and b>=prev[1]-tol;nest+=1
     prev=(a,b);width=max(0.,b-a);rw=max(0.,d-c)
     dec.append(dict(**k,L=L,pos=pos,start=s,end=e,kind=kind,scenario=sc,lower=a,upper=b,edge_lower=c,edge_upper=d,width=width,edge_width=rw,visible_work_scale=scale,halfwidth_fraction=width/2/scale if scale>0 else np.nan,width_reduction=1-width/rw if rw>tol else np.nan,narrow=int(width/2<=.1*scale) if scale>0 else None,eps_x=eps[0],eps_F=eps[1],visible_x_min=float(np.nanmin(m[:,0])),visible_x_max=float(np.nanmax(m[:,0])),visible_F_min=float(np.nanmin(m[:,1])),visible_F_max=float(np.nanmax(m[:,1])),coefficient_l1=l1,unrestricted_identifiable=ident))
     grade_inputs.append((key,y,kind,sc,s,e,cols))
with zipfile.ZipFile(A) as z:
 assert z.testzip() is None and set(ledger.file)==set(n for n in z.namelist() if n.endswith('.xlsx'))
 for r in ledger.sort_values('file').itertuples(index=False):
  raw=z.read(r.file);assert sha(raw)==r.sha256;record=Path(r.file).stem;load,protocol,material=record.split('_')
  if protocol=='CA' and record not in set(ca.file):continue
  sheet,arr,bad,form,rids,ns=extract(raw);assert bad==form==0 and len(arr)==r.rows and np.all(np.diff(rids)==1) and np.allclose(np.diff(arr[:,0]),.05,rtol=0,atol=1e-8)
  rec=dict(record=record,load=load,protocol=protocol,material=material,panel='reserved_CA' if protocol=='CA' else 'monotonic_control' if protocol=='M' else 'non_CA_nonmonotonic');units=[]
  if protocol=='CA':
   for c in ca[ca.file==record].itertuples(index=False):
    a=np.searchsorted(rids,c.start_excel_row);b=np.searchsorted(rids,c.end_exclusive_excel_row);v=arr[a:b,1:];assert rids[a]==c.start_excel_row and rids[b]==c.end_exclusive_excel_row and len(v)==c.n and sha(np.asarray(v,dtype='<f8').tobytes())==c.array_sha256;units.append((c.record,v))
  else:units.append((record,arr[:,1:]))
  for unit,v in units:
   roster.append(dict(**rec,unit=unit,source_file=r.file,source_sha256=r.sha256,n=len(v),blocks=len(v)//480,remainder=len(v)%480))
   for b in range(len(v)//480):evalwindow(v[b*480:(b+1)*480],dict(**rec,unit=unit,block=b,source_offset=b*480))
  print(record,flush=True)
def save(d,name):pd.DataFrame(d).to_csv(O/name,index=False,float_format='%.17g',lineterminator='\n')
assert len(dec)==28656 and len(grade_inputs)==len(dec);save(roster,'roster.csv');save(dec,'decision_commit.csv');commit=H(O/'decision_commit.csv')
# Grade only after committing the visible-only endpoints.
d=pd.read_csv(O/'decision_commit.csv',float_precision='round_trip');g=[]
for row,(key,y,kind,sc,s,e,cols) in zip(d.itertuples(index=False),grade_inputs):
 assert (row.record,row.unit,row.block,row.L,round(row.pos,2))==key and row.kind==kind and row.scenario==sc
 if key not in truth:truth[key]=work(y)
 m=y.copy();m[s:e,list(cols)]=np.nan;lo,hi,eps=make_box(m,sc);mask=np.isnan(m);outside=int(np.count_nonzero((y[mask]<lo[mask])|(y[mask]>hi[mask])));ref=truth[key];tol=1e-7+1e-10*max(abs(row.lower),abs(row.upper),abs(ref),1);inside=int(row.lower-tol<=ref<=row.upper+tol);premise=int(outside==0);assert not premise or inside;g.append(dict(W_true=ref,outside_hidden_values=outside,premise_holds=premise,reference_inside=inside))
p=pd.read_csv(R/'v82_truth.csv',float_precision='round_trip');p=p[p.scale=='matched480'];old={(r.record,r.unit,r.block,r.L,round(r.pos,2)):r.W_true for r in p.itertuples(index=False)};assert len(truth)==4776 and set(old)==set(truth) and all(np.isclose(old[k],v,rtol=1e-12,atol=1e-7) for k,v in truth.items())
d=pd.concat([d,pd.DataFrame(g)],axis=1);save(d,'graded.csv')
def summarize(g):
 p=g.premise_holds.astype(bool);i=g.reference_inside.astype(bool);n=g.narrow==1
 return dict(cases=len(g),records=g.record.nunique(),premise_holds=int(p.sum()),reference_inside=int(i.sum()),premise_failure_but_inside=int((~p&i).sum()),narrow_evaluable=int(g.narrow.notna().sum()),narrow=int(n.sum()),narrow_premise=int((n&p).sum()),narrow_premise_fail=int((n&~p).sum()),narrow_reference_outside=int((n&~i).sum()),median_width_J=g.width.median(),median_edge_width_J=g.edge_width.median(),median_width_reduction=g.width_reduction.median(),median_halfwidth_fraction=g.halfwidth_fraction.median(),zero_width_numeric=int((g.width<=1e-7).sum()),unrestricted_identifiable=int((g.unrestricted_identifiable==1).sum()))
summary=[]
for cols in [('kind','scenario'),('panel','kind','scenario','L'),('record','kind','scenario','L')]:
 for keys,g in d.groupby(list(cols),sort=True):summary.append(dict(grouping='|'.join(cols),**dict(zip(cols,keys)),**summarize(g)))
save(summary,'summary.csv');assert H(O/'decision_commit.csv')==commit
qa.update(dict(archive_sha256=H(A),workbook_hashes=67,source_records=d.record.nunique(),matched_windows=len(truth)//6,masks=len(truth),single_and_paired_scenarios=len(d),v82_truth_parity=len(truth),affine_numeric_checks=aff,dependency_relaxed_checks=relax,nested_checks=nest,premise_satisfying_checks=int(d.premise_holds.sum()),premise_satisfying_contradictions=int(((d.premise_holds==1)&(d.reference_inside==0)).sum()),decision_commit_sha256=commit,numpy=np.__version__,pandas=pd.__version__,numba=numba.__version__,python=platform.python_version()))
(O/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa),flush=True)
