"""Task 3c: recommended detector (R_ser=2.2k): HF divider to equalise 0.5 W output; Vout table."""
import numpy as np, json, io, contextlib
from scipy.optimize import brentq
with contextlib.redirect_stdout(io.StringIO()):
    from t3_detector import *
d1="HSMS-2850"; cl="HSMS-2860"; target=0.063624     # VU detector Vout at 0.5 W/144 MHz with R_ser=2.2k (t3_or.py variant H)
def vd(P,a,R1=2200.0): return vout_dc(tap_vpk(P,-21.0)*a, DIODES[d1], a*R1, DIODES[cl])
a=brentq(lambda x: vd(0.5,x)[0]-target,0.02,1.0,xtol=1e-4); R2=a*2200/(1-a)
v=lambda P: vd(P,a)
print("alpha=%.3f R1=2.2k R2=%.0f ; Vout 0.2/0.5/1/100 W = %.0f/%.0f/%.0f/%.0f mV ; Vrev100=%.2f"%(a,R2,v(0.2)[0]*1e3,v(0.5)[0]*1e3,v(1)[0]*1e3,v(100)[0]*1e3,v(100)[0]-v(100)[2]))
tab={}
for fm,C in ((144,-30.0),(450,-21.281)):
    w=2*np.pi*fm*1e6; nc=0.1e-12+DIODES[d1]["Cj0"]+2*DIODES[cl]["Cj0"]; out=[]
    for P in (0.2,0.5,1,5,100):
        Vt=tap_vpk(P,C)/np.sqrt(1+(w*2200*nc)**2); out.append(round(vout_dc(Vt,DIODES[d1],2200.,DIODES[cl])[0]*1e3))
    tab[fm]=out; print(fm,"MHz Vout mV at 0.2/0.5/1/5/100 W:",out)
json.dump(dict(alpha=a,R1=2200,R2=R2,Vout_HF_mV={"0.2":v(0.2)[0]*1e3,"0.5":v(0.5)[0]*1e3,"1":v(1)[0]*1e3,"100":v(100)[0]*1e3},Vrev_100W=float(v(100)[0]-v(100)[2]),VU_table_mV=tab),open("data/t3_hf_divider_2k2.json","w"),indent=1,default=float)
