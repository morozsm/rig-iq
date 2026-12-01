"""Reviewer's independent QS numbers: FEM modal data (own solver) + analytic coupler (own code, validated vs nodal ladder)."""
import sys, json; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np, warnings
warnings.filterwarnings('ignore')
from scipy.optimize import brentq
from fem2d import modes
from qs_indep import _abcd, _s_from_abcd, C0, MU0
db=lambda x:20*np.log10(abs(x))
h,er,t=0.2104,4.4,0.0406
tand=0.0168
mk=dict(er=3.8,t_lam=0.0305,t_cu=0.0152,side=0.0152)
def rough_k(f,rms_um):
    if rms_um<=0: return 1.0
    ds=1/np.sqrt(np.pi*f*MU0*5.8e7)
    return 1+(2/np.pi)*np.arctan(1.4*(rms_um*1e-6/ds)**2)
def modal(w,s,h=h,delta=0.004):
    m0=modes(w,s,h,er,t,mk); m1=modes(w-2*delta,s+2*delta,h+2*delta,er,t-2*delta,mk)
    out={}
    for k in ('even','odd'):
        Z,ee,Za=m0[k]; Za1=m1[k][2]
        dL=(Za1-Za)/C0/(delta*1e-3)
        out[k]=dict(Z=Z,ee=ee,dL=dL)   # dL = dL'/d(delta)  [H/m per m]
    return out
def alpha_c(f,m,rough_um):
    ds=1/np.sqrt(np.pi*f*MU0*5.8e7)
    R=2*np.pi*f*(ds/2)*m['dL']*rough_k(f,rough_um)
    return R/(2*m['Z'])          # Np/m
def gam(f,m,rough_um,tand_=tand,loss=True):
    lam0=C0/f; q=(m['ee']-1)/(er-1)
    ad=np.pi/lam0*er/np.sqrt(m['ee'])*q*tand_
    ac=alpha_c(f,m,rough_um)
    return (ac+ad if loss else 0)+1j*2*np.pi*f*np.sqrt(m['ee'])/C0
def coupler(md,L,f,Cc=0.0,Zs=1.0,rough=2.0,tand_=tand,z0=50.0,loss=True):
    out=np.zeros((len(f),4),complex)
    for n,ff in enumerate(f):
        Me=_abcd(md['even']['Z']*Zs,gam(ff,md['even'],rough,tand_,loss)*L); Mo=_abcd(md['odd']['Z']*Zs,gam(ff,md['odd'],rough,tand_,loss)*L)
        if Cc>0:
            sh=np.array([[1,0],[1j*2*np.pi*ff*2*Cc,1]]); Mo=sh@Mo@sh
        a,b=_s_from_abcd(Me,z0); c,d=_s_from_abcd(Mo,z0)
        out[n]=[(a+c)/2,(b+d)/2,(a-c)/2,(b-d)/2]
    return out
FB=np.concatenate([np.linspace(144e6,148e6,9),np.linspace(420e6,450e6,16)])
def dmin(S): return (db(S[:,2])-db(S[:,3])).min()
if __name__=="__main__":
    res={}
    w,s=0.3375,0.35
    md=modal(w,s); res['modal']={k:dict(Z=v['Z'],ee=v['ee']) for k,v in md.items()}
    res['k']=(md['even']['Z']-md['odd']['Z'])/(md['even']['Z']+md['odd']['Z']); res['Z0']=float(np.sqrt(md['even']['Z']*md['odd']['Z']))
    print("w=%.4f s=%.2f: Z0e %.2f Z0o %.2f ee_e %.3f ee_o %.3f sqrt %.2f k %.4f"%(w,s,md['even']['Z'],md['odd']['Z'],md['even']['ee'],md['odd']['ee'],res['Z0'],res['k']))
    for tag,Zs in (('50.0 ohm line (FEM)',1.0),('3-D line 47.9 ohm',47.9/50*50/np.sqrt(md['even']['Z']*md['odd']['Z']))):
        print("=== ",tag)
        out={}
        f4=np.array([144e6,450e6])
        # length for -30.0 dB @144 with 0.2 pF
        for name,Cc in (('bridge0.2',0.2e-12),):
            Lsolve=brentq(lambda L: db(coupler(md,L,np.array([144e6]),Cc,Zs)[0,2])+30.0,0.01,0.1)
            out['L_solved_for_-30dB_mm']=Lsolve*1e3
            L=41.2e-3
            for c in (0,0.1,0.15,0.175,0.2,0.225,0.25,0.3):
                S=coupler(md,L,FB,c*1e-12,Zs); S2=coupler(md,L,f4,c*1e-12,Zs)
                out['C%.3f'%c]=dict(S31_144=db(S2[0,2]),S31_450=db(S2[1,2]),S41_144=db(S2[0,3]),S41_450=db(S2[1,3]),D144=db(S2[0,2])-db(S2[0,3]),D450=db(S2[1,2])-db(S2[1,3]),Dmin=dmin(S),
                    IL144=-db(S2[0,1]),IL450=-db(S2[1,1]),RL144=-db(S2[0,0]),RL450=-db(S2[1,0]))
        Lp=brentq(lambda L: db(coupler(md,L,np.array([144e6]),0.0,Zs)[0,2])+30.0,0.01,0.2)
        out['L_plain_solved_mm']=Lp*1e3
        Lp=57.6e-3
        S=coupler(md,Lp,FB,0.0,Zs); S2=coupler(md,Lp,f4,0.0,Zs)
        out['plain_L57']=dict(S31_144=db(S2[0,2]),S31_450=db(S2[1,2]),S41_144=db(S2[0,3]),S41_450=db(S2[1,3]),D144=db(S2[0,2])-db(S2[0,3]),D450=db(S2[1,2])-db(S2[1,3]),Dmin=dmin(S),IL144=-db(S2[0,1]),IL450=-db(S2[1,1]),RL144=-db(S2[0,0]),RL450=-db(S2[1,0]))
        # continuous optimum C
        cs=np.linspace(0.12,0.28,161)
        dd=[dmin(coupler(md,L,FB,c*1e-12,Zs)) for c in cs]
        out['C_opt_pF']=float(cs[int(np.argmax(dd))]); out['Dmin_at_opt']=float(max(dd))
        # loss split at 450
        S2=coupler(md,L,np.array([450e6]),0.2e-12,Zs)
        out['IL450_lossless']=-db(coupler(md,L,np.array([450e6]),0.2e-12,Zs,loss=False)[0,1])
        out['IL450_rough0']=-db(coupler(md,L,np.array([450e6]),0.2e-12,Zs,rough=0.0)[0,1])
        out['IL450_rough4']=-db(coupler(md,L,np.array([450e6]),0.2e-12,Zs,rough=4.0)[0,1])
        out['IL144_bridge']=-db(coupler(md,L,np.array([144e6]),0.2e-12,Zs)[0,1])
        out['cond_loss_dB_450']=float(alpha_c(450e6,md['even'],2.0)*0.5*8.686*L+alpha_c(450e6,md['odd'],2.0)*0.5*8.686*L)
        res[tag]=out
        print(json.dumps({k:(round(v,3) if isinstance(v,float) else {kk:round(vv,2) for kk,vv in v.items()} if isinstance(v,dict) else v) for k,v in out.items()},indent=0)[:3000])
    json.dump(res,open('data/indep_numbers.json','w'),indent=1)
