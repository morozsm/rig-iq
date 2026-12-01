"""Monte-Carlo: directivity yield of the bridged microstrip coupler under line-impedance, velocity-mismatch and capacitor spread.
Lossless even/odd model (loss is irrelevant for D).  Own code."""
import numpy as np, json
C0=299792458.0
db=lambda x:20*np.log10(np.abs(x)+1e-15)
Ze0,Zo0,ee0,eo0=55.21,45.26,3.603,3.131     # own FEM, w=0.3375 gap 0.35, JLC stack
L=41.2e-3
FB=np.concatenate([np.linspace(144e6,148e6,5),np.linspace(420e6,450e6,9)])
def mm(a,b):
    return [[a[0][0]*b[0][0]+a[0][1]*b[1][0], a[0][0]*b[0][1]+a[0][1]*b[1][1]],[a[1][0]*b[0][0]+a[1][1]*b[1][0], a[1][0]*b[0][1]+a[1][1]*b[1][1]]]
def sp(M,z0=50.0):
    A,B,C,D=M[0][0],M[0][1],M[1][0],M[1][1]; den=A+B/z0+C*z0+D
    return (A+B/z0-C*z0-D)/den, 2/den
def dmin_samples(Zs,vs,Cc,erscale=1.0):
    """Zs: line impedance scale (n,), vs: scale of (ee_e-ee_o) (n,), Cc: bridge C [F] (n,). returns Dmin(n,)"""
    n=len(Zs); f=FB[None,:]
    Ze=Ze0*Zs[:,None]; Zo=Zo0*Zs[:,None]
    ee=ee0*np.ones((n,1)); eo=ee0-(ee0-eo0)*vs[:,None]
    te=2*np.pi*f*np.sqrt(ee)/C0*L; to=2*np.pi*f*np.sqrt(eo)/C0*L
    one=np.ones_like(te)
    Me=[[np.cos(te),1j*Ze*np.sin(te)],[1j*np.sin(te)/Ze,np.cos(te)]]
    Mo=[[np.cos(to),1j*Zo*np.sin(to)],[1j*np.sin(to)/Zo,np.cos(to)]]
    Y=1j*2*np.pi*f*2*Cc[:,None]
    sh=[[one,0*one],[Y,one]]
    Mo=mm(mm(sh,Mo),sh)
    s11e,s21e=sp(Me); s11o,s21o=sp(Mo)
    s31=(s11e-s11o)/2; s41=(s21e-s21o)/2
    return (db(s31)-db(s41)).min(axis=1)
if __name__=="__main__":
    rng=np.random.default_rng(1)
    N=20000
    out={}
    def draw(sigZ, tolC, sigV, sigCpar):
        Zs=1+sigZ*rng.standard_normal(N); vs=1+sigV*rng.standard_normal(N)
        ct=rng.uniform(-tolC,tolC,N); cp=sigCpar*rng.standard_normal(N)
        return Zs,vs,ct,cp
    scen={'A: Z0 sigma 3% (JLC +-10% = 3 sigma), C0G +-0.05pF, dEps sigma 5%, pad parasitic sigma 0.03 pF':(0.033,0.25,0.05,0.03e-12),
          'B: Z0 sigma 2%, C0G +-0.05pF, dEps sigma 3%, pad sigma 0.02 pF':(0.02,0.25,0.03,0.02e-12),
          'C: tight  Z0 sigma 1%, C +-0.02pF(10%), dEps 2%, pad 0.01':(0.01,0.10,0.02,0.01e-12)}
    for name,(sz,tc,sv,spar) in scen.items():
        Zs,vs,ct,cp=draw(sz,tc,sv,spar)
        res={}
        for cnom in (0.1,0.15,0.175,0.2,0.225,0.25,0.3):
            Cc=cnom*1e-12*(1+ct)+cp
            D=dmin_samples(Zs,vs,Cc)
            res[cnom]=dict(median=float(np.median(D)),p10=float(np.percentile(D,10)),p90=float(np.percentile(D,90)),y15=float((D>=15).mean()),y20=float((D>=20).mean()),y25=float((D>=25).mean()))
        # best-of-n selection (measure on VNA, keep best of 3 sample cap values at fixed 0.1/0.2/0.3 pF ; or 0.1,0.15,0.2,0.25,0.3)
        for label,vals in (('select best of {0.1,0.2,0.3}',(0.1,0.2,0.3)),('select best of {0.1,0.15,0.2,0.25,0.3}',(0.1,0.15,0.2,0.25,0.3))):
            Ds=np.max([dmin_samples(Zs,vs,cn*1e-12*(1+ct)+cp) for cn in vals],axis=0)
            res[label]=dict(median=float(np.median(Ds)),p10=float(np.percentile(Ds,10)),y20=float((Ds>=20).mean()),y25=float((Ds>=25).mean()))
        out[name]=res
        print('\n##',name)
        for k,v in res.items(): print('  ',k,{kk:round(vv,2) for kk,vv in v.items()})
    json.dump(out,open('data/mc_yield.json','w'),indent=1)
    # D vs Z0 scale at nominal C values (deterministic)
    print("\nD(min over bands) vs line Z0 deviation, C=nominal (no other spread)")
    zs=np.array([0.90,0.93,0.95,0.958,0.97,0.98,1.0,1.02,1.04,1.07,1.10])
    for c in (0.15,0.175,0.2,0.225):
        D=dmin_samples(zs,np.ones_like(zs),np.full_like(zs,c*1e-12)); print(c,'pF:',' '.join('%.0f%%:%.1f'%((z-1)*100,d) for z,d in zip(zs,D)))
