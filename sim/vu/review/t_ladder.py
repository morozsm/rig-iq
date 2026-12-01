import sys; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np
from qs_indep import coupler_eo, coupler_ladder
db=lambda x:20*np.log10(abs(x))
Ze,Zo,ee,eo=55.21,45.26,3.603,3.131
L=41.2e-3
f=np.array([144e6,222e6,450e6])
for Cc in (0,0.1e-12,0.2e-12,0.3e-12):
    A=coupler_eo(Ze,Zo,ee,eo,L,f,Cc=Cc,tand=0.0)
    B=coupler_ladder(Ze,Zo,ee,eo,L,f,Cc=Cc,N=412)
    print("Cc=%.1f pF"%(Cc*1e12))
    for i,ff in enumerate(f):
        print("  %3d MHz analytic S11 %.1f S21 %.4f S31 %.2f S41 %.2f D %.2f | ladder S11 %.1f S21 %.4f S31 %.2f S41 %.2f D %.2f"%(ff/1e6,db(A[i,0]),db(A[i,1]),db(A[i,2]),db(A[i,3]),db(A[i,2])-db(A[i,3]),db(B[i,0]),db(B[i,1]),db(B[i,2]),db(B[i,3]),db(B[i,2])-db(B[i,3])))
