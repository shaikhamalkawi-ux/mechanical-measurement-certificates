'''Replay the supplemental frontier figure from pinned source + exact ledger. Usage: python plot_frontier.py original.zip results/frontier.csv figure.pdf'''
import sys
from fractions import Fraction as Q
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['pdf.fonttype']=42
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from frontier import read_source,visible_bounds,visible_min,integral,breakpoints,threshold
x,f,_=read_source(sys.argv[1]);K0=max((f[i]-f[i-1])/(x[i]-x[i-1]) for i in range(1,12));x=x[12:];f=f[12:]
d=pd.read_csv(sys.argv[2]);colors=['#1d5b87','#ba641b','#18785d'];labels=['Visible feasibility','Integral inclusion (hindsight)','Path validity (hindsight)'];fig,axs=plt.subplots(1,2,figsize=(9.2,3.65),layout='constrained')
for c,col,label,sty in zip(colors,['K_visible_over_K0','K_integral_over_K0','K_path_over_K0'],labels,['-','--',':']):
    z=np.sort(d[col].values);axs[0].step(np.r_[1,z,1.23],np.r_[0,np.arange(1,len(z)+1),len(z)],where='post',label=label,color=c,lw=2,linestyle=sty)
axs[0].set(xlim=(1,1.23),ylim=(-.6,28),xlabel='Cap multiplier $K/K_0$',ylabel='Eligible masks (out of 27)',title='(a) Three cap thresholds');axs[0].legend(fontsize=7,loc='upper left');axs[0].grid(alpha=.18)
# Deterministic descriptive example: first lexicographic mask with both inequalities strict.
r=d[(d.strict_visible_integral==1)&(d.strict_integral_path==1)].iloc[0];s=int(r.mask_first)-13;e=int(r.mask_last)-12;X=x[s-1:e+1];F=f[s-1:e+1];a,b=F[0],F[-1];target=integral(X,F);kv=visible_min(X,a,b);ki=threshold(X,a,b,target);kp=max((v-u)/(q-p) for u,v,p,q in zip(F,F[1:],X,X[1:]))
capmax=Q('1.25')*K0; caplist=sorted(set([kv,ki,kp,capmax]+[k for k in breakpoints(X,a,b) if kv<=k<=capmax]));lo,hi=zip(*[visible_bounds(X,a,b,k) for k in caplist]);xx=np.array([float(k/K0) for k in caplist]);
# Use difference to reference in micro-N mm for readable small interval.
Y=np.array([float((v-target)*10**6) for v in lo]);Z=np.array([float((v-target)*10**6) for v in hi]);ax=axs[1];ax.fill_between(xx,Y,Z,color='#a1bcd2',alpha=.5,label='Conditional integral interval');ax.plot(xx,Y,color=colors[0],lw=1);ax.plot(xx,Z,color=colors[0],lw=1);ax.axhline(0,color='black',ls='--',lw=1,label='Recorded reference');
for k,c,lab,sty in zip([kv,ki,kp],colors,['Visible','Integral','Path'],['-','--',':']):ax.axvline(float(k/K0),color=c,ls=sty,lw=1.7,label=lab+' threshold')
ax.set(xlabel='Cap multiplier $K/K_0$',ylabel='Integral minus reference ($\\mu$N mm)',title=f'(b) Missing rows {int(r.mask_first)}–{int(r.mask_last)}');ax.grid(alpha=.15);ax.legend(fontsize=7,loc='upper left');fig.savefig(sys.argv[3]);print('Example missing rows',int(r.mask_first),int(r.mask_last))
