import numpy as np, json
from scipy.optimize import brentq
from t3_detector import *
import t3_or as T
d1="HSMS-2850"; cl="HSMS-2860"
target=0.108446
def vout_div(P, alpha, R1=1000.0):
    Vt=tap_vpk(P,-21.0)*alpha
    return vout_dc(Vt, DIODES[d1], alpha*R1, DIODES[cl])
a=brentq(lambda x: vout_div(0.5,x)[0]-target, 0.03, 1.0, xtol=1e-4)
R2=a*1000/(1-a)
v100=vout_div(100,a); v1=vout_div(1.0,a); v02=vout_div(0.2,a)
print("alpha=%.3f -> R1=1k, R2=%.0f ohm; Vout(0.2/0.5/1/100 W)=%.0f/%.0f/%.0f/%.0f mV; Vrev@100W=%.2f V"%(a,R2,v02[0]*1e3,target*1e3,v1[0]*1e3,v100[0]*1e3,v100[0]-v100[2]))
json.dump(dict(alpha=a,R1=1000,R2=R2,Vout_100W_mV=v100[0]*1e3,Vrev_100W=float(v100[0]-v100[2]),Vout_02_mV=v02[0]*1e3,Vout_1_mV=v1[0]*1e3),open("data/t3_hf_divider.json","w"))
