"""Native MuJoCo contact pilot. All physical/design settings frozen in PROTOCOL.json.
No fallback solver. Conditional work bounds use exact integer corner DP.
"""
import csv, hashlib, json, math, platform, random, statistics, sys
from pathlib import Path
from itertools import product
import mujoco as mj
import numpy as np
from locked_kernels import minima, metrics

HERE=Path(__file__).resolve().parent
P=json.loads((HERE/'PROTOCOL.json').read_text())
S=P['quantization_scale']
assert mj.__version__==P['version']
assert hashlib.sha256((HERE/'locked_kernels.py').read_bytes()).hexdigest()==P['kernel_sha256']
A=P['actuator_displacement_amplitude_m']; k=P['spring_N_m']; m=P['mass_kg']
c=P['horizontal_damping_N_s_m']; cz=P['vertical_damping_N_s_m']; g=P['gravity_m_s2']
limit=P['actuator_force_limit_N']; C=P['contact']; G=P['gates']

def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
def write_csv(path,rows):
    assert rows
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def name(mu,freq):
    return 'mu'+str(mu).replace('.','p')+'_f'+str(freq).replace('.','p')
def xml(mu,dt):
    condim=1 if mu==0 else 3
    return f"""<mujoco model="dynamic_friction_block">
    <compiler angle="radian"/>
    <option timestep="{dt}" gravity="0 0 {-g}" integrator="{C['integrator']}" solver="{C['solver']}" cone="{C['cone']}" iterations="{C['iterations']}" tolerance="{C['tolerance']}"/>
    <worldbody>
      <geom name="floor" type="plane" size="1 1 0.1" condim="{condim}" friction="{mu} 0.005 0.0001" solref="{C['solref']}" solimp="{C['solimp']}"/>
      <body name="block" pos="0 0 0.025">
        <joint name="horizontal" type="slide" axis="1 0 0" damping="{c}"/>
        <joint name="vertical" type="slide" axis="0 0 1" damping="{cz}"/>
        <geom name="slider" type="box" size="0.04 0.03 0.025" mass="{m}" condim="{condim}" friction="{mu} 0.005 0.0001" solref="{C['solref']}" solimp="{C['solimp']}"/>
      </body>
    </worldbody>
    <actuator>
      <position name="drive" joint="horizontal" kp="{k}" ctrllimited="true" ctrlrange="{-A} {A}" forcelimited="true" forcerange="{-limit} {limit}"/>
    </actuator>
    </mujoco>"""
def analytic_x(t,freq):
    # Unsaturated, frictionless linear oscillator with zero initial x and v.
    w=2*math.pi*freq; gamma=c/(2*m); wd=math.sqrt(k/m-gamma**2)
    den=(k-m*w*w)**2+(c*w)**2
    a=k*A*(k-m*w*w)/den; b=-k*A*c*w/den
    cc=-b; dd=(gamma*cc-a*w)/wd
    return a*math.sin(w*t)+b*math.cos(w*t)+math.exp(-gamma*t)*(cc*math.cos(wd*t)+dd*math.sin(wd*t))
def native(mu,freq,dt,out):
    case=name(mu,freq)
    source=xml(mu,dt)
    (out/f'{case}_{dt:.5f}.xml').write_text(source)
    model=mj.MjModel.from_xml_string(source)
    data=mj.MjData(model)
    assert model.nq==2 and model.nv==2 and model.nu==1 and abs(model.body_mass[1]-m)<1e-12
    data.ctrl[0]=0
    for _ in range(round(P['settle_s']/dt)): mj.mj_step(model,data)
    assert abs(data.qpos[0])<1e-10 and abs(data.qvel[0])<1e-10
    data.time=0
    n=round((P['cycles']/freq)/dt); stride=round(P['sample_s']/dt)
    assert n%stride==0 and abs(stride*dt-P['sample_s'])<1e-12
    rows=[]
    for i in range(n+1):
        t=i*dt
        y=A*math.sin(2*math.pi*freq*t)
        data.ctrl[0]=y
        if i%stride==0:
            mj.mj_forward(model,data)
            x,z=map(float,data.qpos); v,vz=map(float,data.qvel)
            ax,az=map(float,data.qacc); force=float(data.qfrc_actuator[0])
            fc,normal=map(float,data.qfrc_constraint)
            residual=max(abs(m*ax-(force-c*v+fc)),abs(m*az-(normal-m*g-cz*vz)))
            row=dict(case=case,mu=mu,frequency_Hz=freq,dt_s=dt,sample=i//stride,time_s=round(t,12),command_m=y,x_m=x,z_offset_m=z,v_m_s=v,vz_m_s=vz,ax_m_s2=ax,az_m_s2=az,actuator_N=force,contact_tangential_N=fc,normal_N=normal,contacts=int(data.ncon),force_balance_residual_N=residual,friction_power_W=fc*v)
            assert all(math.isfinite(vv) for vv in row.values() if isinstance(vv,(int,float)))
            rows.append(row)
        if i<n: mj.mj_step(model,data)
    warnings=int(np.sum(data.warning.number))
    return rows,warnings
def trap(rows,channel='actuator_N'):
    return sum((a[channel]+b[channel])*(b['x_m']-a['x_m'])/2 for a,b in zip(rows,rows[1:]))
def physical(rows,mu,warnings):
    return dict(samples=len(rows),max_balance_N=max(a['force_balance_residual_N'] for a in rows),max_cone_excess_N=max(0,max(abs(a['contact_tangential_N'])-mu*a['normal_N'] for a in rows)),max_normal_deviation_fraction=max(abs(a['normal_N']-m*g) for a in rows)/(m*g),mean_normal_deviation_fraction=abs(statistics.mean(a['normal_N'] for a in rows)-m*g)/(m*g),min_contacts=min(a['contacts'] for a in rows),max_actuator_N=max(abs(a['actuator_N']) for a in rows),max_abs_x_m=max(abs(a['x_m']) for a in rows),sampled_actuator_work_J=trap(rows),sampled_contact_work_J=trap(rows,'contact_tangential_N'),warnings=warnings)
def comparison(a,b):
    assert len(a)==len(b) and [r['time_s'] for r in a]==[r['time_s'] for r in b]
    return dict(x_over_A=max(abs(i['x_m']-j['x_m']) for i,j in zip(a,b))/A,F_over_kA=max(abs(i['actuator_N']-j['actuator_N']) for i,j in zip(a,b))/(k*A),work_over_scale=abs(trap(a)-trap(b))/(4*P['cycles']*k*A*A))
def admissible(q):
    return (q['max_balance_N']<=G['force_balance_max_N'] and q['max_cone_excess_N']<=G['cone_excess_max_N'] and q['max_normal_deviation_fraction']<=G['normal_max_deviation_fraction'] and q['mean_normal_deviation_fraction']<=G['normal_mean_deviation_fraction'] and q['min_contacts']>=1 and q['max_actuator_N']<=limit+1e-8 and q['max_abs_x_m']<=P['missing_displacement_assumption_m'][1] and q['warnings']==0)

def qint(v): return int(round(float(v)*S))
def twice_work(x,f): return sum((a+b)*(v-u) for u,v,a,b in zip(x,x[1:],f,f[1:]))
def corners(xb,fb): return [(x,f) for x in xb for f in fb]
def edge(a,b): return (a[1]+b[1])*(b[0]-a[0])
def work_dp(xb,fb):
    prev=corners(xb[0],fb[0]); lo=[0]*len(prev); hi=[0]*len(prev)
    for xx,ff in zip(xb[1:],fb[1:]):
        nxt=corners(xx,ff)
        lo,hi=[min(v+edge(a,b) for a,v in zip(prev,lo)) for b in nxt],[max(v+edge(a,b) for a,v in zip(prev,hi)) for b in nxt]
        prev=nxt
    return min(lo),max(hi)
def dp_self_test():
    rng=random.Random(56696)
    for _ in range(80):
        n=rng.randint(2,5)
        xx=[tuple(sorted([rng.randint(-4,4),rng.randint(-4,4)])) for i in range(n)]
        ff=[tuple(sorted([rng.randint(-4,4),rng.randint(-4,4)])) for i in range(n)]
        vals=[sum(edge(a,b) for a,b in zip(z,z[1:])) for z in product(*(corners(a,b) for a,b in zip(xx,ff)))]
        assert work_dp(xx,ff)==(min(vals),max(vals))
    return 80
def inject(y,q,pattern):
    r=q//2; step=q//(len(y)-1)
    bias=[-r+step*(i if pattern=='ramp' else min(i,len(y)-1-i)) for i in range(len(y))]
    z=[v+b+(r if i%2==0 else -r) for i,(v,b) in enumerate(zip(y,bias))]
    assert all(abs(b)<=r for b in bias) and all(abs(a-b)<=step for a,b in zip(bias,bias[1:]))
    assert all(abs(a-b)<=q for a,b in zip(y,z))
    return z,r,step
def dec(v): return f'{v/S:.9f}'
def analyse(case,trace,out,example=False):
    x=[qint(a['x_m']) for a in trace]; f=[qint(a['actuator_N']) for a in trace]
    n=len(x); full={'x':metrics(x),'F':metrics(f)}; W=twice_work(x,f)
    gap_cases=[(0,0)]+[(q,p) for q in P['missing_fractions'][1:] for p in P['missing_positions']]
    rows=[]
    for budget,pattern,(frac,pos) in product(P['error_allowances'],P['patterns'],gap_cases):
        qx,qf=qint(budget['x_m']),qint(budget['F_N'])
        zx,rx,sx=inject(x,qx,pattern); zf,rf,sf=inject(f,qf,pattern)
        gap=round(frac*(n-2)); start=1+round(pos*(n-2-gap)) if gap else 0
        keep=[i for i in range(n) if not start<=i<start+gap]; K=set(keep)
        assert keep[0]==0 and keep[-1]==n-1 and len(K)==n-gap
        bounds={}
        row=dict(case=case,pattern=pattern,q_x_m=budget['x_m'],q_F_N=budget['F_N'],gap_fraction=frac,gap_position=pos,retained=len(keep),native_samples=n)
        for key,z,q,r,s in [('x',zx,qx,rx,sx),('F',zf,qf,rf,sf)]:
            zz=[z[i] for i in keep]; d=[s*(b-a) for a,b in zip(keep,keep[1:])]
            box=minima(zz,[q]*len(keep),[0]*(len(keep)-1))
            drift=minima(zz,[r]*len(keep),d)
            for metric in ('R','T','E'):
                assert 0<=box[metric]<=drift[metric]<=full[key][metric],(case,key,metric)
                for lab,values in [('reference',full[key]),('box',box),('drift',drift)]:
                    row[f'{key}_{metric}_{lab}']=values[metric]
            th=P['illustrative_thresholds'][key]
            row[f'{key}_box_and']=int(all(box[t]>=qint(v) for t,v in th.items()))
            row[f'{key}_drift_and']=int(all(drift[t]>=qint(v) for t,v in th.items()))
        xcap=tuple(map(qint,P['missing_displacement_assumption_m']))
        fcap=tuple(map(qint,P['missing_drive_force_assumption_N']))
        xb=[(zx[i]-qx,zx[i]+qx) if i in K else xcap for i in range(n)]
        fb=[(zf[i]-qf,zf[i]+qf) if i in K else fcap for i in range(n)]
        assert all(a<=v<=b for (a,b),v in zip(xb,x)) and all(a<=v<=b for (a,b),v in zip(fb,f))
        lo,hi=work_dp(xb,fb); assert lo<=W<=hi
        row.update(work_reference_twice_integer=W,work_lower_twice_integer=lo,work_upper_twice_integer=hi,work_reference_J=W/(2*S*S),work_lower_J=lo/(2*S*S),work_upper_J=hi/(2*S*S),work_sign_certified=int(lo>0 or hi<0))
        rows.append(row)
        if example and budget==P['error_allowances'][0] and pattern=='ramp' and frac==.1 and pos==.5:
            write_csv(out/'app_work_example.csv',[dict(sample=i,x_low=dec(xb[i][0]),x_high=dec(xb[i][1]),f_low=dec(fb[i][0]),f_high=dec(fb[i][1])) for i in range(n)])
            write_csv(out/'app_force_example.csv',[dict(sample=i,value=dec(zf[i]),radius=dec(rf)) for i in keep])
            dump(out/'app_example_assumptions.json',dict(case=case,displacement_unit='m',force_unit='N',work_unit='J',work_path='open',motion_model='drift',force_drift_step_N=dec(sf),force_residual_radius_N=dec(rf),meaning='Synthetic native MuJoCo samples; hypothetical injected error and stipulated missing boxes.',work_lower_J=lo/(2*S*S),work_upper_J=hi/(2*S*S),work_exact_twice_integer=[lo,hi],scale=S))
    assert len(rows)==28
    return rows
def summary(rows):
    masked=[r for r in rows if r['gap_fraction']>0]
    result={}
    for channel in ('x','F'):
        for metric in ('R','T','E'):
            key=channel+'_'+metric
            subset=[r for r in masked if r[key+'_reference']>0]
            result[key]=dict(masked_count=len(subset),box_median_pct=statistics.median(100*r[key+'_box']/r[key+'_reference'] for r in subset) if subset else None,drift_median_pct=statistics.median(100*r[key+'_drift']/r[key+'_reference'] for r in subset) if subset else None,strict_improvements=sum(r[key+'_drift']>r[key+'_box'] for r in rows))
        result[channel+'_decisions']=dict(box=sum(r[channel+'_box_and'] for r in rows),drift=sum(r[channel+'_drift_and'] for r in rows))
    result['work_sign']={k:dict(rows=len(s),certified=sum(r['work_sign_certified'] for r in s)) for k,s in [('all',rows),('masked',masked),('unmasked',[r for r in rows if r['gap_fraction']==0])]}
    return result
def plot(out,allfine,gates):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,3,figsize=(13,7),layout='constrained')
    for ax,(case,trace) in zip(axs.flat,allfine.items()):
        x=[r['x_m']*1000 for r in trace]; f=[r['actuator_N'] for r in trace]
        ax.plot(x,f,lw=1.2,color='#075985')
        ax.set(title=case+' | '+('admitted' if gates[case] else 'HOLD'),xlabel='Block displacement (mm)',ylabel='Actuator force (N)')
        ax.grid(alpha=.2)
    fig.suptitle('MuJoCo 3.3.7 | Hypothetical dynamic sliding block | Sampled actuator loops')
    fig.savefig(out/'dynamic_loops.png',dpi=170,metadata={'Software':'matplotlib'})
    plt.close(fig)
def main():
    out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
    count=dp_self_test(); native_rows=[]; audits=[]; gates={}; fine={}; grid_records=[]
    for mu,freq in product(P['friction'],P['frequency_Hz']):
        case=name(mu,freq); runs={}; physical_pass=[]
        for dt in P['timesteps_s']:
            r,w=native(mu,freq,dt,out); runs[dt]=r; native_rows.extend(r)
            q=physical(r,mu,w); okay=admissible(q);physical_pass.append(okay)
            audits.append(dict(case=case,dt_s=dt,physical_checks_pass=okay,**q))
        coarse,medium,last=[runs[dt] for dt in P['timesteps_s']]
        cf=comparison(coarse,last); mf=comparison(medium,last)
        analytic=None
        if mu==0:
            analytic=max(abs(a['x_m']-analytic_x(a['time_s'],freq)) for a in last)/A
        conv=mf['x_over_A']<=G['medium_fine_x_over_A'] and mf['F_over_kA']<=G['medium_fine_F_over_kA'] and mf['work_over_scale']<=G['medium_fine_work_over_scale']
        ap=analytic is None or (analytic<=G['frictionless_fine_analytic_x_over_A'] and max(abs(a['actuator_N']) for a in last)<limit)
        gates[case]=bool(all(physical_pass) and conv and ap)
        fine[case]=last
        grid_records.append(dict(case=case,mu=mu,frequency_Hz=freq,**{'coarse_fine_'+k:v for k,v in cf.items()},**{'medium_fine_'+k:v for k,v in mf.items()},analytic_fine_x_over_A=analytic,convergence_pass=conv,analytic_pass=ap,admitted=gates[case]))
    assert len(fine)==6 and len(audits)==18
    write_csv(out/'native_sampled_traces.csv',native_rows);write_csv(out/'physical_checks.csv',audits);write_csv(out/'grid_checks.csv',grid_records)
    # Controls gate all frictional performance admission, not merely individual cases.
    controls=all(gates[name(0,f)] for f in P['frequency_Hz'])
    admitted=[case for case in fine if controls and gates[case]]
    rows=[]
    for case in admitted:
        rows.extend(analyse(case,fine[case],out,example=case==name(.2,.5)))
    if rows:write_csv(out/'conditional_bounds.csv',rows)
    plot(out,fine,gates)
    qa=dict(engine='MuJoCo',version=mj.__version__,status='NATIVE_PANEL_COMPLETE' if len(admitted)==6 else 'PARTIAL_OR_HOLD',physical_cases=6,grid_runs=18,native_sampled_rows=len(native_rows),admitted_cases=admitted,controls_pass=controls,scenario_rows=len(rows),exact_motion_nesting_checks=6*len(rows),exact_work_containment_checks=len(rows),dp_enumeration_checks=count,summary=summary(rows),grid_checks=grid_records,scope=P['scope'])
    dump(out/'QA.json',qa);dump(out/'ENVIRONMENT.json',dict(python=sys.version,platform=platform.platform(),mujoco=mj.__version__,numpy=np.__version__))
    print(json.dumps(qa,indent=2,allow_nan=False))
if __name__=='__main__': main()
