import sys; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np, warnings
warnings.filterwarnings('ignore')
from fem2d import modes
C0=299792458.0; MU0=4e-7*np.pi
h,er,t=0.2104,4.4,0.0406
f=450e6; ds=1/np.sqrt(np.pi*f*MU0*5.8e7)
w=0.34
for dedge in (0.0015,0.0006):
  for delta in (0.016,0.008,0.004,0.002):
    m0=modes(w,0,h,er,t,None,single=True,dedge=dedge,dfine=dedge*2.5,r=1.2); m1=modes(w-2*delta,0,h+2*delta,er,t-2*delta,None,single=True,dedge=dedge,dfine=dedge*2.5,r=1.2)
    Z0,ee,Za=m0['even']; Za1=m1['even'][2]
    dL=(Za1-Za)/C0/(delta*1e-3); R=2*np.pi*f*(ds/2)*dL
    print("dedge %.4f delta %.3f: alpha_c %.3f dB/m (Z0 %.2f, n=%d)"%(dedge,delta,R/(2*Z0)*8.686,Z0,m0['n']))
