import numpy as np, json
from t1_coupler import *
from t1_fixes import band
rows=[]
for cc in (0.2,):
  for s in np.arange(0.30,0.455,0.01):
    md=modal_data(s); L=solve_L(md,Cc=cc*1e-12)
    S=coupler(md,L,band,Cc=cc*1e-12); d=db(S[:,2])-db(S[:,3])
    tol=min((db(coupler(md,L,band,Cc=cc*m*1e-12)[:,2])-db(coupler(md,L,band,Cc=cc*m*1e-12)[:,3])).min() for m in (0.75,1.25))
    tol2=min((db(coupler(md,L,band,Cc=cc*1e-12)[:,2])-db(coupler(md,L,band,Cc=cc*1e-12)[:,3])).min() for m in (1,))
    rows.append((cc,round(s,2),L*1e3,d.min(),tol))
    print("Cc=%.2f gap=%.2f L=%.1f Dmin=%.1f D(+-25%%Cc)=%.1f"%rows[-1])
