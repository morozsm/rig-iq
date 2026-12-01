import sys, numpy as np
from scipy.optimize import least_squares
C0=299792458.0
def model(p, f, ell, with_par):
    Z,ee=p[0],p[1]
    a=p[2] if len(p)>2 else 0.0
    Lp=p[3] if with_par else 0.0; Cp=p[4] if with_par else 0.0   # series L (nH) and shunt C (pF) at each port
    gl=(a+1j*2*np.pi*f*np.sqrt(ee)/C0)*ell
    M=np.array([[np.cosh(gl),Z*np.sinh(gl)],[np.sinh(gl)/Z,np.cosh(gl)]])   # shape (2,2,N)
    w=2*np.pi*f
    def sh(Y): 
        O=np.ones_like(f)*1.0; Z0_=np.zeros_like(f)
        return np.array([[O,Z0_],[Y,O]])
    def se(Zs):
        O=np.ones_like(f); Z0_=np.zeros_like(f)
        return np.array([[O,Zs],[Z0_,O]])
    def mm(A,B): return np.einsum('ijn,jkn->ikn',A,B)
    if with_par:
        pl=mm(se(1j*w*Lp*1e-9),sh(1j*w*Cp*1e-12))   # port side: series L then shunt C toward the line
        Mt=mm(mm(pl,M),mm(sh(1j*w*Cp*1e-12),se(1j*w*Lp*1e-9)))
    else: Mt=M
    A,B,C,D=Mt[0,0],Mt[0,1],Mt[1,0],Mt[1,1]; z0=50.0
    den=A+B/z0+C*z0+D
    return (A+B/z0-C*z0-D)/den, 2/den
def fit(path, ell_mm, with_par, fmin=80e6, fmax=600e6):
    d=np.load(path,allow_pickle=True); f=d['f']; S=d['S']; sel=(f>=fmin)&(f<=fmax); f=f[sel]
    s11,s21=S[sel,0],S[sel,1]; ell=ell_mm*1e-3
    def res(p):
        m11,m21=model(p,f,ell,with_par)
        r=np.concatenate([(m11-s11).real,(m11-s11).imag,(m21-s21).real,(m21-s21).imag]); return r
    p0=[50,3.4,0.002]+([0.1,0.05] if with_par else [])
    r=least_squares(res,p0); return r.x, np.sqrt(np.mean(r.fun**2))
if __name__=="__main__":
    for path,ell in ((sys.argv[1],float(sys.argv[2])),):
        for wp in (False,True):
            x,rms=fit(path,ell,wp); print(path,'parasitics' if wp else 'plain ','Z0=%.2f eeff=%.3f alpha=%.4f Np/m'%(x[0],x[1],x[2]), ('Lport=%.3f nH Cport=%.3f pF'%(x[3],x[4]) if wp else ''), 'rms %.2e'%rms)
