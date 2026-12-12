"""Independent stored-coordinate verification and paired full-versus-mask audit.
Post-outcome descriptive extension; no calibration, new thresholds, or device-level inference.
"""
import argparse,csv,hashlib,io,json,zipfile
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
from scipy.io import loadmat

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,rows):
 with p.open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def calc(a):
 # Exact integer encoding; extrema on both sides of every middle coordinate.
 pairs=[float(v).as_integer_ratio() for v in a];D=max(d for n,d in pairs)
 y=[n*(D//d) for n,d in pairs];assert all(D%d==0 for n,d in pairs)
 m=len(y);lo=np.empty(m,dtype=object);hi=lo.copy();lo[-1]=hi[-1]=y[-1]
 for j in range(m-2,-1,-1):lo[j]=min(y[j],lo[j+1]);hi[j]=max(y[j],hi[j+1])
 l=h=y[0];E=0
 for j in range(1,m-1):
  E=max(E,y[j]-max(l,lo[j+1]),min(h,hi[j+1])-y[j]);l=min(l,y[j]);h=max(h,y[j])
 return (Q(max(y)-min(y),D),Q(sum(abs(y[j+1]-y[j]) for j in range(m-1)),D),Q(E,D))
def key(r):return (r['protocol'],r['valve'],Q(r['fraction']),Q(r['position']))
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 assert sha(a.source)=='5c86f86d73cda63b2adee65d9ed4a7a38a217bd3e7b372ae0c6a805718be3c47'
 z=zipfile.ZipFile(a.source);assert z.testzip() is None
 rows=list(csv.DictReader((a.evidence/'results/motion_metrics.csv').open()));old=list(csv.DictReader((a.evidence/'results/threshold_decisions.csv').open()));lookup={(key(r),Q(r['threshold_fraction']),r['metric']):r for r in old};assert len(lookup)==672
 inv={r['member']:r for r in csv.DictReader((a.evidence/'results/source_inventory.csv').open())}
 assert len(rows)==56 and len({key(r) for r in rows})==56
 raw={};checks=Counter();exact={};protocols=sorted(set(r['protocol'] for r in rows))
 for pr in protocols:
  ips=[]
  for valve in ['grafite','teflon']:
   name=f'Experimental Data/MA/{valve}_{pr}.mat';b=z.read(name);assert hashlib.sha256(b).hexdigest()==inv[name]['sha256'];d=loadmat(io.BytesIO(b));x=np.asarray(d['LVDT_'+valve],dtype=np.float64).ravel();ip=np.asarray(d['IP_'+valve]).ravel();assert len(x)==len(ip) and np.isfinite(x).all();ips.append(ip);raw[pr,valve]=x;checks['raw_coordinate_rows']+=len(x);checks['mat_sha']+=1
  assert np.array_equal(*ips);checks['paired_command_rows']+=len(ips[0])
 for r in rows:
  k=key(r);x=raw[k[:2]];N=len(x);f,p=k[2:];m=round(f*N);s=0 if not m else 1+round(p*(N-m-2));assert N==int(r['n']) and s==int(r['start']) and m==int(r['length']);keep=x if not m else np.concatenate((x[:s],x[s+m:]));g0,g1=Q(r['gain0_mm_per_V']),Q(r['gain1_mm_per_V']);assert (g0,g1)==(Q('2.9'), Q('2.858') if k[1]=='grafite' else Q('2.425'))
  R,T,E=calc(keep);vals=(R,T,E);assert vals==tuple(Q(r[j+'_V_exact']) for j in ('R','T','E'));checks['exact_motion_values']+=3
  c=(R,T/4,2*E,min(R,T/4,2*E));exact[k]=c
  for n,v in zip(('R','T','E','AND'),c):
   assert Q(r[n+'_a_max_nominal_mm_exact'])==v*g0 and Q(r[n+'_a_max_alt_mm_exact'])==v*g1;checks['critical_endpoints']+=2
   for t in (Q(1,10),Q(1,2),Q(9,10)):
    a0=t*29;d0=int(v*g0>=a0);d1=int(v*g1>=a0);o=lookup[k,t,n];assert (d0,d1,int(d0!=d1))==tuple(int(o[j]) for j in ('nominal_positive','alternative_positive','conversion_sensitive'));checks['decision_parity']+=1
 for k,c in exact.items():
  full=exact[(*k[:2],Q(0),Q(0))];assert all(x<=y for x,y in zip(c,full));checks['monotone_masks']+=4 if k[2] else 0
 transitions=[];counts=Counter()
 for r in old:
  k=key(r);pr,v,f,p=k;t=Q(r['threshold_fraction']);n=r['metric']
  if not f:continue
  full=lookup[(pr,v,Q(0),Q(0)),t,n];a0=int(full['conversion_sensitive']);a1=int(r['conversion_sensitive']);status={(0,0):'neither_sensitive',(0,1):'newly_sensitive',(1,0):'sensitivity_lost',(1,1):'persistent_sensitive'}[a0,a1];counts[v,n,status]+=1
  idx=('R','T','E','AND').index(n);g0=Q('2.9');g1=Q('2.858') if v=='grafite' else Q('2.425');c0=exact[(pr,v,Q(0),Q(0))][idx];c1=exact[k][idx]
  transitions.append(dict(protocol=pr,valve=v,fraction=str(f),position=str(p),threshold_mm=str(t*29),metric=n,full_nominal=full['nominal_positive'],full_alternative=full['alternative_positive'],masked_nominal=r['nominal_positive'],masked_alternative=r['alternative_positive'],status=status,full_critical_nominal=str(c0*g0),full_critical_alternative=str(c0*g1),masked_critical_nominal=str(c1*g0),masked_critical_alternative=str(c1*g1)))
 write(a.out/'paired_decisions.csv',transitions)
 summary=[]
 for v in ['grafite','teflon']:
  for n in ('R','T','E','AND'):
   summary.append(dict(valve=v,metric=n,cases=72,**{s:counts[v,n,s] for s in ['neither_sensitive','persistent_sensitive','newly_sensitive','sensitivity_lost']}))
 write(a.out/'paired_summary.csv',summary)
 new=[r for r in transitions if r['status']=='newly_sensitive'];write(a.out/'new_sensitivity_cases.csv',new)
 qa=dict(checks=dict(checks),masked_decisions=len(transitions),full_decisions=len(old)-len(transitions),source_sha256=sha(a.source),scope='Exact stored coordinates, two stipulated gains; paired post-outcome diagnostic, not calibrated uncertainty or independent devices.')
 (a.out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print(summary)
if __name__=='__main__':main()
