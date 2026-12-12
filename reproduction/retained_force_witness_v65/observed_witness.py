#!/usr/bin/env python3
"""Private research demonstration: report a lower bound on the sampled peak.
Exact rational arithmetic on recorded decimal values; no missing value inferred.
Input contract: consecutive zero-based native indices, paired x/F, one interior paired gap.
No laboratory approval, calibration, physical peak, or measurement uncertainty claim.
"""
import argparse,csv,json
from pathlib import Path
from fractions import Fraction as Q

def decimal(v):
    v=v.strip()
    if not v: raise ValueError('missing decimal')
    # Restrict to actual finite decimal text, not fraction expressions.
    from decimal import Decimal
    d=Decimal(v)
    if not d.is_finite():raise ValueError('nonfinite measurement')
    return Q(d)

def evaluate(rows,force_unit,threshold=None):
    if not isinstance(force_unit,str) or not force_unit.strip():raise ValueError('force unit required')
    if threshold is not None:
        threshold=decimal(threshold)
        if threshold<0:raise ValueError('negative threshold')
    gaps=[];observed=[]
    for i,row in enumerate(rows):
        if len(row)!=3 or row[0].strip()!=str(i):raise ValueError('native indices must be consecutive zero-based integers')
        x,f=row[1].strip(),row[2].strip()
        if bool(x)!=bool(f):raise ValueError('paired missingness required')
        if not x:gaps.append(i);continue
        decimal(x);observed.append((i,decimal(f)))
    n=len(gaps)+len(observed)
    if not gaps or not observed or gaps[0]==0 or gaps[-1]==n-1 or gaps!=list(range(gaps[0],gaps[-1]+1)):
        raise ValueError('one interior paired gap required')
    j,f=max(observed,key=lambda a:abs(a[1]));p=abs(f)
    return {'status':'OBSERVED_SAMPLE_WITNESS','authorization':'NONE — private research; not conformity or deployment approval','force_unit':force_unit,'native_order_and_units':'caller supplied, not independently verified','n':n,'gap_start':gaps[0],'gap_length':len(gaps),'witness_index':j,'witness_signed_force_exact':str(f),'sampled_peak_lower_bound_exact':str(p),'threshold_exact':str(threshold) if threshold is not None else None,'threshold_reach':('REACHED_IN_VISIBLE_SAMPLES' if p>=threshold else 'HOLD') if threshold is not None else 'NOT_REQUESTED','complete_peak_value':'UNKNOWN','scope':'Recorded samples only; no upper bound, missing-sample reconstruction, continuous-time peak, physical load calibration, or conformity decision.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--force-unit',required=True);p.add_argument('--threshold');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:
        with a.input.open(newline='',encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))
        if not rows or rows[0]!=['index','displacement','force']:raise ValueError('CSV header must be index,displacement,force')
        o=evaluate(rows[1:],a.force_unit,a.threshold)
    except (ValueError,ArithmeticError,OSError) as e:o={'status':'HOLD','reason':str(e),'authorization':'NONE'}
    a.output.write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
