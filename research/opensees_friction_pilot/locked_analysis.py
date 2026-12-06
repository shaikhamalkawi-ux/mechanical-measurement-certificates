from fractions import Fraction as F
from itertools import product
import csv, json, math
from pathlib import Path

P = json.loads(PROTOCOL_TEXT)

def history(knots, substeps):
    knots=list(map(F,knots)); out=[knots[0]]
    for a,b in zip(knots,knots[1:]):
        out.extend(a+(b-a)*F(i,substeps) for i in range(1,substeps+1))
    return out

def jenkins_reference(x, links):
    # Exact rational independent reference recurrence for an ideal elastic-perfectly-plastic link.
    total=[F(0)]*len(x)
    for K,Fy in links:
        K,Fy=F(K),F(Fy); force=F(0); previous=F(0)
        for i,xi in enumerate(x):
            force=max(-Fy,min(Fy,force+K*(xi-previous)))
            total[i]+=force;previous=xi
    return total

def opensees_force(x, links, ops):
    # Native OpenSees material test, commits every deformation step.
    ops.wipe(); total=[0.0]*len(x)
    try:
        for tag,(K,Fy) in enumerate(links,1):
            ops.uniaxialMaterial('ElasticPP',tag,float(K),float(Fy/K),float(-Fy/K),0.0)
            ops.testUniaxialMaterial(tag)
            for i,xi in enumerate(x):
                ops.setStrain(float(xi)); value=ops.getStress()
                if isinstance(value,(list,tuple)): value=value[0]
                value=float(value)
                if not math.isfinite(value): raise RuntimeError('Nonfinite OpenSees response')
                total[i]+=value
    finally:
        ops.wipe()
    return total

def work(x,y):
    return sum((y[i]+y[i+1])*(x[i+1]-x[i])/2 for i in range(len(x)-1))

def work_interval(x, lower, upper):
    # One exact displacement channel: signed trapezoidal work is affine in force.
    c=[F(0)]*len(x)
    for i in range(len(x)-1):
        c[i]+=(x[i+1]-x[i])/2;c[i+1]+=(x[i+1]-x[i])/2
    lo=[l if a>=0 else u for a,l,u in zip(c,lower,upper)]
    hi=[u if a>=0 else l for a,l,u in zip(c,lower,upper)]
    wl,wh=work(x,lo),work(x,hi)
    assert wl==sum(a*b for a,b in zip(c,lo))<=wh==sum(a*b for a,b in zip(c,hi))
    return wl,wh,lo,hi

def write_csv(path,rows):
    if not rows: raise ValueError('Empty output '+str(path))
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def fmt(q): return str(q)

def audit_case(case, x, y, capacity):
    n=len(x); full=metrics(y); W=work(x,y); rows=[]; example=None
    for qstr,pattern,(frac,pos) in product(P['q_N'],P['error_patterns'],P['gap_cases']):
        q=F(qstr); r=q/2; step=q/(n-1)
        bias=[-r+step*(i if pattern=='ramp' else min(i,n-1-i)) for i in range(n)]
        e=[r if i%2==0 else -r for i in range(n)]
        z=[a+b+c for a,b,c in zip(y,bias,e)]
        assert all(abs(b)<=r for b in bias) and all(abs(v-u)<=step for u,v in zip(bias,bias[1:]))
        m=round(F(frac)*n); start=1+round(F(pos)*(n-m-2)) if m else 0
        keep=[i for i in range(n) if not start<=i<start+m]; K=set(keep)
        assert keep[0]==0 and keep[-1]==n-1 and len(keep)==n-m
        zz=[z[i] for i in keep]; dd=[step*(j-i) for i,j in zip(keep,keep[1:])]
        box=minima(zz,[q]*len(keep),[F(0)]*(len(keep)-1)); drift=minima(zz,[r]*len(keep),dd)
        for k in ('R','T','E'): assert F(0)<=box[k]<=drift[k]<=full[k],(case,q,pattern,k)
        lo=[z[i]-q if i in K else -capacity for i in range(n)]
        hi=[z[i]+q if i in K else capacity for i in range(n)]
        assert all(a<=v<=b for a,v,b in zip(lo,y,hi))
        wl,wh,_,_=work_interval(x,lo,hi);assert wl<=W<=wh
        th=P['fixed_illustrative_thresholds_N']
        row=dict(case=case,q_N=fmt(q),pattern=pattern,gap_fraction=frac,gap_position=pos,retained=len(keep),native=n,
                 full_work_Nmm=fmt(W),work_lower_Nmm=fmt(wl),work_upper_Nmm=fmt(wh),
                 box_and=all(box[k]>=th[k] for k in th),drift_and=all(drift[k]>=th[k] for k in th))
        for k in ('R','T','E'):
            row.update({f'full_{k}_N':fmt(full[k]),f'box_{k}_N':fmt(box[k]),f'drift_{k}_N':fmt(drift[k])})
        rows.append(row)
        if q==F('0.5') and pattern=='ramp' and frac=='0.1' and pos=='0.5':
            # Directly importable into the public application. Decimal strings (not ratio strings) are required by its input parser.
            # Motion CSV only; exact rational gap-specific drift step is exported as a separate string.
            example=dict(x=x,y=y,z=z,keep=K,r=r,step=step,lo=lo,hi=hi)
    return rows,example

def run_panel(out, engine, ops=None):
    # The local harness may use the rational oracle explicitly. It NEVER creates READY_FOR_CHATGPT.
    assert engine in ('OPENSEES','REFERENCE_HARNESS_ONLY')
    if engine=='OPENSEES' and ops is None: raise RuntimeError('Native OpenSees missing')
    out.mkdir(parents=True,exist_ok=True); traces=[]; qa=[]; led=[]; cases={}; example=None
    for model,links in P['links'].items():
        cap=sum(F(fy) for _,fy in links)
        for name,knots in P['histories'].items():
            case=model+'_'+name; runs={}
            for s in P['substeps_per_segment']:
                x=history(knots,s); ref=jenkins_reference(x,links)
                raw=opensees_force(x,links,ops) if engine=='OPENSEES' else list(map(float,ref))
                err=max(abs(v-float(w)) for v,w in zip(raw,ref)); assert err<=P['force_oracle_max_abs_tol_N'],(case,s,err)
                y=[F(f'{v:.9f}') for v in raw]; assert max(map(abs,y))<=cap
                runs[s]=(x,raw,y)
                traces.extend(dict(engine=engine,case=case,substeps_per_segment=s,sample=i,displacement_mm=fmt(xi),force_native_N=repr(v),force_quantized_N=fmt(yi),reference_force_N=fmt(ri)) for i,(xi,v,yi,ri) in enumerate(zip(x,raw,y,ref)))
                qa.append(dict(case=case,substeps=s,oracle_max_abs_error_N=err,force_cap_N=fmt(cap),sampled_work_Nmm=fmt(work(x,y))))
            x,raw,y=runs[64]; xx,raw2,yy=runs[128];assert x==xx[::2]
            shared=max(abs(v-w) for v,w in zip(raw,raw2[::2]));assert shared<=P['grid_shared_nodes_tol_N'],(case,shared)
            qa[-1].update(shared_grid_max_abs_error_N=shared,absolute_sampled_work_difference_Nmm=float(abs(work(x,y)-work(xx,yy))))
            rows,ex=audit_case(case,x,y,cap);led.extend(rows);cases[case]=(x,y)
            if case=='single_gross_slip':example=ex
    assert len(qa)==12 and len(led)==168 and example is not None
    write_csv(out/'solver_grid_audit.csv',[dict(case=r['case'],substeps=r['substeps'],oracle_max_abs_error_N=r['oracle_max_abs_error_N'],force_cap_N=r['force_cap_N'],sampled_work_Nmm=r['sampled_work_Nmm'],shared_grid_max_abs_error_N=r.get('shared_grid_max_abs_error_N',''),absolute_sampled_work_difference_Nmm=r.get('absolute_sampled_work_difference_Nmm','')) for r in qa]);write_csv(out/'native_solver_traces.csv',traces);write_csv(out/'conditional_bounds.csv',led)
    result={'engine':engine,'physical_cases':6,'grid_runs':12,'scenario_rows':len(led),'individual_bound_nesting_checks':3*len(led),'work_containment_checks':len(led),'oracle_max_abs_error_N':max(r['oracle_max_abs_error_N'] for r in qa),'box_conjunctions':sum(r['box_and'] for r in led),'drift_conjunctions':sum(r['drift_and'] for r in led),'scope':P['claim']}
    result['strict_bound_improvements']={k:sum(F(r[f'drift_{k}_N'])>F(r[f'box_{k}_N']) for r in led) for k in ('R','T','E')}
    (out/'QA.json').write_text(json.dumps(result,indent=2)+'\n');(out/'PROTOCOL.json').write_text(PROTOCOL_TEXT)
    return result,cases
