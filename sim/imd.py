import subprocess, numpy as np, math
def run(pdbm, stage2=True):
    pav=10**(pdbm/10)/1000; a=2*math.sqrt(2*50*pav)   # per-tone EMF peak
    s2 = "D5 b 0 BAT54\nD6 0 b BAT54" if stage2 else ""
    net=f""".include models.lib
V1 src 0 sin(0 {a} 7.0e6)
V2 src2 src sin(0 {a} 7.1e6)
Rs src2 a 50
D1 a 0 BAS16
D2 0 a BAS16
D3 a 0 BAS16
D4 0 a BAS16
R12 a b 10
{s2}
Rload b 0 50
.tran 2n 120u 20u 2n
.control
set noaskquit
run
linearize v(b)
wrdata imd_out.txt v(b)
.endc
.end
"""
    open('imd.cir','w').write(net); subprocess.run(['ngspice','-b','imd.cir'],capture_output=True)
    d=np.loadtxt('imd_out.txt'); t=d[:,0]; v=d[:,1]
    n=len(v); w=np.blackman(n); F=np.fft.rfft(v*w); fr=np.fft.rfftfreq(n,t[1]-t[0]); mag=np.abs(F)
    def lvl(f): i=np.argmin(abs(fr-f)); return 20*np.log10(mag[i-3:i+4].max()+1e-30)
    c=lvl(7.0e6); im=max(lvl(6.9e6),lvl(7.2e6))
    return c-im
for p in (-30,-20,-10,0):
    print(f"two tones {p:+d} dBm each at limiter input: IM3 = -{run(p):.0f} dBc (BAS16 + BAT54);  BAS16 only: -{run(p,False):.0f} dBc")
