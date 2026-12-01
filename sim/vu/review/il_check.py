import numpy as np
db=lambda x:20*np.log10(abs(x))
def load(p):
    d=np.load(p,allow_pickle=True); return d['f']/1e6,d['S']
def at(f,S,fm): i=int(np.argmin(abs(f-fm))); return S[i]
cases={'3-D b0 0.2pF R=50 (study)':'../em3d/data/b0_cap0.2_41.npz','3-D b0 0.2pF R=47.9 (review)':'data/rv_b0_cap0.2_R47.9.npz','3-D b0 plain R=50':'../em3d/data/b0_plain41.npz'}
f,Sl=load('../em3d/data/through41.npz')
cond={144:0.034,450:0.072}     # QS conductor loss (0.2 pF) for 41.2 mm incl. 2um roughness
print("case, f | raw -S21 | coupling loss -10log(1-|S31|^2-|S41|^2) | mismatch loss(-10log(1-|S11|^2)) | kappa-dielectric dissipation (dB equiv) | study IL_est | physical estimate (diel x f/300, + QS conductor) ")
for lab,p in cases.items():
    f,S=load(p)
    for fm in (144,450):
        s=at(f,S,fm); sl=at(f,Sl,fm)
        raw=-db(s[1]); cpl=-10*np.log10(1-abs(s[2])**2-abs(s[3])**2); mis=-10*np.log10(1-abs(s[0])**2)
        pd=1-abs(s[0])**2-abs(s[1])**2-abs(s[2])**2-abs(s[3])**2; diss=-10*np.log10(1-pd)
        lead=0.18*(-db(sl[1]))
        study=(raw-lead)*fm/300+cond[fm]
        # physical: dielectric dissipation of the section only (remove 18% leads), scaled f/300, + coupling loss (not scaled) + conductor; mismatch excluded
        diss_sec=diss-0.18*(-10*np.log10(1-(1-abs(sl[0])**2-abs(sl[1])**2)))
        phys=diss_sec*fm/300+cpl+cond[fm]
        print("%-32s %3d | %.4f | %.4f | %.4f | %.4f | %.3f | %.3f"%(lab,fm,raw,cpl,mis,diss,study,phys))
