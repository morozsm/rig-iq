import sys; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np, warnings
warnings.filterwarnings('ignore')
import skrf as rf
from skrf.media import MLine
from fem2d import modes
C0=299792458.0; MU0=4e-7*np.pi
h,er,t=0.2104,4.4,0.0406
f=450e6; ds=1/np.sqrt(np.pi*f*MU0*5.8e7)
def wh(w,delta=0.004,t=t):
    m0=modes(w,0,h,er,t,None,single=True,dedge=0.001); m1=modes(w-2*delta,0,h+2*delta,er,t-2*delta,None,single=True,dedge=0.001)
    Z0,ee,Za=m0['even']; Za1=m1['even'][2]
    dL=(Za1-Za)/C0/(delta*1e-3); R=2*np.pi*f*(ds/2)*dL
    return R/(2*Z0)*8.686, Z0
freq=rf.Frequency(450,450,1,'MHz')
for w in (4.0,1.0,0.34,0.2):
    a,z=wh(w)
    ml=MLine(freq,w=w*1e-3,h=h*1e-3,t=t*1e-3,ep_r=er,tand=0.0,rho=1.72e-8,rough=1e-9,model='hammerstadjensen',disp='kirschningjansen',diel='frequencyinvariant')
    rs=np.sqrt(np.pi*f*MU0/5.8e7)
    print("w=%.2f Z0(FEM)=%.2f | Wheeler(FEM) %.3f dB/m | skrf HJ %.3f dB/m | parallel-plate Rs/(Z0 w) %.3f dB/m"%(w,z,a,float(8.686*np.real(ml.alpha_conductor[0])),8.686*rs/(z*w*1e-3)))
