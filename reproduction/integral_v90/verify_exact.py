"""Post-score implementation audit. Exact rational DP on a deterministic hash sample of archived boxes.
Not an unseen scientific panel. Every box endpoint is the exact value of the binary64 input used by run.py.
"""
from pathlib import Path
import sys,zipfile,hashlib,itertools,json,math
from fractions import Fraction
import numpy as np,pandas as pd
from source_parser import extract,sha
R=Path(__file__).resolve().parent; archive=Path(sys.argv[1]); results=Path(sys.argv[2]); output=Path(sys.argv[3]);d=pd.read_csv(results/'graded.csv',float_precision='round_trip'); ca=pd.read_csv(R/'frozen_ca_cycles.csv');ledger=pd.read_csv(R/'frozen_source_ledger.csv')
keys=['record','unit','block','L','pos','kind','scenario']
d['keyhash']=[hashlib.sha256('|'.join(map(str,k)).encode()).hexdigest() for k in d[keys].itertuples(index=False,name=None)]
# post-score deterministic QA selection, two cases per panel x kind x scenario; plus inherited exact-identifiability mask at both uncertainty levels.
s=d.sort_values('keyhash').groupby(['panel','kind','scenario'],sort=True).head(2)
exact=d[d.unrestricted_identifiable==1];s=pd.concat([s,d.merge(exact[keys[:-1]],on=keys[:-1])]).drop_duplicates(keys).sort_values(keys)

def integer_vertices(lo,hi):
 # all binary64 values have power-of-two denominators; scale each coordinate separately.
 den=[];vv=[]
 for j in range(2):
  a=[float(v).as_integer_ratio() for v in np.r_[lo[:,j],hi[:,j]]];dd=max(q for p,q in a);den.append(dd);vv.append([p*(dd//q) for p,q in a])
 n=len(lo);return [list(set(itertools.product((vv[0][i],vv[0][i+n]),(vv[1][i],vv[1][i+n])))) for i in range(n)],2*den[0]*den[1]
def exact_bounds(lo,hi):
 v,den=integer_vertices(lo,hi);prev={p:(0,0) for p in v[0]}
 for states in v[1:]:
  cur={}
  for q in states:
   edges=[((p[1]+q[1])*(q[0]-p[0]),a,b) for p,(a,b) in prev.items()];cur[q]=(min(e+a for e,a,b in edges),max(e+b for e,a,b in edges))
  prev=cur
 return Fraction(min(a for a,b in prev.values()),den),Fraction(max(b for a,b in prev.values()),den)
rows=[]
with zipfile.ZipFile(archive) as z:
 for rec,group in s.groupby('record',sort=True):
  r=ledger[ledger.file.map(lambda f:Path(f).stem)==rec].iloc[0];raw=z.read(r.file);assert sha(raw)==r.sha256;_,arr,bad,form,ids,_=extract(raw);assert bad==form==0
  for q in group.itertuples(index=False):
   v=arr[:,1:]
   if q.protocol=='CA':
    c=ca[ca.record==q.unit].iloc[0];v=v[np.searchsorted(ids,c.start_excel_row):np.searchsorted(ids,c.end_exclusive_excel_row)]
   y=v[q.source_offset:q.source_offset+480].copy();cols={'force_only':(1,),'displacement_only':(0,),'paired':(0,1)}[q.kind];y[q.start:q.end,list(cols)]=np.nan;l=np.nanmin(y,axis=0);u=np.nanmax(y,axis=0);e=(u-l)*(.005 if q.scenario else 0);lo=np.where(np.isnan(y),l,y)-e;hi=np.where(np.isnan(y),u,y)+e
   a,b=exact_bounds(lo,hi);ae=abs(float(a)-q.lower);be=abs(float(b)-q.upper);tol=1e-7+1e-10*max(abs(q.lower),abs(q.upper),1);assert ae<=tol and be<=tol
   rows.append(dict(**{k:getattr(q,k) for k in keys},exact_lower_numerator=str(a.numerator),exact_lower_denominator=str(a.denominator),exact_upper_numerator=str(b.numerator),exact_upper_denominator=str(b.denominator),float_lower_error=ae,float_upper_error=be,exact_zero_width=int(a==b)))
pd.DataFrame(rows).to_csv(output,index=False,float_format='%.17g',lineterminator='\n');print(json.dumps(dict(cases=len(rows),endpoint_comparisons=2*len(rows),max_abs_endpoint_error=max(max(r['float_lower_error'],r['float_upper_error']) for r in rows),zero_width_exact=sum(r['exact_zero_width'] for r in rows))))
