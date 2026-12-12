#!/usr/bin/env python3
"""R5: fixed-window nominal thermal expansion sensitivity; no physical calibration.
Inputs: pinned R4 ZIP + six R3 CSVs. Output: exact prior window IDs, comparison ledger, summaries, QA.
"""
import argparse, csv, hashlib, io, itertools, json, pathlib, zipfile
import numpy as np
import pandas as pd
P=argparse.ArgumentParser();P.add_argument('--inputs',type=pathlib.Path,required=True);P.add_argument('--output',type=pathlib.Path,required=True);a=P.parse_args();a.output.mkdir(parents=True,exist_ok=True)
root=a.inputs;out=a.output
# Public input bridge: retained R4 window ledger and sanitized source identity.
# Original R4 archive is retained separately; its private locator column is excluded.
public=pathlib.Path(__file__).resolve().parent/'archived'
window_path=public/'r4'/'temperature_revisit_audit.csv'
identity_path=public/'source_identity.csv'
assert hashlib.sha256(window_path.read_bytes()).hexdigest()=='5c3fdd2cc29931f81b2db7c718dea793c52af67aa842449e1c314364b7925bce'
assert hashlib.sha256(identity_path.read_bytes()).hexdigest()=='a138f2a7406bcaed445e2660ceb1c3ca84b9685ade76d9f905c6713e2463bba9'
prior=pd.read_csv(window_path,dtype={'experiment':str});prior['experiment']=prior.experiment.str.zfill(2)
identity=pd.read_csv(identity_path)
# documented nominal target assignments for six channels. Not a calibration of actual sensor gap.
nom={'00':[17,17,21,21,25,25],'01':[25,25,17,17,21,21],'02':[21,21,25,25,17,17],'03':[21,21,25,25,17,17],'04':[21,21,25,25,17,17],'05':[21,21,25,25,17,17]}
rows=[]; raw_parity=0; interval_parity=0; slack_parity=0; max_base_shift=0
for rec in identity[identity.source=='laser_temperature'].itertuples(index=False):
 f,=root.glob('*'+rec.file); b=f.read_bytes();assert len(b)==rec.bytes and hashlib.sha256(b).hexdigest()==rec.sha256 and hashlib.md5(b).hexdigest()==rec.provider_md5
 ex=rec.file[:2]; d=pd.read_csv(f,sep='\t',decimal=',');d.index=pd.to_datetime(d.pop('Date'),format='%d.%m.%Y %H:%M:%S.%f');assert d.index.is_unique and d.index.is_monotonic_increasing and np.isfinite(d.to_numpy()).all()
 for p in prior[prior.experiment==ex].itertuples(index=False):
  t1=pd.Timestamp(p.first_start);t2=pd.Timestamp(p.later_start);delta=pd.Timedelta(minutes=30)
  x=d.loc[(d.index>=t1)&(d.index<t1+delta)];y=d.loc[(d.index>=t2)&(d.index<t2+delta)]
  assert len(x)==len(y)==1800 and (np.diff(x.index.asi8)==10**9).all() and (np.diff(y.index.asi8)==10**9).all()
  j=list(d.columns[1:]).index(p.sensor); L=nom[ex][j]; z1=x[p.sensor].to_numpy()*1000;z2=y[p.sensor].to_numpy()*1000;T1=x.PT100.to_numpy();T2=y.PT100.to_numpy()
  # subtraction of nominal target expansion; reference temperature arbitrary because only within-trace differences matter.
  for alpha in (0.,0.5,1.):
   c1=L*1000*alpha*1e-6*(T1-10.);c2=L*1000*alpha*1e-6*(T2-10.);v1=z1-c1;v2=z2-c2
   m=float(np.median(v1));r=float(np.max(np.abs(v1-m)));held=float(np.max(np.abs(v2-m)));lo=float(min(v1.min(),v2.min()));hi=float(max(v1.max(),v2.max()));rr=(hi-lo)/2
   # An unknown, common offset plus symmetric total allowance r+u can fit the corrected indications iff max lower endpoint <= min upper endpoint.
   ustar=max(0.,rr-r); slacks=[0.,0.1,0.5,1.,2.,5.,10.,20.,50.]
   for u in slacks:
    byrange=rr<=r+u+1e-9
    byinterval=float(np.max(np.r_[v1,v2]-(r+u)))<=float(np.min(np.r_[v1,v2]+(r+u)))+2e-9
    assert byrange==byinterval; interval_parity+=1
   # Check threshold on both sides, ignoring numerical-tolerance boundary.
   assert hi-(r+ustar)<=lo+(r+ustar)+1e-9;slack_parity+=1
   if ustar>1e-6: assert hi-(r+ustar-1e-6)>lo+(r+ustar-1e-6)+1e-9;slack_parity+=1
   if alpha==0:
    assert abs(m-p.first_center_um)<1e-6 and abs(r-p.first_radius_um)<1e-7 and abs(rr-p.common_center_min_radius_um)<1e-7 and abs(held-p.later_max_abs_from_first_center_um)<1e-7
    assert (held<=r+1e-9)==bool(p.frozen_center_pass) and (rr<=r+1e-9)==bool(p.common_center_pass);raw_parity+=1
   rows.append(dict(experiment=ex,sensor=p.sensor,target_C=p.temp_target_C,tol_C=p.tol_C,first_start=p.first_start,later_start=p.later_start,nominal_gap_mm=L,alpha_um_per_m_K=alpha,scenario_scope='whole-system nominal correction' if ex in ('00','01','02') else 'sensitivity only; component-specific heating',first_radius_um=r,median_shift_um=float(np.median(v2)-m),max_later_deviation_um=held,frozen_center_fail=held>r+1e-9,common_center_min_radius_um=rr,common_center_fail=rr>r+1e-9,extra_symmetric_allowance_um=ustar,nominal_correction_span_um=float(np.ptp(np.r_[c1,c2])),max_abs_temp_median_difference_C=abs(float(np.median(T2)-np.median(T1)))))
assert raw_parity==len(prior)==120 and len(rows)==360
f=pd.DataFrame(rows)
# Preserve all scopes, especially component-only tests. 0.5 is the reported nominal value, 1.0 stress only, not uncertainty interval.
f.to_csv(out/'fixed_window_sensitivity.csv',index=False,float_format='%.12g')
summary=[];sweep=[]
for scope,g in [('all',f),('whole_system_only',f[f.experiment.isin(['00','01','02'])]),('component_only',f[~f.experiment.isin(['00','01','02'])])]:
 for (tol,alpha),h in g.groupby(['tol_C','alpha_um_per_m_K']):
  summary.append(dict(scope=scope,tol_C=tol,alpha=alpha,n=len(h),experiments=h.experiment.nunique(),frozen_fail=int(h.frozen_center_fail.sum()),common_fail=int(h.common_center_fail.sum()),median_abs_shift_um=float(h.median_shift_um.abs().median()),max_abs_shift_um=float(h.median_shift_um.abs().max()),median_extra_um=float(h.extra_symmetric_allowance_um.median()),max_extra_um=float(h.extra_symmetric_allowance_um.max()),max_nominal_correction_span_um=float(h.nominal_correction_span_um.max())))
  for u in slacks:sweep.append(dict(scope=scope,tol_C=tol,alpha=alpha,extra_allowance_um=u,n=len(h),incompatible=int((h.extra_symmetric_allowance_um>u+1e-9).sum())))
pd.DataFrame(summary).to_csv(out/'summary.csv',index=False,float_format='%.12g');pd.DataFrame(sweep).to_csv(out/'allowance_sweep.csv',index=False,float_format='%.12g')
qa=dict(r4_archived_package_sha256='9ffcd797edd29ff64d8a01156361214710faf60996135a6de050f3f1417b84d0',public_r4_window_sha256=hashlib.sha256(window_path.read_bytes()).hexdigest(),public_identity_sha256=hashlib.sha256(identity_path.read_bytes()).hexdigest(),raw_r4_rows_reproduced=raw_parity,corrected_scenario_rows=len(rows),range_interval_oracle_checks=interval_parity,slack_boundary_checks=slack_parity,source_files_verified=6,scope='retrospective indication stability only; no traceable actual-distance intervals or calibrated error budget; no future coverage; component-only correction is sensitivity only')
(out/'qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps(qa,indent=2));print(pd.DataFrame(summary).query('tol_C==1').to_string(index=False));print(pd.DataFrame(sweep).query('tol_C==1 and alpha==0.5 and scope=="whole_system_only"').to_string(index=False))
