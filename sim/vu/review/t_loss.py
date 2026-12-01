import sys; sys.path.insert(0,'/home/claude/rig-iq-vu/sim/vu'); import numpy as np
from fem2d import modes
C0=299792458.0; MU0=4e-7*np.pi
h,er,t=0.2104,4.4,0.0406
w,s=0.3375,0.35
mk=dict(er=3.8,t_lam=0.0305,t_cu=0.0152,side=0.0152)
def wheeler(f,w,s,delta=0.004,single=False,mask=mk):
    m0=modes(w,s,h,er,t,mask,single=single)
    m1=modes(w-2*delta,s+2*delta,h+2*delta,er,t-2*delta,mask,single=single)   # all metal walls recede by delta
    ds=1/np.sqrt(np.pi*f*MU0*5.8e7)
    out={}
    for k in (('even',) if single else ('even','odd')):
        Z0,ee,Za=m0[k]; Za1=m1[k][2]
        # L' = Za/c ; dL'/ddelta; recession in mm -> metres
        dL=(Za1-Za)/C0/(delta*1e-3)
        R=2*np.pi*f*(ds/2)*dL
        out[k]=(R/(2*Z0)*8.686, Z0, ee)
    return out
for f in (144e6,450e6):
    r=wheeler(f,w,s); print("%d MHz coupled mode conductor loss dB/m (smooth Cu): even %.3f odd %.3f"%(f/1e6,r['even'][0],r['odd'][0]))
    r1=wheeler(f,0.34,0,single=True); print("      single w=0.34: %.3f dB/m"%r1['even'][0])
    rs=np.sqrt(np.pi*f*MU0/5.8e7); print("      crude Rs/(Z0 w): %.3f dB/m"%(8.686*rs/(50*0.34e-3)))
# skrf MLine
import skrf as rf
from skrf.media import MLine
freq=rf.Frequency(144,450,2,'MHz')
for rough in (0.0,):
    for model in ('hammerstad','kirschning','schneider'):
        try:
            ml=MLine(freq,w=0.34e-3,h=h*1e-3,t=t*1e-3,ep_r=er,tand=0.0168,rho=1.72e-8,rough=rough,model=model,disp='kirschning',diel='frequencyinvariant')
            print("skrf MLine model=%s rough=%.0fum: alpha 144/450 MHz = %s dB/m ; Z0=%s ee=%s"%(model,rough*1e6,np.round(8.686*ml.alpha,3),np.round(ml.Z0.real,2) if hasattr(ml.Z0,'real') else ml.Z0,np.round(ml.ep_reff,3)))
        except Exception as e: print('skrf',model,'err',e)
