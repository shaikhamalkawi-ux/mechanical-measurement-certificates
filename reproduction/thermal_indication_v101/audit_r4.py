#!/usr/bin/env python3
"""V100 metrology R4: source identity + archived indication stability; no physical calibration claim.
Run: python audit_r4.py --inputs /path/to/raw --output /path/to/output
Requires numpy, pandas. Input filenames may have a prefix from R3 acquisition.
"""
import argparse, hashlib, json, pathlib, zipfile
import numpy as np
import pandas as pd
P=argparse.ArgumentParser();P.add_argument('--inputs',type=pathlib.Path,required=True);P.add_argument('--output',type=pathlib.Path,required=True); a=P.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
ledger=json.loads((a.inputs/'acquisition_ledger.json').read_text()); acquired=[r for r in ledger if r['status']=='ACQUIRED_SCIENTIFIC_HOLD']; assert len(acquired)==9
# Provider MD5 values independently published on version-specific Zenodo pages.
md5s={
'00RawData_LTS_1m.csv':'58a49613068bef9ddbf1e710380ce4b2',
'01RawData_LTS_1m_SwitchedDistances.csv':'15f475284a3a84e0bbe36b929f899a6c',
'02RawData_LTS_1m_SwitchedDistances2.csv':'7387de915be99ac4e502ab5c4c96962f',
'03RawData_LTS_1m_OnlySensor.csv':'98c76487133ed5554102d569542993b7',
'04RawData_LTS_1m_OnlyMeasuringAmplifier.csv':'bfe3c12148b7fc87801338f23fc8d53f',
'05RawData_LTS_1m_OnlyCable.csv':'5902f6edce67d8e0b46bbb9ecd325f49',
'Force_calibration_perpendicular.zip':'837286445ef7b64331e0b2c3f542673a',
'Indentation_calibration_perpendicular.zip':'3033e938b6765fb61ec811152a59abee',
'Force_Angle_DataTable.xlsx':'e188669db90226349157bc16d31f322b'}
ident=[]; sources=[]; channels=[]; pairrows=[]; excluded=[]; members=[]
for r in sorted(acquired,key=lambda r:r['filename']):
 name=r['filename']; candidates=list(a.inputs.glob('*'+name)); assert len(candidates)==1,(name,candidates); f=candidates[0]; b=f.read_bytes(); sha=hashlib.sha256(b).hexdigest(); md5=hashlib.md5(b).hexdigest(); assert len(b)==r['size'] and sha==r['sha256'] and md5==md5s[name],name
 crc='NA'; nmem=0
 if f.suffix in ('.zip','.xlsx'):
  with zipfile.ZipFile(f) as z:
   assert z.testzip() is None;crc='PASS'; nmem=len(z.namelist())
   for n in z.infolist():members.append(dict(archive=name,member=n.filename,bytes=n.file_size))
 ident.append(dict(source=r['source'],doi=r['doi'],file=name,bytes=len(b),sha256=sha,provider_md5=md5,sha_match=True,md5_match=True,zip_crc=crc,members=nmem))
 if r['source']!='laser_temperature':continue
 d=pd.read_csv(f,sep='\t',decimal=','); t=pd.to_datetime(d.pop('Date'),format='%d.%m.%Y %H:%M:%S.%f',errors='raise');d.index=pd.DatetimeIndex(t); assert np.isfinite(d.to_numpy()).all(); assert d.index.is_unique and d.index.is_monotonic_increasing and d.shape[1]==7
 cols=list(d.columns[1:]); delta=np.diff(d.index.asi8)//10**9; assert (delta>=1).all(); ex=name[:2];
 sources.append(dict(file=name,experiment=ex,rows=len(d),n_sensor_columns=len(cols),start=str(d.index[0]),end=str(d.index[-1]),timestamp_missing_seconds=int(np.sum(delta-1)),n_gaps=int(np.sum(delta>1)),temp_min_C=d.PT100.min(),temp_max_C=d.PT100.max(),missing_cells=int(d.isna().sum().sum())))
 for ch in cols:
  v=d[ch].to_numpy(); channels.append(dict(experiment=ex,sensor=ch,rows=len(v),indication_min_mm=float(v.min()),indication_max_mm=float(v.max()),span_um=float(np.ptp(v)*1000),median_abs_step_um=float(np.median(np.abs(np.diff(v)[delta==1]))*1000),max_abs_step_um=float(np.max(np.abs(np.diff(v)[delta==1]))*1000)))
 # A minute qualifies only if all 60 samples are present. Detect sustained temperature revisits, not every matching sample.
 mt=d.PT100.resample('min').agg(['median','count']); temp=mt['median'].to_numpy(); full=mt['count'].to_numpy()==60; cold=np.nanargmin(temp)
 for tol in (1,2,3):
  for target in (0,10):
   ok=full & (np.abs(temp-target)<=tol); starts=np.flatnonzero(ok & ~np.r_[False,ok[:-1]]); ends=np.flatnonzero(ok & ~np.r_[ok[1:],False])+1
   groups=[(int(s),int(e)) for s,e in zip(starts,ends) if e-s>=60]; pre=[g for g in groups if g[1]<=cold]; post=[g for g in groups if g[0]>cold];
   # Must observe an excursion >=5 C below target between the two visits; no imputation or time reordering.
   if not pre or not post or temp[cold]>target-5:
    excluded.append(dict(experiment=ex,temp_target_C=target,tol_C=tol,reason='no qualifying pre/post cold-excursion visit',n_pre=len(pre),n_post=len(post),coldest_minute_median_C=float(temp[cold])));continue
   g1=pre[-1];g2=post[0];s1=mt.index[g1[1]-30];e1=mt.index[g1[1]-1]+pd.Timedelta(minutes=1);s2=mt.index[g2[1]-30];e2=mt.index[g2[1]-1]+pd.Timedelta(minutes=1);x=d[(d.index>=s1)&(d.index<e1)];y=d[(d.index>=s2)&(d.index<e2)];assert len(x)==len(y)==1800
   for ch in cols:
    z=x[ch].to_numpy()*1000; h=y[ch].to_numpy()*1000; center=float(np.median(z));rad=float(np.max(np.abs(z-center))); maxheld=float(np.max(np.abs(h-center))); unionrad=float((max(z.max(),h.max())-min(z.min(),h.min()))/2);within=int(np.sum(np.abs(h-center)<=rad+1e-9));
    # Compare the smallest constant-center interval for BOTH windows to the frozen earlier radius.
    pairrows.append(dict(experiment=ex,sensor=ch,temp_target_C=target,tol_C=tol,first_start=str(s1),later_start=str(s2),first_minutes=g1[1]-g1[0],later_minutes=g2[1]-g2[0],first_temp_median_C=float(x.PT100.median()),later_temp_median_C=float(y.PT100.median()),temp_median_difference_C=float(y.PT100.median()-x.PT100.median()),first_center_um=center,first_radius_um=rad,later_median_shift_um=float(np.median(h)-center),later_max_abs_from_first_center_um=maxheld,later_within_frozen_radius=within,later_n=1800,frozen_center_pass=maxheld<=rad+1e-9,common_center_min_radius_um=unionrad,common_center_pass=unionrad<=rad+1e-9,necessary_extra_radius_um=max(0.,unionrad-rad)))
for name,rows in [('source_identity',ident),('laser_file_summary',sources),('laser_channel_summary',channels),('temperature_revisit_audit',pairrows),('revisit_exclusions',excluded),('fbg_archive_inventory',members)]:pd.DataFrame(rows).to_csv(a.output/(name+'.csv'),index=False,float_format='%.12g')
pd1=pd.DataFrame(pairrows); c=pd.DataFrame(channels); sf=pd.DataFrame(sources); sums=[]
for tol,g in pd1.groupby('tol_C'):
 sums.append(dict(tol_C=int(tol),sensor_visit_pairs=len(g),experiment_count=g.experiment.nunique(),unique_experiment_temperature_pairs=len(g[['experiment','temp_target_C']].drop_duplicates()),frozen_center_fail=int((~g.frozen_center_pass).sum()),common_center_fail=int((~g.common_center_pass).sum()),median_abs_median_shift_um=float(g.later_median_shift_um.abs().median()),max_abs_median_shift_um=float(g.later_median_shift_um.abs().max()),median_abs_temp_difference_C=float(g.temp_median_difference_C.abs().median()),max_abs_temp_difference_C=float(g.temp_median_difference_C.abs().max())))
pd.DataFrame(sums).to_csv(a.output/'revisit_summary.csv',index=False,float_format='%.12g')
summary=dict(source_files_verified=len(ident),laser_files=len(sources),laser_rows=int(sf.rows.sum()),laser_sensor_readings=int(sf.rows.sum()*6),missing_numeric_cells=int(sf.missing_cells.sum()),missing_seconds=int(sf.timestamp_missing_seconds.sum()),timestamp_gaps=int(sf.n_gaps.sum()),sensor_experiment_traces=len(channels),min_full_trace_span_um=float(c.span_um.min()),max_full_trace_span_um=float(c.span_um.max()),fbg_files=3,revisit_summaries=sums,scientific_admission='observed indication stability only; fixed true distance, simultaneous hard error bounds and operational calibration HOLD')
(a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
