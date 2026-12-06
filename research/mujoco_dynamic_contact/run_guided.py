"""Native one-DOF guided slider and independent soft-friction ODE.
Reuse the frozen parent's measurement panel without changing its thresholds.
"""
import hashlib, json, math, platform, sys
from itertools import product
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
import scipy
import mujoco as mj
import run_native as parent
HERE=Path(__file__).resolve().parent
P=parent.P
D=json.loads((HERE/'GUIDED_PROTOCOL.json').read_text())
G=D['gates']
assert hashlib.sha256((HERE/'PROTOCOL.json').read_bytes()).hexdigest()==D['parent_protocol_sha256']
assert mj.__version__==D['version']
m=parent.m; c=parent.c; k=parent.k; A=parent.A; limit=parent.limit
scale=4*P['cycles']*k*A*A
d0,dw=D['solimp'][:2]; beta=2/(dw*D['solref'][0])
def name(mu,freq): return parent.name(mu,freq)
def limit_for(mu): return mu*D['nominal_load_N']
def drive(t,x,freq):
    u=A*math.sin(2*math.pi*freq*t)
    return max(-limit,min(limit,k*(u-x)))
def law(t,x,v,mu,freq):
    F=drive(t,x,freq); free=F-c*v; B=limit_for(mu)
    # Dual of the one-dimensional quadratic problem, with bounded friction force.
    f=max(-B,min(B,-d0*(free+m*beta*v)))
    return F,f,(free+f)/m
def model_xml(mu,dt):
    B=limit_for(mu)
    solref=' '.join(map(str,D['solref'])); solimp=' '.join(map(str,D['solimp']))
    return f"""<mujoco model="guided_joint_friction">
    <compiler angle="radian"/>
    <option timestep="{dt}" gravity="0 0 0" integrator="implicitfast" solver="Newton" iterations="100" tolerance="1e-10"/>
    <worldbody>
      <body name="guided_block">
        <joint name="horizontal" type="slide" axis="1 0 0" damping="{c}" frictionloss="{B}" solreffriction="{solref}" solimpfriction="{solimp}"/>
        <geom name="slider" type="box" size="0.04 0.03 0.025" mass="{m}" contype="0" conaffinity="0"/>
      </body>
    </worldbody>
    <actuator><position name="drive" joint="horizontal" kp="{k}" ctrllimited="true" ctrlrange="{-A} {A}" forcelimited="true" forcerange="{-limit} {limit}"/></actuator>
    </mujoco>"""
def native(mu,freq,dt,out):
    case=name(mu,freq); B=limit_for(mu)
    xml=model_xml(mu,dt); (out/f'{case}_{dt:.5f}.xml').write_text(xml)
    mod=mj.MjModel.from_xml_string(xml); data=mj.MjData(mod)
    assert mod.nq==mod.nv==mod.nu==1
    assert abs(mod.body_mass[1]-m)<1e-12 and abs(mod.dof_frictionloss[0]-B)<1e-12
    assert np.allclose(mod.dof_solref[0],D['solref']) and np.allclose(mod.dof_solimp[0],D['solimp'])
    n=round(P['cycles']/freq/dt); stride=round(P['sample_s']/dt)
    assert n%stride==0
    rows=[]; maxbal=maxlaw=maxact=maxcap=maxx=0.; pospower=0; maxF=0.; prev=None
    works=np.zeros(3); contact_max=0; nonfinite=0; saturated=0
    for i in range(n+1):
        t=i*dt; u=A*math.sin(2*math.pi*freq*t)
        data.ctrl[0]=u; mj.mj_forward(mod,data)
        x=float(data.qpos[0]); v=float(data.qvel[0]); acc=float(data.qacc[0])
        F=float(data.qfrc_actuator[0]); f=float(data.qfrc_constraint[0])
        qF,qf,qa=law(t,x,v,mu,freq)
        assert all(map(math.isfinite,[x,v,acc,F,f,qF,qf,qa]))
        maxbal=max(maxbal,abs(m*acc-(F-c*v+f)))
        maxlaw=max(maxlaw,abs(f-qf)); maxact=max(maxact,abs(F-qF))
        maxcap=max(maxcap,abs(f)-B); maxx=max(maxx,abs(x));maxF=max(maxF,abs(F))
        contact_max=max(contact_max,int(data.ncon));pospower+=int(f*v>1e-10)
        saturated+=int(abs(F)>=limit-1e-9)
        # Native-step work-energy check, signed force times displacement.
        curr=np.array([F,f,-c*v])
        if prev is not None:
            px,pp=prev; works+=(pp+curr)*(x-px)/2
        prev=(x,curr)
        if i%stride==0:
            rows.append(dict(case=case,mu=mu,frequency_Hz=freq,dt_s=dt,sample=i//stride,time_s=round(t,12),command_m=u,x_m=x,v_m_s=v,ax_m_s2=acc,actuator_N=F,joint_friction_N=f,friction_limit_N=B,law_friction_N=qf,force_balance_residual_N=abs(m*acc-(F-c*v+f))))
        if i<n: mj.mj_step(mod,data)
    dK=m*v*v/2
    q=dict(case=case,dt_s=dt,native_steps=n+1,samples=len(rows),max_force_balance_N=maxbal,max_friction_law_N=maxlaw,max_actuator_law_N=maxact,max_cap_excess_N=maxcap,max_abs_x_m=maxx,max_actuator_N=maxF,contact_max=contact_max,warnings=int(np.sum(data.warning.number)),positive_friction_power_states=pospower,actuator_saturation_states=saturated,native_actuator_work_J=float(works[0]),native_joint_friction_work_J=float(works[1]),native_damping_work_J=float(works[2]),kinetic_change_J=dK,work_energy_residual_J=float(dK-works.sum()),sampled_actuator_work_J=parent.trap(rows))
    q['admitted_native']=bool(maxbal<=G['native_balance_max_N'] and maxlaw<=G['friction_law_max_N'] and maxact<=G['actuator_law_max_N'] and maxcap<=G['friction_cap_excess_max_N'] and abs(q['work_energy_residual_J'])/scale<=G['energy_balance_over_scale'] and works[1]<=G['net_friction_work_max_J'] and maxx<=P['missing_displacement_assumption_m'][1] and maxF<=limit+1e-8 and contact_max==0 and q['warnings']==0)
    return rows,q
def reference(mu,freq,rows):
    # Independent continuous ODE integration, not calling MuJoCo.
    times=np.array([r['time_s'] for r in rows])
    R=D['reference_solver']
    def ode(t,y): return [y[1],law(t,*y,mu,freq)[2]]
    res=solve_ivp(ode,(0,float(times[-1])),[0.,0.],t_eval=times,method=R['method'],rtol=R['rtol'],atol=R['atol'],max_step=R['max_step'])
    assert res.success and len(res.t)==len(times)
    refs=[dict(time_s=float(t),x_m=float(x),v_m_s=float(v),actuator_N=drive(t,x,freq),joint_friction_N=law(t,x,v,mu,freq)[1]) for t,x,v in zip(times,*res.y)]
    return refs
def plot(out,curves,admitted):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(13,7),layout='constrained')
    for ax,(case,(native,ref)) in zip(axes.flat,curves.items()):
        ax.plot([a['x_m']*1000 for a in native],[a['actuator_N'] for a in native],label='Native MuJoCo',color='#075985',lw=1.5)
        ax.plot([a['x_m']*1000 for a in ref],[a['actuator_N'] for a in ref],label='Independent ODE',color='#c2410c',lw=.9,ls='--')
        ax.set(title=case+' | '+('admitted' if case in admitted else 'HOLD'),xlabel='Displacement (mm)',ylabel='Actuator force (N)');ax.grid(alpha=.2)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle('Guided slider | Equivalent joint friction | Hypothetical sampled loops')
    fig.savefig(out/'guided_loops.png',dpi=170,metadata={'Software':'matplotlib'});plt.close(fig)
def main():
    out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
    native_rows=[]; audits=[]; grids=[]; curves={}; ok={}
    for mu,freq in product(P['friction'],P['frequency_Hz']):
        case=name(mu,freq); runs={}; ap=[]
        for dt in P['timesteps_s']:
            rows,q=native(mu,freq,dt,out); runs[dt]=rows; native_rows.extend(rows);audits.append(q);ap.append(q['admitted_native'])
        coarse,medium,fine=[runs[d] for d in P['timesteps_s']]
        ref=reference(mu,freq,fine);cf=parent.comparison(coarse,fine);mf=parent.comparison(medium,fine);rf=parent.comparison(ref,fine)
        an=max(abs(r['x_m']-parent.analytic_x(r['time_s'],freq)) for r in fine)/A if mu==0 else None
        gp=P['gates']
        convergence=mf['x_over_A']<=gp['medium_fine_x_over_A'] and mf['F_over_kA']<=gp['medium_fine_F_over_kA'] and mf['work_over_scale']<=gp['medium_fine_work_over_scale']
        odepass=rf['x_over_A']<=G['reference_fine_x_over_A'] and rf['F_over_kA']<=G['reference_fine_F_over_kA'] and rf['work_over_scale']<=G['reference_fine_work_over_scale']
        analytic=an is None or an<=gp['frictionless_fine_analytic_x_over_A']
        ok[case]=bool(all(ap) and convergence and odepass and analytic);curves[case]=(fine,ref)
        grids.append(dict(case=case,mu=mu,frequency_Hz=freq,**{'coarse_fine_'+k:v for k,v in cf.items()},**{'medium_fine_'+k:v for k,v in mf.items()},**{'ode_fine_'+k:v for k,v in rf.items()},analytic_fine_x_over_A=an,convergence_pass=convergence,reference_pass=odepass,analytic_pass=analytic,all_native_gates=all(ap),admitted=ok[case]))
    assert len(audits)==18
    controls=all(ok[name(0,f)] for f in P['frequency_Hz'])
    admitted=[case for case in curves if controls and ok[case]]
    parent.write_csv(out/'native_sampled_traces.csv',native_rows);parent.write_csv(out/'native_step_gate_audit.csv',audits);parent.write_csv(out/'grid_reference_audit.csv',grids)
    parent.write_csv(out/'independent_ode_traces.csv',[dict(case=case,**row) for case,(_,ref) in curves.items() for row in ref])
    rows=[]; ndp=parent.dp_self_test()
    for case in admitted:
        rows.extend(parent.analyse(case,curves[case][0],out,example=case==name(.2,.5)))
    if rows: parent.write_csv(out/'conditional_bounds.csv',rows)
    plot(out,curves,admitted)
    qa=dict(status='NATIVE_GUIDED_COMPLETE' if len(admitted)==6 else 'PARTIAL_OR_HOLD',engine='MuJoCo',version=mj.__version__,physical_cases=6,grid_runs=18,native_sampled_rows=len(native_rows),native_states=sum(q['native_steps'] for q in audits),admitted_cases=admitted,controls_pass=controls,scenario_rows=len(rows),exact_motion_nesting_checks=6*len(rows),exact_work_containment_checks=len(rows),dp_enumeration_checks=ndp,summary=parent.summary(rows),grid_checks=grids,maximum_force_law_error_N=max(q['max_friction_law_N'] for q in audits),maximum_force_balance_error_N=max(q['max_force_balance_N'] for q in audits),maximum_abs_native_work_energy_residual_J=max(abs(q['work_energy_residual_J']) for q in audits),scope=D['claim'])
    def json_scalar(o):
        if isinstance(o,np.generic): return o.item()
        raise TypeError(type(o).__name__)
    qa=json.loads(json.dumps(qa,default=json_scalar,allow_nan=False))
    parent.dump(out/'QA.json',qa);parent.dump(out/'ENVIRONMENT.json',dict(python=sys.version,platform=platform.platform(),mujoco=mj.__version__,numpy=np.__version__,scipy=scipy.__version__))
    print(json.dumps(qa,indent=2,allow_nan=False))
if __name__=='__main__':main()
