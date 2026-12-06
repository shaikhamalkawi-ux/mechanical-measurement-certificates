"""Independent recount of locked V90/V91 and V92 decision ledgers."""
import sys, json, csv, hashlib, zipfile
from pathlib import Path
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()

def verify_zip(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        lines=z.read('SHA256SUMS.txt').decode().splitlines()
        for l in lines:
            h,n=l.split(maxsplit=1);assert H(z.read(n.strip()))==h
        return len(lines)

def main():
    v90,v91,new,out=map(Path,sys.argv[1:]);
    a=pd.read_csv(v90/'results/graded.csv',float_precision='round_trip');b=pd.read_csv(v91/'results/decisions.csv',float_precision='round_trip');c=pd.read_csv(new/'decisions.csv',float_precision='round_trip');d=pd.read_csv(v90/'results/summary.csv',float_precision='round_trip');e=pd.read_csv(v91/'results/summary.csv',float_precision='round_trip');f=pd.read_csv(new/'summary.csv',float_precision='round_trip');
    assert (len(a),len(b),len(c))==(28656,840,4200);assert not a.duplicated(['record','unit','block','L','pos','kind','scenario']).any();assert int(a.premise_holds.sum())==16610 and (a.loc[a.premise_holds.eq(1),'reference_inside']==1).all()
    for (kind,sc),g in a.groupby(['kind','scenario']):
        r=d[(d.grouping=='kind|scenario')&(d.kind==kind)&(d.scenario==sc)].iloc[0];n=g.narrow.eq(1);p=g.premise_holds.eq(1);inside=g.reference_inside.eq(1);assert (len(g),p.sum(),inside.sum(),n.sum(),(n&p).sum(),(n&~inside).sum())==tuple(int(r[k]) for k in ('cases','premise_holds','reference_inside','narrow','narrow_premise','narrow_reference_outside'));assert np.isclose(g.width.median(),r.median_width_J,rtol=1e-10);assert np.isclose(g.width_reduction.median(),r.median_width_reduction,rtol=1e-10);assert (g.loc[n & g.kind.eq('paired'),'panel']=='monotonic_control').all() if kind=='paired' else True
    for (frac,eps),g in b.groupby(['frac','eps_um']):
        r=e[(e.frac==frac)&(e.eps_um==eps)].iloc[0];assert len(g)==r.cases;assert np.isclose(g.sharp_retention_full.median(),r.median_sharp_retention_full,rtol=1e-12);assert np.isclose(g.adjacent_retention_full.median(),r.median_adjacent_retention_full,rtol=1e-12);assert (g.sharp_travel_um>=g.adjacent_um).all()
    for (frac,eps,t),g in c.groupby(['frac','eps_um','threshold_um']):
        r=f[(f.frac==frac)&(f.eps_um==eps)&(f.threshold_um==t)].iloc[0];assert len(g)==r.cases
        for key in ('full_travel','adjacent_travel','sharp_travel','full_joint','adjacent_joint','sharp_joint'):assert int(g[key].sum())==int(r[key]);
        assert int((g.sharp_travel-g.adjacent_travel).sum())==int(r.additional_travel);assert int((g.sharp_joint-g.adjacent_joint).sum())==int(r.additional_joint)
    primary=f[(f.frac>0)&(f.eps_um==.05)&(f.threshold_um==1)];assert primary.additional_travel.sum()==57 and primary.additional_joint.sum()==19
    q={'V90_rows':len(a),'V91_rows':len(b),'V92_threshold_rows':len(c),'V90_groups':6,'V91_groups':9,'V92_groups':45,'primary_additional_travel':57,'primary_additional_joint':19,'status':'PASS','scope':'Saved-ledger recount; not a new EPFL raw replay or metrological validation.'};out.write_text(json.dumps(q,indent=2)+'\n');print(q)
if __name__=='__main__':main()
