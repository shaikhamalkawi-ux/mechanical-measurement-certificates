from pathlib import Path
import argparse
import numpy as np,pandas as pd
import matplotlib.pyplot as plt
ap=argparse.ArgumentParser();ap.add_argument('results',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
d=pd.read_csv(a.results/'summary.csv'); m=pd.read_csv(a.results/'mask_results.csv'); x=np.arange(len(d)); inside_bad=[];outside_bad=[]
for factor in d.factor:
    g=m[(m.factor==factor)&m.visible_feasible&~m.hidden_premise]; inside_bad.append(int(g.reference_inside.eq(True).sum()));outside_bad.append(int(g.reference_inside.eq(False).sum()))
plt.rcParams.update({'font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(7.4,3.0),gridspec_kw={'width_ratios':[1.4,1]}); bottom=np.zeros(len(d));
for vals,lab,color,hatch in [(d.hidden_premise_valid,'Premise valid','#0072B2',''),(inside_bad,'Invalid; reference inside','#E69F00','//'),(outside_bad,'Invalid; reference outside','#D55E00','xx'),(d.masks-d.feasible,'Infeasible at anchors','#BBBBBB','..')]:
    ax[0].bar(x,vals,bottom=bottom,color=color,edgecolor='black',linewidth=.4,hatch=hatch,label=lab,width=.66)
    for i,(v,b) in enumerate(zip(vals,bottom)):
        if v>=2: ax[0].text(i,b+v/2,str(int(v)),ha='center',va='center',fontsize=8,color='white' if color in ['#0072B2','#D55E00'] else 'black')
    bottom+=np.asarray(vals)
ax[0].set(ylabel='Dependent masks (out of 27)',ylim=(0,29),xticks=x,xticklabels=['1','1.10','1.25','1.50','2.00'],xlabel='Multiplier of training slope cap');ax[0].set_title('(a) Premise vs. feasibility',loc='left',fontsize=10);ax[0].legend(fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.25),ncol=2,frameon=False)
ax[1].plot(x,d.median_reduction_feasible_pct,'o--',color='#D55E00',label='All feasible');ax[1].plot(x,d.median_reduction_valid_pct,'s-',color='#0072B2',label='Premise valid');ax[1].set(ylim=(0,105),xticks=x,xticklabels=['1','1.10','1.25','1.50','2.00'],ylabel='Median width reduction (%)',xlabel='Multiplier of training slope cap');ax[1].set_title('(b) Conditional width reduction',loc='left',fontsize=10);ax[1].legend(fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.25),frameon=False)
ax[1].annotate('99.2%\ninvalid premises',xy=(1,d.median_reduction_feasible_pct.iloc[1]),xytext=(.1,62),arrowprops={'arrowstyle':'->','lw':.7},fontsize=8);ax[1].annotate('87.5%',xy=(2,87.5),xytext=(2.3,96),fontsize=8)
fig.subplots_adjust(left=.10,right=.98,bottom=.34,top=.89,wspace=.38);fig.savefig(a.output,metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
