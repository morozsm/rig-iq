import sys, time; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np
from fem2d import modes
from qs_indep import kj_coupled, hj_single
import fdsolver as fd
h, er = 0.2104, 4.4
w, s = 0.3375, 0.35
k = kj_coupled(w, s, h, er); print("KJ closed form t=0 nomask   Ze %.2f Zo %.2f ee %.3f %.3f  sqrt(ZeZo)=%.2f"%(k['Ze'],k['Zo'],k['ee_e'],k['ee_o'],np.sqrt(k['Ze']*k['Zo'])))
for X,dedge,dfine in ((20,0.0015,0.006),(20,0.0008,0.004),(60,0.0015,0.006)):
    m=modes(w,s,h,er,0.0,None,X=X,Y=X,dedge=dedge,dfine=dfine)
    print("FEM t=0 nomask X=%d dedge=%.4f  Ze %.2f Zo %.2f ee %.3f %.3f sqrtZeZo %.2f n=%d"%(X,dedge,m['even'][0],m['odd'][0],m['even'][1],m['odd'][1],np.sqrt(m['even'][0]*m['odd'][0]),m['n']))
mm = fd.ms_modes(w, s, 0.2112, er, 0.0066); print("study FD t~0 nomask Ze %.2f Zo %.2f ee %.3f %.3f"%(mm['even'][0],mm['odd'][0],mm['even'][1],mm['odd'][1]))
# thick + mask: study stack (QS)  t=40.6um, mask 1.2 mil lam / 0.6 mil cu / side 0.6mil
qsmask=dict(er=3.8,t_lam=0.0305,t_cu=0.0152,side=0.0152)
for lab,t,mk in (("QS-style stack t=40.6um",0.0406,qsmask),):
    for X in (20,60):
        m=modes(w,s,h,er,t,mk,X=X,Y=X)
        print("FEM",lab,"X=%d"%X," Ze %.2f Zo %.2f ee %.3f %.3f sqrtZeZo %.2f k=%.4f"%(m['even'][0],m['odd'][0],m['even'][1],m['odd'][1],np.sqrt(m['even'][0]*m['odd'][0]),(m['even'][0]-m['odd'][0])/(m['even'][0]+m['odd'][0])))
mm = fd.ms_modes(w, s, 0.2112, er, 0.0396, mask=(5*fd.D,2*fd.D,3.8)); print("study FD QS stack Ze %.2f Zo %.2f ee %.3f %.3f sqrt %.2f"%(mm['even'][0],mm['odd'][0],mm['even'][1],mm['odd'][1],np.sqrt(mm['even'][0]*mm['odd'][0])))
print("study key: Ze 55.34 Zo 45.19 ee_e/o 3.61/3.14 (interpolated)")
# 3-D stack: mask flush with copper between traces (40.6um), 15.2um on top of strip footprint only
m3=dict(er=3.8,t_lam=0.0406,t_cu=0.0152,side=0.0)
for X in (20,60):
    m=modes(w,s,h,er,0.0406,m3,X=X,Y=X)
    print("FEM 3-D-style stack (flush mask) X=%d Ze %.2f Zo %.2f ee %.3f %.3f sqrt %.2f k=%.4f"%(X,m['even'][0],m['odd'][0],m['even'][1],m['odd'][1],np.sqrt(m['even'][0]*m['odd'][0]),(m['even'][0]-m['odd'][0])/(m['even'][0]+m['odd'][0])))
# 3-D width 0.34, single line
for lab,mk in (("QS stack",qsmask),("3-D stack",m3),("no mask",None)):
    m=modes(0.34,0,h,er,0.0406,mk,single=True,X=20,Y=20); print("single w=0.34 t=40.6um",lab,"Z0 %.2f ee %.3f"%m['even'])
    m=modes(0.34,0,h,er,0.0406,mk,single=True,X=60,Y=60); print("   X=60:  Z0 %.2f ee %.3f"%m['even'])
