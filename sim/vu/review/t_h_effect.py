import sys, json; import numpy as np, warnings; warnings.filterwarnings('ignore')
import indep_numbers as I
from indep_numbers import *
w,s=0.3375,0.35
rows=[]
L=41.2e-3
print("h[mm]  Z0e   Z0o  sqrtZeZo   k    S31@144  S31@450 | D(0.2pF) 144/450  Dmin | Dmin 0.15  0.175  0.2  0.25 | Copt  Dmin@opt")
for hh in (0.18,0.19,0.20,0.2104,0.22,0.23):
    md=I.modal(w,s,h=hh)
    Z0=np.sqrt(md['even']['Z']*md['odd']['Z']); k=(md['even']['Z']-md['odd']['Z'])/(md['even']['Z']+md['odd']['Z'])
    f2=np.array([144e6,450e6])
    S=I.coupler(md,L,f2,0.2e-12)
    dm=[I.dmin(I.coupler(md,L,I.FB,c*1e-12)) for c in (0.15,0.175,0.2,0.25)]
    cs=np.linspace(0.10,0.30,101); dd=[I.dmin(I.coupler(md,L,I.FB,c*1e-12)) for c in cs]
    rows.append(dict(h=hh,Z0=Z0,k=k,S31_144=db(S[0,2]),S31_450=db(S[1,2]),D144=db(S[0,2])-db(S[0,3]),D450=db(S[1,2])-db(S[1,3]),Dmin02=dm[2],Dmins=dm,Copt=float(cs[int(np.argmax(dd))]),Dopt=float(max(dd))))
    r=rows[-1]
    print("%.4f %.2f %.2f %.2f %.4f %.2f %.2f | %.1f %.1f %.1f | %.1f %.1f %.1f %.1f | %.3f %.1f"%(hh,md['even']['Z'],md['odd']['Z'],Z0,k,r['S31_144'],r['S31_450'],r['D144'],r['D450'],r['Dmin02'],*dm,r['Copt'],r['Dopt']))
json.dump(rows,open('data/h_effect.json','w'),indent=1)
