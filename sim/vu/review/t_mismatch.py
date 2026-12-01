import sys; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np
from qs_indep import coupler_eo
db=lambda x:20*np.log10(abs(x))
# QS-study modal data (my FEM reproduces it): Ze 55.21 Zo 45.26 ee 3.603 3.131
Ze,Zo,ee,eo=55.21,45.26,3.603,3.131
L=41.2e-3
fb=np.array([144e6,148e6,222e6,435e6,450e6])
def run(Zs, Cc, L=L, z0=50.0, tag=''):
    S=coupler_eo(Ze*Zs,Zo*Zs,ee,eo,L,fb,Cc=Cc,z0=z0,ac_e=0,ac_o=0,tand=0.0)
    D=db(S[:,2])-db(S[:,3])
    return S,D
for Zs in (1.0, 47.9/50, 0.96, 1.04, 1.10, 0.90):
    print("Z scale %.3f (sqrt(ZeZo)=%.2f)"%(Zs,Zs*np.sqrt(Ze*Zo)))
    for Cc in (0.0,0.1e-12,0.175e-12,0.2e-12,0.3e-12):
        S,D=run(Zs,Cc)
        print("   Cc %.3f pF  S31 %s  D %s  dminBand %.1f"%(Cc*1e12," ".join("%.1f"%db(x) for x in S[[0,4],2]), " ".join("%.1f"%x for x in D), min(D[0],D[1],D[3],D[4])))
