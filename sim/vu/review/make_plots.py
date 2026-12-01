import sys, glob, numpy as np, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import indep_numbers as I
from indep_numbers import *
db=lambda x:20*np.log10(abs(x))
md=I.modal(0.3375,0.35)
L=41.2e-3
cs=np.linspace(0.08,0.32,97)
def curve(Zs): return [I.dmin(I.coupler(md,L,I.FB,c*1e-12,Zs)) for c in cs]
Z50=1.0; Z479=47.9/np.sqrt(md['even']['Z']*md['odd']['Z'])
def d3(path):
    d=np.load(path,allow_pickle=True); f=d['f']/1e6; S=d['S']
    sel=((f>=144)&(f<=148))|((f>=420)&(f<=450)); return (db(S[sel,2])-db(S[sel,3])).min()
pts50={}
for c,n in ((0.1,'b0_cap0.1_41'),(0.15,'b0_cap0.15_41'),(0.175,'b0_cap0.175_41'),(0.2,'b0_cap0.2_41'),(0.225,'b0_cap0.225_41'),(0.25,'b0_cap0.25_41'),(0.3,'b0_cap0.3_41')):
    pts50[c]=d3('../em3d/data/%s.npz'%n)
fig,ax=plt.subplots(1,2,figsize=(11,4.2),dpi=110)
ax[0].plot(cs,curve(Z50),label='independent QS, line 50.0 ohm (ports 50)')
ax[0].plot(cs,curve(Z479),'--',label='independent QS, line 47.9 ohm (ports 50)')
ax[0].plot(list(pts50),list(pts50.values()),'ks',label='3-D study, ports 50 (line 47.9)')
ax[0].plot([0.175,0.2],[d3('data/rv_b0_cap0.175_R47.9.npz'),d3('data/rv_b0_cap0.2_R47.9.npz')],'r*',ms=13,label='3-D review runs, ports 47.9 (matched)')
ax[0].plot([0.2],[d3('data/rv_b0_cap0.2_n10.npz')],'g^',ms=8,label='3-D review run, ports 50, mesh n=10 (line 48.2)')
ax[0].set_xlabel('bridge C per end [pF]'); ax[0].set_ylabel('min D over 144-148 & 420-450 MHz [dB]'); ax[0].set_ylim(5,45); ax[0].grid(True,alpha=.4); ax[0].legend(fontsize=7)
ax[0].set_title('Directivity vs bridge C: the 3-D "deficit" is the 47.9 ohm line')
zs=np.linspace(0.88,1.12,49)
import mc_yield as M
for c in (0.15,0.175,0.2,0.225):
    ax[1].plot((zs-1)*100,M.dmin_samples(zs,np.ones_like(zs),np.full_like(zs,c*1e-12)),label='%.3f pF'%c)
ax[1].axvline(-4.2,color='gray',ls=':'); ax[1].text(-4.0,44,'3-D line\n(-4.2 %)',fontsize=7)
ax[1].axhline(20,color='g',ls=':'); ax[1].set_xlabel('line impedance deviation sqrt(Ze*Zo) from 50 ohm [%]'); ax[1].set_ylabel('min D [dB]'); ax[1].set_ylim(10,50); ax[1].grid(True,alpha=.4); ax[1].legend(fontsize=7,title='bridge C')
ax[1].set_title('Sensitivity of D to line impedance (QS model)')
plt.tight_layout(); plt.savefig('plots/D_vs_C_and_Z.png'); print('ok')
